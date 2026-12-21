// Monge AI tarpininkas (Cloudflare Worker, nemokamas planas).
// Monge programos (kompiuterio ir telefono) siunčia klausimą čia, o tarpininkas atsako per nemokamus AI šaltinius:
//   1. Groq (slaptas raktas GROQ_KEY) - keli modeliai, kiekvienas turi savo nemokamą dienos ribą;
//   2. Cloudflare Workers AI (prijungimas „AI“, rakto nereikia) - kai Groq ribos išnaudotos arba Groq rakto nėra.
// Taip Monge AI veikia visada, net kol Groq raktas neįvestas.
// Raktas NIEKADA nerašomas į kodą ar repozitoriją: Cloudflare -> Worker -> Settings -> Variables and Secrets,
// tipas „Secret“, vardas GROQ_KEY. Workers AI: Settings -> Bindings -> Add -> Workers AI, vardas AI.
// Groq ir Cloudflare sąlygos leidžia naudoti API viešoje programoje ir nemoko modelių iš klausimų.
// Gemini nemokamo lygio ES naudotojams viešoje programoje naudoti negalima.

const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
// Groq nemokamas planas: ~100 užklausų per dieną KIEKVIENAM modeliui (visai paskyrai). Pirmas - numatytas.
const GROQ_MODELIAI = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"];
const GROQ_MATO = new Set(["qwen/qwen3.8-27b"]);              // priima nuotraukas
// Cloudflare Workers AI: 10 000 „neuronų“ per dieną nemokamai (~200 Monge klausimų su Gemma 4).
const CF_MODELIAI = ["@cf/google/gemma-4-26b-a4b-it", "@cf/meta/llama-4-scout-17b-16e-instruct"];
const MODELIAI = GROQ_MODELIAI;                                 // kuriuos programa gali nurodyti užklausoje
const MAKS_KUNAS = 6 * 1024 * 1024;      // nuotrauka + pokalbis
const MAKS_ZINUTES = 40;
const MAKS_ISVESTIS = 2048;
const RIBA_PER_MIN = 8;                  // vienam IP per minutę
const RIBA_PER_DIENA = 200;              // vienam IP per parą (apytiksliai, kiekviename Cloudflare taške atskirai)
const PAILSETI_MIN = 60, PAILSETI_MAKS = 6 * 3600;   // s - kiek nebandyti modelio, pasiekusio ribą
const KILMES = [/^https:\/\/vilkavaitkaitis-ui\.github\.io$/, /^https:\/\/localhost$/, /^capacitor:\/\/localhost$/,
  /^http:\/\/localhost(:\d+)?$/, /^http:\/\/127\.0\.0\.1(:\d+)?$/, /^https:\/\/brezly\.pages\.dev$/];

const skaitliai = new Map();
const pailsi = new Map();                // modelis -> iki kada (ms) nebandyti (pasiekta riba)

export function _isvalyti() {            // testams
  skaitliai.clear();
  pailsi.clear();
}

function leidziamaKilme(kilme) {
  return !kilme || KILMES.some(r => r.test(kilme));
}

