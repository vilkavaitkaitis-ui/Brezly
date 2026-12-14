// Monge AI tarpininkas (Cloudflare Worker, nemokamas planas).
// Monge programos (kompiuterio ir telefono) siunčia klausimą čia, o tarpininkas prideda slaptą Groq raktą ir persiunčia į Groq.
// Raktas NIEKADA nerašomas į kodą ar repozitoriją: jis įvedamas Cloudflare -> Worker -> Settings -> Variables and Secrets,
// tipas „Secret“, vardas GROQ_KEY. Groq sąlygos leidžia naudoti API viešoje programoje, ES apribojimų nėra,
// Groq nemoko savo modelių iš klausimų. Gemini nemokamo lygio ES naudotojams viešoje programoje naudoti negalima.

const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
const MODELIAI = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"];
const MAKS_KUNAS = 6 * 1024 * 1024;      // nuotrauka + pokalbis
const MAKS_ZINUTES = 40;
const MAKS_ISVESTIS = 2048;
const RIBA_PER_MIN = 8;                  // vienam IP per minutę
const RIBA_PER_DIENA = 200;              // vienam IP per parą (apytiksliai, kiekviename Cloudflare taške atskirai)
const KILMES = [/^https:\/\/vilkavaitkaitis-ui\.github\.io$/, /^https:\/\/localhost$/, /^capacitor:\/\/localhost$/,
  /^http:\/\/localhost(:\d+)?$/, /^http:\/\/127\.0\.0\.1(:\d+)?$/, /^https:\/\/brezly\.pages\.dev$/];

const skaitliai = new Map();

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

export default {
  async fetch(uzk, env) {
    const kilme = uzk.headers.get("Origin") || "";
    const kelias = new URL(uzk.url).pathname;
    if (uzk.method === "OPTIONS") return new Response(null, { status: leidziamaKilme(kilme) ? 204 : 403, headers: antrastes(kilme) });
    if (uzk.method === "GET" && (kelias === "/" || kelias === "/v1/busena"))
      return atsakymas(200, { ok: true, pavadinimas: "Monge AI", paruostas: !!env.GROQ_KEY, modeliai: MODELIAI }, kilme);
    if (uzk.method !== "POST" || kelias !== "/v1/chat") return klaida(404, "Nerasta.", kilme);
    if (!leidziamaKilme(kilme)) return klaida(403, "Ši svetainė negali naudoti Monge AI.", kilme);
    if (!uzk.headers.get("X-Monge-Klientas")) return klaida(403, "Monge AI veikia tik per Monge programą.", kilme);
    if (!env.GROQ_KEY) return klaida(503, "Monge AI dar neparuoštas: savininkas neįvedė rakto.", kilme);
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

    const kunas = { model: k.model, messages: k.messages, temperature: Math.min(Math.max(Number(k.temperature) || 0.4, 0), 1),
      max_tokens: Math.min(Number(k.max_tokens) || MAKS_ISVESTIS, MAKS_ISVESTIS), stream: false };
    let r;
    try {
      r = await fetch(GROQ_URL, { method: "POST", body: JSON.stringify(kunas),
        headers: { "Content-Type": "application/json", "Authorization": "Bearer " + env.GROQ_KEY } });
    } catch (e) {
      return klaida(502, "Nepavyko pasiekti AI. Pabandyk po minutės.", kilme);
    }
    const ats = await r.text();
    // Groq klaidų tekste gali būti informacijos apie raktą - persiunčiam tik kodą ir trumpą pranešimą
    if (r.status !== 200) {
      const pr = r.status === 429 ? "Nemokamas Monge AI limitas šiuo metu išnaudotas. Pabandyk vėliau arba įvesk savo nemokamą raktą Nustatymuose."
        : r.status === 401 || r.status === 403 ? "Monge AI raktas nebegalioja. Savininkas turi jį atnaujinti."
        : r.status === 404 ? "model not found" : r.status === 413 ? "Nuotrauka per didelė." : "AI grąžino klaidą (" + r.status + ").";
      return klaida(r.status === 401 || r.status === 403 ? 502 : r.status, pr, kilme);
    }
    return atsakymas(200, ats, kilme);
  }
};
