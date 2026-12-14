/* Monge telefonui (iPhone ir Android). Vienas failas, be bibliotekų.
   AI kviečiamas tiesiai iš telefono su studento raktu (Gemini, Groq arba Claude). Raktas ir pokalbis - tik šio telefono
   atmintyje (localStorage). Nuotraukos siunčiamos tik su tuo klausimu ir neišsaugomos.
   duomenys.json sugeneruoja irankiai/telefonas.py iš tų pačių šaltinių kaip kompiuterio Monge: programos.py (programos,
   temos), korepetitorius.sistema(..., telefonas=True) (AI instrukcijos), ai_tiekejai.py (modeliai), zinynas.json (atmintinė). */
"use strict";

/* ================================================================ grynos funkcijos (testuojamos Node) */
const MAKS_ZYMIU = 3, SKAITMUO = "①②③④⑤";

/* AI atsakymas -> {tekstas be žymių, zymes:[{nr,y,x,pavadinimas}]}; žymė [[rodyk y=… x=… | pavadinimas]], skalė 0–1000.
   Ta pati logika kaip programos.istraukti_zymes (Python). */
function istrauktiZymes(tekstas) {
  const zymes = [];
  let svarus = String(tekstas || "").replace(/\[\[\s*rodyk\b([^\]]*)\]\]/gi, (_, vidus) => {
    const y = vidus.match(/\by\s*[=:]\s*(\d{1,4}(?:\.\d+)?)/i), x = vidus.match(/\bx\s*[=:]\s*(\d{1,4}(?:\.\d+)?)/i);
    if (!y || !x || zymes.length >= MAKS_ZYMIU) return "";
    const pav = vidus.includes("|") ? vidus.split("|").slice(1).join("|").trim().replace(/^["'„“”]+|["'„“”]+$/g, "") : "";
    const riba = v => Math.max(0, Math.min(1000, Math.round(parseFloat(v))));
    zymes.push({ nr: zymes.length + 1, y: riba(y[1]), x: riba(x[1]), pavadinimas: pav.slice(0, 60) });
    return `**${SKAITMUO[zymes.length - 1]}**`;
  });
  svarus = svarus.replace(/[ \t]{2,}/g, " ").replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim();
  return { tekstas: svarus, zymes };
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

/* Saugus mažas markdown: **paryškinta**, `kodas`, sąrašai, pastraipos. */
function md(t) {
  const eil = esc(t).split(/\n/); let html = "", sar = null;
  const vidus = s => s.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>");
  for (const e of eil) {
    const n = e.match(/^\s*(\d+)[.)]\s+(.*)$/), b = e.match(/^\s*[-*•]\s+(.*)$/);
    if (n || b) {
      const tipas = n ? "ol" : "ul";
      if (sar !== tipas) { if (sar) html += `</${sar}>`; html += `<${tipas}>`; sar = tipas; }
      html += `<li>${vidus(n ? n[2] : b[1])}</li>`; continue;
    }
    if (sar) { html += `</${sar}>`; sar = null; }
    if (e.trim()) html += `<p>${vidus(e.replace(/^#+\s*/, ""))}</p>`;
  }
  return html + (sar ? `</${sar}>` : "");
}

class AIKlaida extends Error {
  constructor(kodas, zinute) { super(zinute); this.kodas = kodas; }
}

/* HTTP atsakymas -> AIKlaida (kaip ai_tiekejai._klaida_is) */
function klaidaIs(vardas, kodas, tekstas, t) {
  const m = String(tekstas || "").toLowerCase();
  if (kodas === 401 || kodas === 403 || (kodas === 400 && (m.includes("api key") || m.includes("api_key"))))
    return new AIKlaida("raktas", t("{} raktas netinka. Patikrink jį Nustatymuose.", vardas));
  if (kodas === 429) return new AIKlaida("limitas", t("Nemokamas {} limitas kol kas išnaudotas. Pabandyk po minutės.", vardas));
  if (kodas === 404 || (m.includes("not found") && m.includes("model"))) return new AIKlaida("modelis", t("{} nebeturi šio modelio.", vardas));
  if (kodas === 413 || m.includes("too large") || m.includes("request payload size")) return new AIKlaida("priedas", t("Failas per didelis. Nufotografuok iš naujo arba įkelk mažesnį PDF."));
  if (kodas >= 500) return new AIKlaida("tiekejas", t("{} šiuo metu neatsako. Pabandyk po kelių minučių.", vardas));
  return new AIKlaida("kita", t("{} grąžino klaidą ({}).", vardas, kodas));
}

/* Monge AI (be rakto): adresas ateina iš duomenys.json (ai_tiekejai.MONGE_AI_URL) */
const MONGE = { url: "" };

/* Užklausų kūnai - kaip ai_tiekejai.py */
function uzklausa(tiekejas, raktas, modelis, sistema, zinutes, maks) {
  if (tiekejas === "gemini") {
    const contents = zinutes.map(z => ({
      role: z.role === "assistant" ? "model" : "user",
      parts: [...(z.priedai || []).map(p => ({ inlineData: { mimeType: p.tipas, data: p.duomenys } })), ...(z.tekstas ? [{ text: z.tekstas }] : [])]
    }));
    return { url: `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(modelis)}:generateContent`,
      antrastes: { "x-goog-api-key": raktas },
      kunas: { systemInstruction: { parts: [{ text: sistema }] }, contents, generationConfig: { temperature: 0.4, maxOutputTokens: maks } } };
  }
  if (tiekejas === "groq" || tiekejas === "monge") {
    const messages = [{ role: "system", content: sistema }];
    for (const z of zinutes) {
      if (z.role === "assistant") { messages.push({ role: "assistant", content: z.tekstas || "" }); continue; }
      const turinys = [{ type: "text", text: z.tekstas || "-" }, ...(z.priedai || []).map(p => ({ type: "image_url", image_url: { url: `data:${p.tipas};base64,${p.duomenys}` } }))];
      messages.push({ role: "user", content: turinys.length > 1 ? turinys : turinys[0].text });
    }
    const kunas = { model: modelis, messages, temperature: 0.4, max_tokens: maks };
    if (tiekejas === "monge") return { url: MONGE.url.replace(/\/+$/, "") + "/v1/chat", antrastes: { "X-Monge-Klientas": "telefonas" }, kunas };
    return { url: "https://api.groq.com/openai/v1/chat/completions", antrastes: { Authorization: `Bearer ${raktas}` }, kunas };
  }
  const messages = zinutes.map(z => ({ role: z.role, content: [
    ...(z.priedai || []).map(p => ({ type: p.tipas === "application/pdf" ? "document" : "image", source: { type: "base64", media_type: p.tipas, data: p.duomenys } })),
    { type: "text", text: z.tekstas || "-" }] }));
  return { url: "https://api.anthropic.com/v1/messages",
    antrastes: { "x-api-key": raktas, "anthropic-version": "2023-06-01", "anthropic-dangerous-direct-browser-access": "true" },
    kunas: { model: modelis, max_tokens: maks, system: sistema, messages } };
}

function atsakymoTekstas(tiekejas, d) {
  if (tiekejas === "gemini") {
    const k = (d.candidates || [])[0];
    return ((k && k.content && k.content.parts) || []).filter(p => !p.thought).map(p => p.text || "").join("");
  }
  if (tiekejas === "groq" || tiekejas === "monge") {
    const p = (d.choices || [])[0];
    return String((p && p.message && p.message.content) || "").replace(/<think>[\s\S]*?<\/think>/g, "").trim();
  }
  return (d.content || []).filter(b => b.type === "text").map(b => b.text).join("");
}

if (typeof module !== "undefined") module.exports = { istrauktiZymes, md, esc, klaidaIs, uzklausa, atsakymoTekstas, AIKlaida, MONGE };

/* ================================================================ programėlė */
if (typeof document !== "undefined") (() => {
  const $ = s => document.querySelector(s);
  const LS = "monge.nust", LS_POK = "monge.pokalbis", MAKS_ISTORIJA = 12, MAKS_ISVESTIS = 2048, MAKS_FAILAS = 10 * 1024 * 1024;
  const REZIMAI = [["mokytis", "Mokytis"], ["pagalba", "Greita pagalba"], ["atsiskaitymas", "Atsiskaitymas"]];
  const NUOTR_KL = [["Kas čia matosi?", "Kas čia matosi ir ką tai reiškia?"], ["Ką spausti toliau?", "Ką spausti toliau? Parodyk."], ["Ar teisingai darau?", "Ar teisingai darau? Kas ne taip?"]];
  const PO_ATS = [["Paaiškink paprasčiau", "Paaiškink paprasčiau."], ["Kita užduotis", "Duok kitą užduotį."]];
  const PATIKRINK = "Padariau – patikrink";

  /* ---------- kalba ---------- */
  const EN = {
    "Mokytis": "Learn", "Greita pagalba": "Quick help", "Atsiskaitymas": "Hand-in check",
    "Kas čia matosi?": "What am I looking at?", "Ką spausti toliau?": "What do I tap next?", "Ar teisingai darau?": "Am I doing it right?",
    "Kas čia matosi ir ką tai reiškia?": "What is on this photo and what does it mean?", "Ką spausti toliau? Parodyk.": "What do I click next? Show me.",
    "Ar teisingai darau? Kas ne taip?": "Am I doing it right? What is wrong?",
    "Paaiškink paprasčiau": "Explain more simply", "Paaiškink paprasčiau.": "Explain more simply.", "Kita užduotis": "Next task", "Duok kitą užduotį.": "Give me the next task.",
    "Padariau – patikrink": "I did it – check it", "Padariau – patikrink.": "I did it – check it.",
    "Ką nori išmokti {}?": "What do you want to learn in {}?",
    "Pasirink temą arba nufotografuok kompiuterio ekraną – paaiškinsiu ir parodysiu, kur spausti.": "Pick a topic or take a photo of your computer screen – I'll explain and show you where to click.",
    "Nufotografuok ekraną": "Photograph the screen", "Telefonu nufotografuok {} langą – pažymėsiu, kur spausti": "Take a photo of the {} window – I'll mark where to click",
    "Įkelk užduotį": "Upload the task", "PDF ar nuotrauka – gausi planą žingsniais": "PDF or photo – you'll get a step-by-step plan",
    "Mokytis nuo nulio": "Learn from scratch", "Niekada nedirbai su {} – pradėsim nuo pirmo failo": "Never used {}? We'll start from the first file",
    "Temos eilės tvarka": "Topics in order", "Noriu išmokti {} nuo nulio.": "I want to learn {} from scratch.", "Išmokyk mane: {}.": "Teach me: {}.",
    "Klausk Monge": "Ask Monge", "Klausk apie nuotrauką": "Ask about the photo",
    "Klausimas": "Question", "Siųsti": "Send", "Fotografuoti ekraną ar brėžinį": "Photograph the screen or drawing", "Pridėti užduotį ar nuotrauką": "Add a task or a photo",
    "Pašalinti": "Remove", "Nuotrauka": "Photo", "Galvoju…": "Thinking…", "Nepavyko": "That didn't work", "Bandyti dar kartą": "Try again", "Nustatymai": "Settings",
    "Korepetitorius": "Tutor", "Atmintinė": "Cheat sheet", "Naujas pokalbis": "New chat", "Programa": "Program", "Režimas": "Mode", "Skiltys": "Sections",
    "Mokomės: {}": "Now learning: {}", "Nuotrauka su žymėmis": "Photo with marks", "Čia": "Here",
    "Pažiūrėk į šią nuotrauką: kas čia vyksta ir ką daryti toliau?": "Look at this photo: what is going on and what should I do next?",
    "Čia mano užduotis. Išskaidyk ją į žingsnius: kokio formato lapas, kokie vaizdai ir masteliai, nuo ko pradėti.": "Here is my task. Break it into steps: sheet size, which views and scales, where to start.",
    "Standartų atmintinė": "Standards cheat sheet", "Veikia ir be interneto.": "Works offline too.",
    "Prijunk nemokamą AI": "Connect a free AI", "Monge veikia su tavo paties AI raktu – taip programėlė lieka nemokama.": "Monge works with your own AI key – that's how the app stays free.",
    "Atidaryk {} raktų puslapį": "Open the {} keys page", "Atidaryti": "Open", "Sukurk raktą ir nukopijuok jį": "Create a key and copy it",
    "Įklijuok raktą čia": "Paste the key here", "Raktas": "Key", "Patikrinti ir išsaugoti": "Check and save", "Tikrinu…": "Checking…",
    "Raktas lieka tik šiame telefone ir siunčiamas tik {}, kai klausi.": "The key stays on this phone and is sent only to {} when you ask.",
    "Kol kas tik apsižiūrėti": "Just look around for now", "Prijungta. Klausk ko nori.": "Connected. Ask away.", "Įklijuok raktą.": "Paste a key.",
    "nemokamai, rekomenduojama": "free, recommended", "nemokamai": "free", "mokamas": "paid",
    "AI": "AI", "Raktas įvestas ({})": "Key saved ({})", "Rakto nėra": "No key yet", "Įvesti raktą": "Enter key", "Pakeisti raktą": "Change key", "Ištrinti raktą": "Delete key",
    "Kalba": "Language", "Pokalbis": "Chat", "Išvalyti pokalbį": "Clear chat", "Pokalbis išvalytas.": "Chat cleared.",
    "Pokalbis ir raktas saugomi tik šiame telefone.": "The chat and the key are stored only on this phone.",
    "Apie": "About", "Įdiegti programėlę": "Install the app", "Įdiegti": "Install",
    "Monge {} telefonui.": "Monge {} for phones.",
    "Kompiuteryje Monge dar mato programos langą (Ctrl+Alt+K) ir pats perskaito brėžinį ar modelį.": "On a computer Monge also sees the program window (Ctrl+Alt+K) and reads the drawing or model itself.",
    "Nuotraukos siunčiamos tik tavo pasirinktam AI kartu su tuo klausimu ir niekur neišsaugomos.": "Photos are sent only to the AI you chose, with that question, and are never saved.",
    "Monge – nepriklausoma programa, nesusijusi su Autodesk, Inc. ar Dassault Systèmes. AutoCAD, Inventor, Revit ir Fusion yra Autodesk, Inc. prekės ženklai, SOLIDWORKS – Dassault Systèmes prekės ženklas.":
      "Monge is an independent app, not affiliated with Autodesk, Inc. or Dassault Systèmes. AutoCAD, Inventor, Revit and Fusion are trademarks of Autodesk, Inc.; SOLIDWORKS is a trademark of Dassault Systèmes.",
    "Įsidiek Monge: Safari apačioje spausk „Bendrinti“, tada „Į pradžios ekraną“.": "Install Monge: in Safari tap „Share“, then „Add to Home Screen“.",
    "Įsidiek Monge į telefoną – atsidarys kaip programėlė ir veiks be naršyklės juostos.": "Install Monge on your phone – it opens like an app, without the browser bar.",
    "Pirma prijunk nemokamą AI.": "Connect a free AI first.", "Neprisijungta prie interneto. Atmintinė veikia ir be jo.": "No internet connection. The cheat sheet works offline.",
    "Failas per didelis (iki 10 MB).": "The file is too large (up to 10 MB).", "Šio failo tipo Monge nepriima.": "Monge can't use this file type.",
    "{} nemato PDF. Įkelk nuotrauką arba pasirink Gemini.": "{} can't read PDFs. Upload a photo or choose Gemini.",
    "Nepavyko perskaityti nuotraukos.": "Couldn't read the photo.", "Atsakymas tuščias. Paklausk dar kartą.": "Empty answer. Ask again.",
    "{} raktas netinka. Patikrink jį Nustatymuose.": "The {} key doesn't work. Check it in Settings.",
    "nemokamai, be rakto": "free, no key", "nemokamai su savo raktu, skaito PDF": "free with your own key, reads PDF",
    "nemokamai su savo raktu": "free with your own key",
    "Raktas nereikalingas. Klausimai ir nuotraukos per Monge tarpininką siunčiami Groq, kuris jų nenaudoja modeliams mokyti.": "No key needed. Questions and photos go through the Monge relay to Groq, which doesn't use them to train models.",
    "Šiam AI reikia tavo paties rakto. Arba pasirink Monge AI – jis veikia be rakto.": "This AI needs your own key. Or choose Monge AI – it works without a key.",
    "Nemokamas {} limitas kol kas išnaudotas. Pabandyk po minutės.": "The free {} limit is used up for now. Try again in a minute.",
    "{} nebeturi šio modelio.": "{} no longer has this model.", "Failas per didelis. Nufotografuok iš naujo arba įkelk mažesnį PDF.": "The file is too large. Take the photo again or upload a smaller PDF.",
    "{} šiuo metu neatsako. Pabandyk po kelių minučių.": "{} isn't responding right now. Try again in a few minutes.", "{} grąžino klaidą ({}).": "{} returned an error ({}).",
    "Nepavyko pasiekti {}. Patikrink internetą.": "Couldn't reach {}. Check your internet.", "AI nustatymai": "AI settings",
    "Užduotis: {}": "Task: {}", "Atsisakyti": "Cancel"
  };
  const M = { d: null, nust: null, zinutes: [], laukia: false, foto: null, failas: null, uzduotis: null, laukiaPatikrinimo: false, praleista: false, idiegimas: null };
  const t = (s, ...a) => { let r = M.nust && M.nust.kalba === "en" ? (EN[s] ?? s) : s; for (const x of a) r = r.replace("{}", x); return r; };

  /* ---------- atmintis ---------- */
  function skaitytiNust() {
    let n = {}; try { n = JSON.parse(localStorage.getItem(LS) || "{}") || {}; } catch (e) { n = {}; }
    const kalba = n.kalba || ((navigator.language || "lt").toLowerCase().startsWith("lt") ? "lt" : "en");
    return { tiekejas: n.tiekejas in (M.d.tiekejai || {}) ? n.tiekejas : ("monge" in (M.d.tiekejai || {}) ? "monge" : "gemini"), raktai: n.raktai || {}, programa: n.programa || "autocad",
      rezimas: REZIMAI.some(r => r[0] === n.rezimas) ? n.rezimas : "mokytis", kalba: kalba === "en" ? "en" : "lt", programaPasirinkta: !!n.programa };
  }
  function saugoti() { try { localStorage.setItem(LS, JSON.stringify(M.nust)); } catch (e) {} }
  function saugotiPokalbi() {
    try { localStorage.setItem(LS_POK, JSON.stringify(M.zinutes.slice(-30).map(z => ({ role: z.role, tekstas: z.tekstas, zymes: z.zymes, klaida: z.klaida, kodas: z.kodas, failas: z.failas, buvoFoto: !!z.img || z.buvoFoto })))); } catch (e) {}
  }
  const raktas = () => (M.nust.raktai[M.nust.tiekejas] || "").trim();
  const prog = () => M.d.programos.find(p => p.id === M.nust.programa) || M.d.programos[0];
  const tiek = () => M.d.tiekejai[M.nust.tiekejas];
  const turiRakta = () => !!raktas() || !!(tiek() || {}).be_rakto;

  function pranesti(tekstas) {
    const p = $("#pranesimas"); p.textContent = tekstas; p.hidden = false;
    clearTimeout(pranesti.l); pranesti.l = setTimeout(() => { p.hidden = true; }, 3400);
  }

  /* ---------- AI ---------- */
  async function klaustiAI(sistema, zinutes, tiekejas = M.nust.tiekejas, rkt = raktas()) {
    const T = M.d.tiekejai[tiekejas];
    let paskutine = null;
    for (const modelis of T.modeliai) {
      const u = uzklausa(tiekejas, rkt, modelis, sistema, zinutes, MAKS_ISVESTIS);
      const ab = new AbortController(), laikas = setTimeout(() => ab.abort(), 90000);
      let r;
      try {
        r = await fetch(u.url, { method: "POST", headers: { "Content-Type": "application/json", ...u.antrastes }, body: JSON.stringify(u.kunas), signal: ab.signal });
      } catch (e) {
        throw new AIKlaida("tinklas", navigator.onLine === false ? t("Neprisijungta prie interneto. Atmintinė veikia ir be jo.") : t("Nepavyko pasiekti {}. Patikrink internetą.", T.pavadinimas));
      } finally { clearTimeout(laikas); }
      const tekstas = await r.text();
      if (!r.ok && tiekejas === "monge" && [403, 429, 503].includes(r.status)) {
        let pr = ""; try { pr = (JSON.parse(tekstas).error || {}).message || ""; } catch (e) {}
        throw new AIKlaida(r.status === 429 ? "limitas" : "tiekejas", M.nust.kalba === "lt" && pr ? pr
          : r.status === 429 ? t("Nemokamas {} limitas kol kas išnaudotas. Pabandyk po minutės.", T.pavadinimas) : t("{} šiuo metu neatsako. Pabandyk po kelių minučių.", T.pavadinimas));
      }
      if (!r.ok) {
        const k = klaidaIs(T.pavadinimas, r.status, tekstas, t);
        if (k.kodas === "modelis") { paskutine = k; continue; }
        throw k;
      }
      let d; try { d = JSON.parse(tekstas); } catch (e) { throw new AIKlaida("kita", t("Atsakymas tuščias. Paklausk dar kartą.")); }
      const ats = atsakymoTekstas(tiekejas, d);
      if (!ats.trim()) throw new AIKlaida("turinys", t("Atsakymas tuščias. Paklausk dar kartą."));
      return ats;
    }
    throw paskutine || new AIKlaida("modelis", t("{} nebeturi šio modelio.", T.pavadinimas));
  }
  function sistema() {
    const s = M.d.sistemos[M.nust.programa][M.nust.rezimas];
    return M.nust.kalba === "en" ? s.replace("Atsakyk lietuviškai.", "Answer in English.") : s;
  }

  /* ---------- failai ---------- */
  async function suspausti(failas) {
    const url = URL.createObjectURL(failas);
    try {
      const img = await new Promise((ok, ne) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ne; i.src = url; });
      const k = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight, 1));
      const w = Math.max(1, Math.round(img.naturalWidth * k)), h = Math.max(1, Math.round(img.naturalHeight * k));
      const c = document.createElement("canvas"); c.width = w; c.height = h;
      c.getContext("2d").drawImage(img, 0, 0, w, h);
      const src = c.toDataURL("image/jpeg", 0.82);
      return { tipas: "image/jpeg", duomenys: src.split(",")[1], src, plotis: w, aukstis: h, vardas: failas.name || "nuotrauka.jpg" };
    } finally { URL.revokeObjectURL(url); }
  }
  function base64(failas) {
    return new Promise((ok, ne) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(",")[1]); r.onerror = ne; r.readAsDataURL(failas); });
  }
  async function priimtiFaila(failas, kaipFoto) {
    if (!failas) return;
    if (failas.size > MAKS_FAILAS * 3) { pranesti(t("Failas per didelis (iki 10 MB).")); return; }
    try {
      if (failas.type === "application/pdf" || /\.pdf$/i.test(failas.name || "")) {
        if (failas.size > MAKS_FAILAS) { pranesti(t("Failas per didelis (iki 10 MB).")); return; }
        if (!tiek().priedai.includes("application/pdf")) { pranesti(t("{} nemato PDF. Įkelk nuotrauką arba pasirink Gemini.", tiek().pavadinimas)); return; }
        M.failas = { tipas: "application/pdf", duomenys: await base64(failas), vardas: failas.name || "uzduotis.pdf" };
      } else if ((failas.type || "").startsWith("image/") || /\.(jpe?g|png|webp|heic|heif)$/i.test(failas.name || "")) {
        const f = await suspausti(failas);
        if (kaipFoto) M.foto = f; else M.failas = f;
      } else { pranesti(t("Šio failo tipo Monge nepriima.")); return; }
    } catch (e) { pranesti(t("Nepavyko perskaityti nuotraukos.")); return; }
    piestiPriedus();
    if (M.laukiaPatikrinimo && M.foto) { M.laukiaPatikrinimo = false; siusti(t(PATIKRINK + ".")); return; }
    $("#klausimas").focus({ preventScroll: true });
  }

  /* ---------- siuntimas ---------- */
  async function siusti(tekstas) {
    if (M.laukia) return;
    const iv = $("#klausimas");
    tekstas = String(tekstas ?? iv.value).trim();
    const foto = M.foto, failas = M.failas;
    if (!tekstas && !foto && !failas) return;
    if (!turiRakta()) { pranesti(t("Pirma prijunk nemokamą AI.")); rodytiRakta(); return; }
    if (!tekstas && foto) tekstas = t("Pažiūrėk į šią nuotrauką: kas čia vyksta ir ką daryti toliau?");
    if (!tekstas && failas) tekstas = t("Čia mano užduotis. Išskaidyk ją į žingsnius: kokio formato lapas, kokie vaizdai ir masteliai, nuo ko pradėti.");
    if (failas) M.uzduotis = failas;
    iv.value = ""; aukstis(iv);
    M.zinutes.push({ role: "user", tekstas, img: foto && foto.src, failas: failas && failas.vardas });
    M.foto = null; M.failas = null; M.laukia = true; M.laukiaPatikrinimo = false;
    piestiPriedus(); piestiZinutes(); slinkti();

    const istorija = M.zinutes.slice(0, -1).filter(z => !z.klaida).slice(-MAKS_ISTORIJA)
      .map(z => ({ role: z.role, tekstas: (z.role === "user" && (z.img || z.buvoFoto) ? "(su nuotrauka) " : "") + z.tekstas }));
    let klausimas = tekstas;
    if (M.uzduotis && !failas) klausimas = `(Užduoties failas: ${M.uzduotis.vardas})\n` + klausimas;
    if (foto) klausimas = `(Pridėta telefonu padaryta nuotrauka, ${foto.plotis}×${foto.aukstis} px.)\n` + klausimas;
    const priedai = [];
    if (M.uzduotis) priedai.push({ tipas: M.uzduotis.tipas, duomenys: M.uzduotis.duomenys });
    if (foto) priedai.push({ tipas: foto.tipas, duomenys: foto.duomenys });
    let rez;
    try {
      const ats = await klaustiAI(sistema(), [...istorija, { role: "user", tekstas: klausimas, priedai }]);
      const { tekstas: svarus, zymes } = istrauktiZymes(ats);
      rez = { role: "assistant", tekstas: svarus, zymes: foto ? zymes : [], img: foto && zymes.length ? foto.src : null };
    } catch (e) {
      rez = { role: "assistant", klaida: e.message || String(e), kodas: e.kodas || "kita" };
    }
    M.laukia = false;
    M.zinutes.push(rez); M.paskutinis = { tekstas, foto, failas };
    saugotiPokalbi(); piestiPriedus(); piestiZinutes(); slinkti(rez.img ? "nuotr" : null);
  }
  function kartoti() {
    const p = M.paskutinis; if (!p) return;
    M.zinutes = M.zinutes.slice(0, -2); M.foto = p.foto; M.failas = p.failas; siusti(p.tekstas);
  }
  function patikrink() {
    if (!turiRakta()) { pranesti(t("Pirma prijunk nemokamą AI.")); rodytiRakta(); return; }
    M.laukiaPatikrinimo = true; $("#kameraIvestis").click();
  }

  /* ---------- piešimas ---------- */
  function aukstis(el) { el.style.height = "auto"; el.style.height = Math.min(el.scrollHeight, 140) + "px"; }
  function slinkti(kur) {
    requestAnimationFrame(() => {
      const visi = document.querySelectorAll(".zin"), pask = visi[visi.length - 1];
      if (kur === "nuotr" && pask) pask.scrollIntoView({ block: "start", behavior: "smooth" });
      else window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
    });
  }
  function piestiProgramas() {
    $("#programos").setAttribute("aria-label", t("Programa"));
    $("#programos").innerHTML = M.d.programos.map(p =>
      `<button type="button" data-prog="${esc(p.id)}" aria-pressed="${p.id === M.nust.programa}">${esc(p.pavadinimas)}</button>`).join("");
    $("#rezimai").setAttribute("aria-label", t("Režimas"));
    $("#rezimai").innerHTML = REZIMAI.map(([id, pav]) =>
      `<button type="button" role="tab" data-rez="${id}" aria-selected="${id === M.nust.rezimas}">${esc(t(pav))}</button>`).join("");
  }
  function piestiPriedus() {
    const p = $("#priedai"), d = [];
    if (M.foto) d.push(`<span class="cip"><img src="${esc(M.foto.src)}" alt=""><span class="pav">${esc(t("Nuotrauka"))}</span><button type="button" data-salinti="foto" aria-label="${esc(t("Pašalinti"))}"><svg width="18" height="18" aria-hidden="true"><use href="#i-x"/></svg></button></span>`);
    if (M.failas) d.push(`<span class="cip">${M.failas.src ? `<img src="${esc(M.failas.src)}" alt="">` : ""}<span class="pav">${esc(t("Užduotis: {}", M.failas.vardas))}</span><button type="button" data-salinti="failas" aria-label="${esc(t("Pašalinti"))}"><svg width="18" height="18" aria-hidden="true"><use href="#i-x"/></svg></button></span>`);
    p.innerHTML = d.join(""); p.hidden = !d.length;
    const g = $("#greitiKl");
    g.hidden = !M.foto || M.laukia;
    g.innerHTML = M.foto ? NUOTR_KL.map(([pav], i) => `<button type="button" data-nkl="${i}">${esc(t(pav))}</button>`).join("") : "";
    $("#klausimas").placeholder = M.foto ? t("Klausk apie nuotrauką") : t("Klausk Monge");
    $("#siustiBtn").disabled = M.laukia;
  }
  function piestiZinutes() {
    const z = $("#zinutes"), P = prog();
    $("#naujas").hidden = !M.zinutes.length;
    if (!M.zinutes.length && !M.laukia) {
      const diegti = idiegimoPatarimas();
      z.innerHTML = `<div class="tuscia">
        ${diegti}
        <h1>${esc(t("Ką nori išmokti {}?", P.pavadinimas))}</h1>
        <p>${esc(t("Pasirink temą arba nufotografuok kompiuterio ekraną – paaiškinsiu ir parodysiu, kur spausti."))}</p>
        <div class="veiksmai">
          <button type="button" class="veiksmas pagr" data-veiksmas="foto"><span class="ik"><svg width="22" height="22" aria-hidden="true"><use href="#i-kamera"/></svg></span><span><b>${esc(t("Nufotografuok ekraną"))}</b><span>${esc(t("Telefonu nufotografuok {} langą – pažymėsiu, kur spausti", P.pavadinimas))}</span></span></button>
          <button type="button" class="veiksmas" data-veiksmas="failas"><span class="ik"><svg width="20" height="20" aria-hidden="true"><use href="#i-sasaga"/></svg></span><span><b>${esc(t("Įkelk užduotį"))}</b><span>${esc(t("PDF ar nuotrauka – gausi planą žingsniais"))}</span></span></button>
          <button type="button" class="veiksmas" data-tema="nulis"><span class="ik" aria-hidden="true">0</span><span><b>${esc(t("Mokytis nuo nulio"))}</b><span>${esc(t("Niekada nedirbai su {} – pradėsim nuo pirmo failo", P.pavadinimas))}</span></span></button>
        </div>
        <h2 class="temos-ant">${esc(t("Temos eilės tvarka"))}</h2>
        <ol class="temos">${P.temos.map((tm, i) => `<li><button type="button" data-tema="${esc(tm.id)}"><span class="nr">${String(i + 1).padStart(2, "0")}</span>${esc(M.nust.kalba === "en" ? tm.en : tm.lt)}</button></li>`).join("")}</ol>
      </div>`;
      return;
    }
    const pask = M.zinutes[M.zinutes.length - 1];
    z.innerHTML = M.zinutes.map((m, i) => {
      if (m.role === "user") return `<div class="zin man">${m.img ? `<img src="${esc(m.img)}" alt="${esc(t("Nuotrauka"))}">` : ""}${m.failas ? `<span class="failas-zyma">${esc(m.failas)}</span>` : ""}<div class="burb">${esc(m.tekstas)}</div></div>`;
      if (m.klaida) return `<div class="zin"><div class="klaida"><b>${esc(t("Nepavyko"))}</b><span>${esc(m.klaida)}</span>${m.kodas === "raktas" ? `<a class="mygt" href="#nustatymai">${esc(t("AI nustatymai"))}</a>` : i === M.zinutes.length - 1 ? `<button type="button" class="mygt" data-kartoti="1">${esc(t("Bandyti dar kartą"))}</button>` : ""}</div></div>`;
      const fig = m.img && (m.zymes || []).length ? `<figure class="nuotr"><div class="nuotr-v"><img src="${esc(m.img)}" alt="${esc(t("Nuotrauka su žymėmis"))}">${m.zymes.map(zm => `<span class="zyme" style="left:${zm.x / 10}%;top:${zm.y / 10}%" aria-hidden="true">${zm.nr}</span>`).join("")}</div><figcaption><ol>${m.zymes.map(zm => `<li>${esc(zm.pavadinimas || t("Čia"))}</li>`).join("")}</ol></figcaption></figure>` : "";
      return `<div class="zin ai-zin"><div class="ai-galva" aria-hidden="true"><i></i>monge<span>${esc(P.pavadinimas)}</span></div><div class="ai" translate="no">${md(m.tekstas)}</div>${fig}</div>`;
    }).join("")
      + (M.laukia ? `<div class="zin"><div class="galvoja" role="status"><span class="skenas" aria-hidden="true"></span>${esc(t("Galvoju…"))}</div></div>` : "")
      + (!M.laukia && pask && pask.role === "assistant" && !pask.klaida && M.nust.rezimas === "mokytis"
        ? `<div class="po-atsakymo"><button type="button" class="mygt pagr" data-veiksmas="patikrink"><svg width="18" height="18" aria-hidden="true"><use href="#i-kamera"/></svg>${esc(t(PATIKRINK))}</button>${PO_ATS.map(([pav], i) => `<button type="button" class="mygt" data-poats="${i}">${esc(t(pav))}</button>`).join("")}</div>` : "");
  }
  function idiegimoPatarimas() {
    if (window.Capacitor || matchMedia("(display-mode: standalone)").matches || navigator.standalone) return "";
    if (/iphone|ipad|ipod/i.test(navigator.userAgent)) return `<div class="idiegti"><svg width="30" height="30" aria-hidden="true"><use href="#zenklas"/></svg><span>${esc(t("Įsidiek Monge: Safari apačioje spausk „Bendrinti“, tada „Į pradžios ekraną“."))}</span></div>`;
    if (M.idiegimas) return `<div class="idiegti"><span>${esc(t("Įsidiek Monge į telefoną – atsidarys kaip programėlė ir veiks be naršyklės juostos."))}</span><button type="button" class="mygt" data-veiksmas="idiegti">${esc(t("Įdiegti"))}</button></div>`;
    return "";
  }

  function piestiAtmintine() {
    const en = M.nust.kalba === "en";
    $("#v-atmintine").innerHTML = `<h1 class="puslapio-ant" id="atm-ant">${esc(t("Standartų atmintinė"))}</h1><p class="puslapio-po">${esc(t("Veikia ir be interneto."))}</p>
      <div class="atm">${M.d.atmintine.map((s, i) => `<details${i === 0 ? " open" : ""}><summary>${esc(en ? s.pavadinimas_en || s.pavadinimas : s.pavadinimas)}</summary>
        <dl>${(s.eilutes || []).map(e => { const a = en && e.length >= 4 ? [e[2], e[3]] : [e[0], e[1]]; return `<dt>${esc(a[0])}</dt><dd>${esc(a[1])}</dd>`; }).join("")}</dl>
        ${s.pastaba ? `<p class="pastaba">${esc(en ? s.pastaba_en || s.pastaba : s.pastaba)}</p>` : ""}</details>`).join("")}</div>`;
  }

  function piestiNustatymus() {
    const T = tiek(), r = raktas();
    const tiekejai = Object.entries(M.d.tiekejai).map(([id, x]) => `<label><input type="radio" name="tiekejas" value="${id}" ${id === M.nust.tiekejas ? "checked" : ""}><span>${esc(x.pavadinimas)}<small>${esc(t(x.be_rakto ? "nemokamai, be rakto" : id === "gemini" ? "nemokamai su savo raktu, skaito PDF" : x.nemokamas ? "nemokamai su savo raktu" : "mokamas"))}</small></span></label>`).join("");
    $("#v-nustatymai").innerHTML = `<h1 class="puslapio-ant" id="nust-ant">${esc(t("Nustatymai"))}</h1>
      ${M.idiegimas ? `<div class="idiegti"><span>${esc(t("Įsidiek Monge į telefoną – atsidarys kaip programėlė ir veiks be naršyklės juostos."))}</span><button type="button" class="mygt" data-veiksmas="idiegti">${esc(t("Įdiegti"))}</button></div>` : ""}
      <section class="grupe" aria-labelledby="g-ai"><h2 id="g-ai">${esc(t("AI"))}</h2>
        <div class="pasirinkimai" role="radiogroup" aria-labelledby="g-ai">${tiekejai}</div>
        ${T.be_rakto ? `<p>${esc(t("Raktas nereikalingas. Klausimai ir nuotraukos per Monge tarpininką siunčiami Groq, kuris jų nenaudoja modeliams mokyti."))}</p>`
        : `<p>${esc(r ? t("Raktas įvestas ({})", "…" + r.slice(-4)) : t("Rakto nėra"))}</p>
        <div class="eile"><button type="button" class="mygt ${r ? "" : "pagr"}" data-veiksmas="raktas">${esc(t(r ? "Pakeisti raktą" : "Įvesti raktą"))}</button>
          ${r ? `<button type="button" class="mygt" data-veiksmas="trinti-rakta">${esc(t("Ištrinti raktą"))}</button>` : ""}</div>`}</section>
      <section class="grupe" aria-labelledby="g-kalba"><h2 id="g-kalba">${esc(t("Kalba"))}</h2>
        <div class="pasirinkimai" role="radiogroup" aria-labelledby="g-kalba">
          <label><input type="radio" name="kalba" value="lt" ${M.nust.kalba === "lt" ? "checked" : ""}><span>Lietuvių</span></label>
          <label><input type="radio" name="kalba" value="en" ${M.nust.kalba === "en" ? "checked" : ""}><span>English</span></label></div></section>
      <section class="grupe" aria-labelledby="g-pok"><h2 id="g-pok">${esc(t("Pokalbis"))}</h2>
        <p>${esc(t("Pokalbis ir raktas saugomi tik šiame telefone."))}</p>
        <button type="button" class="mygt" data-veiksmas="isvalyti">${esc(t("Išvalyti pokalbį"))}</button></section>
      <section class="grupe" aria-labelledby="g-apie"><h2 id="g-apie">${esc(t("Apie"))}</h2>
        <p>${esc(t("Monge {} telefonui.", M.d.versija))} ${esc(t("Kompiuteryje Monge dar mato programos langą (Ctrl+Alt+K) ir pats perskaito brėžinį ar modelį."))}</p>
        <p>${esc(t("Nuotraukos siunčiamos tik tavo pasirinktam AI kartu su tuo klausimu ir niekur neišsaugomos."))}</p>
        <p class="smulkiai">${esc(t("Monge – nepriklausoma programa, nesusijusi su Autodesk, Inc. ar Dassault Systèmes. AutoCAD, Inventor, Revit ir Fusion yra Autodesk, Inc. prekės ženklai, SOLIDWORKS – Dassault Systèmes prekės ženklas."))}</p></section>`;
  }

  /* ---------- rakto vedlys ---------- */
  function rodytiRakta() {
    const s = $("#v-raktas"), T = tiek();
    const tiekejai = Object.entries(M.d.tiekejai).map(([id, x]) => `<label><input type="radio" name="r-tiekejas" value="${id}" ${id === M.nust.tiekejas ? "checked" : ""}><span>${esc(x.pavadinimas)}<small>${esc(t(x.be_rakto ? "nemokamai, be rakto" : id === "gemini" ? "nemokamai su savo raktu, skaito PDF" : x.nemokamas ? "nemokamai su savo raktu" : "mokamas"))}</small></span></label>`).join("");
    s.innerHTML = `<svg class="epiuras" width="120" height="120" aria-hidden="true"><use href="#zenklas"/></svg>
      <h1 id="raktas-ant">${esc(t("Prijunk nemokamą AI"))}</h1>
      <p>${esc(t("Šiam AI reikia tavo paties rakto. Arba pasirink Monge AI – jis veikia be rakto."))}</p>
      <div class="pasirinkimai" role="radiogroup" aria-label="AI">${tiekejai}</div>
      <ol class="zingsniai">
        <li><span class="nr" aria-hidden="true">1</span><span class="tekstas"><span>${esc(t("Atidaryk {} raktų puslapį", T.pavadinimas))}</span><a class="mygt" href="${esc(T.rakto_url)}" target="_blank" rel="noopener">${esc(t("Atidaryti"))}</a></span></li>
        <li><span class="nr" aria-hidden="true">2</span><span class="tekstas"><span>${esc(t("Sukurk raktą ir nukopijuok jį"))}</span></span></li>
        <li><span class="nr" aria-hidden="true">3</span><span class="tekstas"><label class="laukas"><span>${esc(t("Įklijuok raktą čia"))}</span>
          <input id="raktoLaukas" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" inputmode="text" value="${esc(M.nust.raktai[M.nust.tiekejas] || "")}" aria-label="${esc(t("Raktas"))}"></label>
          <button type="button" class="mygt pagr" id="raktoTikrinti">${esc(t("Patikrinti ir išsaugoti"))}</button></span></li>
      </ol>
      <p class="smulkiai">${esc(t("Raktas lieka tik šiame telefone ir siunčiamas tik {}, kai klausi.", T.pavadinimas))}</p>
      <button type="button" class="mygt tuscias" id="raktoPraleisti">${esc(M.nust.raktai[M.nust.tiekejas] ? t("Atsisakyti") : t("Kol kas tik apsižiūrėti"))}</button>`;
    s.hidden = false; $("#programa").hidden = true; window.scrollTo(0, 0);
  }
  function sleptiRakta() { $("#v-raktas").hidden = true; $("#programa").hidden = false; marsrutas(); }
  async function tikrintiRakta() {
    const laukas = $("#raktoLaukas"), b = $("#raktoTikrinti"), r = laukas.value.trim();
    if (!r) { pranesti(t("Įklijuok raktą.")); laukas.focus(); return; }
    b.disabled = true; b.textContent = t("Tikrinu…");
    try {
      await klaustiAI("Atsakyk vienu žodžiu.", [{ role: "user", tekstas: "Ar veiki? Atsakyk: taip." }], M.nust.tiekejas, r);
      M.nust.raktai[M.nust.tiekejas] = r; saugoti();
      pranesti(t("Prijungta. Klausk ko nori.")); sleptiRakta();
    } catch (e) {
      pranesti(e.message || String(e));
      b.disabled = false; b.textContent = t("Patikrinti ir išsaugoti");
    }
  }

  /* ---------- maršrutai ---------- */
  function marsrutas() {
    const h = (location.hash || "#pokalbis").slice(1), v = ["pokalbis", "atmintine", "nustatymai"].includes(h) ? h : "pokalbis";
    for (const x of ["pokalbis", "atmintine", "nustatymai"]) {
      $(`#v-${x}`).hidden = x !== v;
      const n = $(`#n-${x}`); if (x === v) n.setAttribute("aria-current", "page"); else n.removeAttribute("aria-current");
    }
    $("#ivestis").hidden = v !== "pokalbis";
    $("#programos").hidden = $("#rezimai").hidden = v !== "pokalbis";
    if (v !== "pokalbis") window.scrollTo(0, 0);
    if (v === "atmintine") piestiAtmintine();
    if (v === "nustatymai") piestiNustatymus();
    if (v === "pokalbis") { piestiZinutes(); }
  }
  function verstiStatika() {
    document.documentElement.lang = M.nust.kalba;
    for (const [sel, lt] of [["#n-pokalbis span", "Korepetitorius"], ["#n-atmintine span", "Atmintinė"], ["#n-nustatymai span", "Nustatymai"], ["#naujas", "Naujas pokalbis"]]) $(sel).textContent = t(lt);
    $("#kameraBtn").setAttribute("aria-label", t("Fotografuoti ekraną ar brėžinį"));
    $("#failasBtn").setAttribute("aria-label", t("Pridėti užduotį ar nuotrauką"));
    $("#siustiBtn").setAttribute("aria-label", t("Siųsti"));
    $("label[for=klausimas]").textContent = t("Klausimas");
    document.querySelector(".apacia").setAttribute("aria-label", t("Skiltys"));
  }

  /* ---------- įvykiai ---------- */
  function ivykiai() {
    document.addEventListener("click", e => {
      const b = e.target.closest("button,[data-veiksmas]"); if (!b) return;
      const d = b.dataset;
      if (d.prog) {
        if (d.prog === M.nust.programa) return;
        M.nust.programa = d.prog; M.nust.programaPasirinkta = true; saugoti(); piestiProgramas(); piestiZinutes(); pranesti(t("Mokomės: {}", prog().pavadinimas));
      } else if (d.rez) { M.nust.rezimas = d.rez; saugoti(); piestiProgramas(); piestiZinutes(); }
      else if (d.tema) {
        if (!turiRakta()) { pranesti(t("Pirma prijunk nemokamą AI.")); rodytiRakta(); return; }
        M.nust.rezimas = "mokytis"; saugoti(); piestiProgramas();
        const tm = prog().temos.find(x => x.id === d.tema);
        siusti(d.tema === "nulis" || !tm ? t("Noriu išmokti {} nuo nulio.", prog().pavadinimas) : t("Išmokyk mane: {}.", M.nust.kalba === "en" ? tm.en : tm.lt));
      }
      else if (d.nkl) siusti(t(NUOTR_KL[+d.nkl][1]));
      else if (d.poats) siusti(t(PO_ATS[+d.poats][1]));
      else if (d.kartoti) kartoti();
      else if (d.salinti) { M[d.salinti] = null; piestiPriedus(); }
      else if (d.veiksmas === "foto") $("#kameraIvestis").click();
      else if (d.veiksmas === "failas") $("#failoIvestis").click();
      else if (d.veiksmas === "patikrink") patikrink();
      else if (d.veiksmas === "raktas") rodytiRakta();
      else if (d.veiksmas === "trinti-rakta") { delete M.nust.raktai[M.nust.tiekejas]; saugoti(); piestiNustatymus(); }
      else if (d.veiksmas === "isvalyti") { M.zinutes = []; M.uzduotis = null; saugotiPokalbi(); pranesti(t("Pokalbis išvalytas.")); }
      else if (d.veiksmas === "idiegti" && M.idiegimas) { M.idiegimas.prompt(); M.idiegimas.userChoice.finally(() => { M.idiegimas = null; marsrutas(); }); }
    });
    $("#naujas").addEventListener("click", () => { M.zinutes = []; M.uzduotis = null; M.foto = null; M.failas = null; saugotiPokalbi(); piestiPriedus(); piestiZinutes(); });
    $("#kameraBtn").addEventListener("click", () => $("#kameraIvestis").click());
    $("#failasBtn").addEventListener("click", () => $("#failoIvestis").click());
    $("#kameraIvestis").addEventListener("change", e => { const f = e.target.files && e.target.files[0]; e.target.value = ""; priimtiFaila(f, true); });
    $("#kameraIvestis").addEventListener("cancel", () => { M.laukiaPatikrinimo = false; });
    $("#failoIvestis").addEventListener("change", e => { const f = e.target.files && e.target.files[0]; e.target.value = ""; priimtiFaila(f, false); });
    $("#siustiBtn").addEventListener("click", () => siusti());
    const iv = $("#klausimas");
    iv.addEventListener("input", () => aukstis(iv));
    iv.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && matchMedia("(pointer:fine)").matches) { e.preventDefault(); siusti(); } });
    document.addEventListener("change", e => {
      if (e.target.name === "tiekejas") { M.nust.tiekejas = e.target.value; saugoti(); piestiNustatymus(); }
      if (e.target.name === "r-tiekejas") { M.nust.tiekejas = e.target.value; saugoti(); if ((tiek() || {}).be_rakto) { pranesti(t("Prijungta. Klausk ko nori.")); sleptiRakta(); } else rodytiRakta(); }
      if (e.target.name === "kalba") { M.nust.kalba = e.target.value; saugoti(); verstiStatika(); piestiProgramas(); piestiPriedus(); marsrutas(); }
    });
    $("#v-raktas").addEventListener("click", e => {
      if (e.target.closest("#raktoTikrinti")) tikrintiRakta();
      if (e.target.closest("#raktoPraleisti")) { M.praleista = true; sleptiRakta(); }
    });
    window.addEventListener("hashchange", () => { if ($("#v-raktas").hidden) marsrutas(); });
    window.addEventListener("beforeinstallprompt", e => { e.preventDefault(); M.idiegimas = e; marsrutas(); });
  }

  /* ---------- paleidimas ---------- */
  async function paleisti() {
    try { M.d = await (await fetch("duomenys.json?v=" + encodeURIComponent(document.querySelector("link[rel=stylesheet]").href.split("v=")[1] || ""))).json(); }
    catch (e) { document.body.innerHTML = `<p class="be-js">Monge: nepavyko įkelti duomenų. Atidaryk dar kartą su internetu.</p>`; return; }
    M.nust = skaitytiNust();
    try { M.zinutes = JSON.parse(localStorage.getItem(LS_POK) || "[]") || []; } catch (e) { M.zinutes = []; }
    verstiStatika(); piestiProgramas(); piestiPriedus(); ivykiai(); marsrutas();
    MONGE.url = M.d.monge_ai || "";
    if (!turiRakta()) rodytiRakta();
    if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost") && !window.Capacitor) navigator.serviceWorker.register("sw.js").catch(() => {});
  }
  paleisti();
})();