function antrastes(kilme) {
  const a = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" };
  if (kilme && leidziamaKilme(kilme)) {
    a["Access-Control-Allow-Origin"] = kilme;
    a["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS";
    a["Access-Control-Allow-Headers"] = "Content-Type, X-Monge-Klientas";
    a["Access-Control-Max-Age"] = "86400";
    a["Vary"] = "Origin";
  }
  return a;
}

function atsakymas(kodas, duomenys, kilme) {
  return new Response(typeof duomenys === "string" ? duomenys : JSON.stringify(duomenys), { status: kodas, headers: antrastes(kilme) });
}

function klaida(kodas, pranesimas, kilme) {
  return atsakymas(kodas, { error: { message: pranesimas, code: kodas } }, kilme);
}

// Paprasta riba atmintyje (kiekvienam Cloudflare egzemplioriui atskirai). Jei prijungtas Rate Limiting „RIBA“ - naudojama ir ji.
function virsytaRiba(ip, dabar) {
  let s = skaitliai.get(ip);
  if (!s || dabar - s.diena > 86400000) s = { diena: dabar, viso: 0, laikai: [] };
  s.laikai = s.laikai.filter(t => dabar - t < 60000);
  if (s.laikai.length >= RIBA_PER_MIN || s.viso >= RIBA_PER_DIENA) { skaitliai.set(ip, s); return true; }
  s.laikai.push(dabar); s.viso += 1; skaitliai.set(ip, s);
  if (skaitliai.size > 5000) skaitliai.delete(skaitliai.keys().next().value);
  return false;
}

export function tikrintiKuna(k) {
  if (!k || typeof k !== "object") return "Netinkama užklausa.";
  if (!MODELIAI.includes(k.model)) return "Šis modelis nepalaikomas.";
  if (!Array.isArray(k.messages) || !k.messages.length || k.messages.length > MAKS_ZINUTES) return "Netinkamas pokalbis.";
  for (const z of k.messages) {
    if (!z || !["system", "user", "assistant"].includes(z.role)) return "Netinkama žinutė.";
    if (typeof z.content !== "string" && !Array.isArray(z.content)) return "Netinkama žinutė.";
    if (Array.isArray(z.content)) {
      for (const d of z.content) {
        if (!d || !["text", "image_url"].includes(d.type)) return "Netinkama žinutės dalis.";
        if (d.type === "image_url" && !/^data:image\/(png|jpeg|webp);base64,/.test((d.image_url || {}).url || "")) return "Priimamos tik nuotraukos.";
      }
    }
  }
  return "";
}

function suNuotrauka(zinutes) {
  return zinutes.some(z => Array.isArray(z.content) && z.content.some(d => d.type === "image_url"));
}

// Modeliui, kuris nemato nuotraukų: tik tekstas ir pastaba, kad studentas pridėjo nuotrauką.
function beNuotrauku(zinutes) {
  return zinutes.map(z => {
    if (!Array.isArray(z.content)) return z;
    const tekstas = z.content.filter(d => d.type === "text").map(d => d.text).join("\n");
    const kiek = z.content.filter(d => d.type === "image_url").length;
    return { role: z.role, content: kiek ? tekstas + "\n\n[Studentas pridėjo nuotrauką, bet šis AI jos nemato. Paprašyk trumpai aprašyti, kas joje.]" : tekstas };
  });
}

// Eilė: pirma prašytas Groq modelis, tada kiti Groq, tada Cloudflare. Pailsintys modeliai praleidžiami.
export function eile(prasytas, env, nuotrauka, dabar = Date.now()) {
  const e = [];
  if (env.GROQ_KEY) {
    const groq = [prasytas, ...GROQ_MODELIAI.filter(m => m !== prasytas)].filter(m => GROQ_MODELIAI.includes(m));
    // Nuotrauka: pirma modeliai, kurie ją mato; tekstiniai - tik paskutinė galimybė prieš Cloudflare.
    const rikiuota = nuotrauka ? [...groq.filter(m => GROQ_MATO.has(m)), ...groq.filter(m => !GROQ_MATO.has(m))] : groq;
    for (const m of rikiuota) e.push({ saltinis: "groq", modelis: m });
  }
  if (env.AI && typeof env.AI.run === "function") for (const m of CF_MODELIAI) e.push({ saltinis: "cloudflare", modelis: m });
  return e.filter(x => !((pailsi.get(x.modelis) || 0) > dabar));
}

function pailseti(modelis, sekundes) {
  const s = Math.min(Math.max(Number(sekundes) || PAILSETI_MIN, PAILSETI_MIN), PAILSETI_MAKS);
  pailsi.set(modelis, Date.now() + s * 1000);
}

// Groq: grąžina { ok, duomenys } arba { ok:false, rusis: "riba"|"raktas"|"kita", kodas }
async function klaustiGroq(modelis, k, env) {
  const zinutes = GROQ_MATO.has(modelis) ? k.messages : beNuotrauku(k.messages);
  const kunas = { model: modelis, messages: zinutes, temperature: k.temperature, max_tokens: k.max_tokens, stream: false };
  let r;
  try {
    r = await fetch(GROQ_URL, { method: "POST", body: JSON.stringify(kunas),
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + env.GROQ_KEY } });
  } catch (e) {
    return { ok: false, rusis: "kita", kodas: 502 };
  }
  const tekstas = await r.text();
  if (r.status === 200) {
    try { return { ok: true, duomenys: JSON.parse(tekstas) }; } catch (e) { return { ok: false, rusis: "kita", kodas: 502 }; }
  }
  // Groq klaidų tekste gali būti informacijos apie raktą - jo niekur nepersiunčiam
  if (r.status === 429) {
    const h = r.headers && r.headers.get ? r.headers.get("retry-after") : null;
    pailseti(modelis, h);
    return { ok: false, rusis: "riba", kodas: 429 };
  }
  if (r.status === 401 || r.status === 403) return { ok: false, rusis: "raktas", kodas: 502 };
  if (r.status === 404) pailseti(modelis, PAILSETI_MAKS);       // modelio nebėra
  return { ok: false, rusis: "kita", kodas: r.status === 413 ? 413 : 502 };
}

function openaiFormatas(rez, modelis) {
  if (rez && Array.isArray(rez.choices) && rez.choices.length) {
    const m = rez.choices[0].message || {};
    if (typeof m.content === "string" && m.content.trim()) return { ...rez, model: rez.model || modelis };
  }
  const tekstas = rez && typeof rez.response === "string" ? rez.response : "";
  if (!tekstas.trim()) return null;
  return { id: "monge-cf", object: "chat.completion", model: modelis,
    choices: [{ index: 0, message: { role: "assistant", content: tekstas }, finish_reason: "stop" }] };
}

async function klaustiCloudflare(modelis, k, env) {
  const pagr = { messages: k.messages, max_tokens: k.max_tokens, temperature: k.temperature };
  const bandymai = suNuotrauka(k.messages) ? [pagr, { ...pagr, messages: beNuotrauku(k.messages) }] : [pagr];
  let paskutine = { ok: false, rusis: "kita", kodas: 502 };
  for (const b of bandymai) {
    try {
      const d = openaiFormatas(await env.AI.run(modelis, b), modelis);
      if (d) return { ok: true, duomenys: d };
    } catch (e) {
      const t = String((e && e.message) || e).toLowerCase();
      if (t.includes("neuron") || t.includes("allocation") || t.includes("4006") || t.includes("rate limit") || t.includes("capacity")) {
        // dienos nemokama dalis bendra visiems modeliams - pailsina visus Cloudflare modelius
        for (const m of CF_MODELIAI) pailseti(m, t.includes("rate limit") || t.includes("capacity") ? PAILSETI_MIN : PAILSETI_MAKS);
        return { ok: false, rusis: "riba", kodas: 429 };
      }
      paskutine = { ok: false, rusis: "kita", kodas: 502 };
    }
  }
  return paskutine;
}

export default {
  async fetch(uzk, env) {
    const kilme = uzk.headers.get("Origin") || "";
    const kelias = new URL(uzk.url).pathname;
    const groq = !!env.GROQ_KEY, cf = !!(env.AI && typeof env.AI.run === "function");
    if (uzk.method === "OPTIONS") return new Response(null, { status: leidziamaKilme(kilme) ? 204 : 403, headers: antrastes(kilme) });
    if (uzk.method === "GET" && (kelias === "/" || kelias === "/v1/busena"))
      return atsakymas(200, { ok: true, pavadinimas: "Monge AI", paruostas: groq || cf, saltiniai: { groq, cloudflare: cf },
        modeliai: MODELIAI }, kilme);
    if (uzk.method !== "POST" || kelias !== "/v1/chat") return klaida(404, "Nerasta.", kilme);
    if (!leidziamaKilme(kilme)) return klaida(403, "Ši svetainė negali naudoti Monge AI.", kilme);
    if (!uzk.headers.get("X-Monge-Klientas")) return klaida(403, "Monge AI veikia tik per Monge programą.", kilme);
    if (!groq && !cf) return klaida(503, "Monge AI dar neparuoštas: savininkas neprijungė AI.", kilme);
    const ilgis = Number(uzk.headers.get("Content-Length") || 0);
    if (ilgis > MAKS_KUNAS) return klaida(413, "Nuotrauka per didelė.", kilme);

    const ip = uzk.headers.get("CF-Connecting-IP") || "?";
    if (env.RIBA && typeof env.RIBA.limit === "function") {
      try { const { success } = await env.RIBA.limit({ key: ip }); if (!success) return klaida(429, "Per daug klausimų iš eilės. Palauk minutę.", kilme); } catch (e) { /* tęsiam be jos */ }
    }
    if (virsytaRiba(ip, Date.now())) return klaida(429, "Per daug klausimų. Palauk minutę arba įvesk savo nemokamą raktą Nustatymuose.", kilme);

    const tekstas = await uzk.text();
    if (tekstas.length > MAKS_KUNAS) return klaida(413, "Nuotrauka per didelė.", kilme);
    let k;
    try { k = JSON.parse(tekstas); } catch (e) { return klaida(400, "Netinkamas JSON.", kilme); }
    const problema = tikrintiKuna(k);
    if (problema) return klaida(400, problema, kilme);

    const sut = { messages: k.messages, temperature: Math.min(Math.max(Number(k.temperature) || 0.4, 0), 1),
      max_tokens: Math.min(Number(k.max_tokens) || MAKS_ISVESTIS, MAKS_ISVESTIS) };
    const kandidatai = eile(k.model, env, suNuotrauka(k.messages));
    let buvoRiba = false, buvoDidele = false, groqRaktasBlogas = false;
    for (const c of kandidatai) {
      if ((c.saltinis === "groq" && groqRaktasBlogas) || (pailsi.get(c.modelis) || 0) > Date.now()) continue;
      const r = c.saltinis === "groq" ? await klaustiGroq(c.modelis, sut, env) : await klaustiCloudflare(c.modelis, sut, env);
      if (r.ok) return atsakymas(200, r.duomenys, kilme);
      if (r.rusis === "riba") buvoRiba = true;
      if (r.rusis === "raktas") groqRaktasBlogas = true;
      if (r.kodas === 413) buvoDidele = true;
    }
    if (buvoDidele && !buvoRiba) return klaida(413, "Nuotrauka per didelė.", kilme);
    if (buvoRiba || !kandidatai.length)
      return klaida(429, "Nemokamas Monge AI šiandien išnaudotas. Pabandyk vėliau arba įvesk savo nemokamą raktą Nustatymuose.", kilme);
    if (groqRaktasBlogas && !cf) return klaida(502, "Monge AI raktas nebegalioja. Savininkas turi jį atnaujinti.", kilme);
    return klaida(502, "Nepavyko pasiekti AI. Pabandyk po minutės.", kilme);
  }
};
