// Monge AI tarpininkas (debesis/monge-ai/worker.js): node --test testai/monge_ai.test.js
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const KELIAS = pathToFileURL(path.join(__dirname, "..", "debesis", "monge-ai", "worker.js")).href;
const ENV = { GROQ_KEY: "gsk_testinis" };
const MODELIS = "qwen/qwen3.8-27b";

function uzk(kunas, ant = {}, metodas = "POST", kelias = "/v1/chat", ip = "1.2.3.4") {
  const t = typeof kunas === "string" ? kunas : JSON.stringify(kunas);
  return new Request("https://monge-ai.pvz.workers.dev" + kelias, {
    method: metodas, body: metodas === "POST" ? t : undefined,
    headers: { "Content-Type": "application/json", "X-Monge-Klientas": "testas", "CF-Connecting-IP": ip, ...ant } });
}
const GERAS = { model: MODELIS, messages: [{ role: "system", content: "Tu - Monge." }, { role: "user", content: [
  { type: "text", text: "Kas čia?" }, { type: "image_url", image_url: { url: "data:image/jpeg;base64,AAAA" } }] }], max_tokens: 99999 };

let siusta = [];
globalThis.fetch = async (url, o) => {
  siusta.push({ url, o });
  return new Response(JSON.stringify({ choices: [{ message: { content: "Labas" } }] }), { status: 200 });
};

test("persiunčia į Groq su slaptu raktu ir apriboja max_tokens", async () => {
  const W = (await import(KELIAS)).default;
  siusta = [];
  const r = await W.fetch(uzk(GERAS, {}, "POST", "/v1/chat", "10.0.0.1"), ENV);
  assert.equal(r.status, 200);
  assert.equal((await r.json()).choices[0].message.content, "Labas");
  assert.equal(siusta.length, 1);
  assert.equal(siusta[0].url, "https://api.groq.com/openai/v1/chat/completions");
  assert.equal(siusta[0].o.headers.Authorization, "Bearer gsk_testinis");
  const k = JSON.parse(siusta[0].o.body);
  assert.equal(k.max_tokens, 2048);
  assert.equal(k.stream, false);
});

test("be rakto, be kliento antraštės, svetima svetainė ir blogas modelis - atmetama", async () => {
  const W = (await import(KELIAS)).default;
  assert.equal((await W.fetch(uzk(GERAS, {}, "POST", "/v1/chat", "10.0.0.2"), {})).status, 503);
  const be = new Request("https://x.workers.dev/v1/chat", { method: "POST", body: JSON.stringify(GERAS), headers: { "Content-Type": "application/json" } });
  assert.equal((await W.fetch(be, ENV)).status, 403);
  assert.equal((await W.fetch(uzk(GERAS, { Origin: "https://piktas.example" }, "POST", "/v1/chat", "10.0.0.3"), ENV)).status, 403);
  assert.equal((await W.fetch(uzk({ ...GERAS, model: "llama-brangus" }, {}, "POST", "/v1/chat", "10.0.0.4"), ENV)).status, 400);
  const pdf = { model: MODELIS, messages: [{ role: "user", content: [{ type: "image_url", image_url: { url: "data:application/pdf;base64,AA" } }] }] };
  assert.equal((await W.fetch(uzk(pdf, {}, "POST", "/v1/chat", "10.0.0.5"), ENV)).status, 400);
  assert.equal((await W.fetch(uzk("{blogas", {}, "POST", "/v1/chat", "10.0.0.6"), ENV)).status, 400);
});

test("telefono programėlės kilmė gauna CORS, būsena rodo paruoštumą", async () => {
  const W = (await import(KELIAS)).default;
  const o = new Request("https://x.workers.dev/v1/chat", { method: "OPTIONS", headers: { Origin: "https://vilkavaitkaitis-ui.github.io" } });
  const r = await W.fetch(o, ENV);
  assert.equal(r.status, 204);
  assert.equal(r.headers.get("Access-Control-Allow-Origin"), "https://vilkavaitkaitis-ui.github.io");
  assert.match(r.headers.get("Access-Control-Allow-Headers"), /X-Monge-Klientas/);
  const b = await W.fetch(new Request("https://x.workers.dev/v1/busena"), ENV);
  const d = await b.json();
  assert.equal(d.paruostas, true);
  assert.ok(!JSON.stringify(d).includes("gsk_"));
});

test("riba: 9-as klausimas per minutę iš to paties IP - 429", async () => {
  const W = (await import(KELIAS)).default;
  const kodai = [];
  for (let i = 0; i < 9; i++) kodai.push((await W.fetch(uzk(GERAS, {}, "POST", "/v1/chat", "10.9.9.9"), ENV)).status);
  assert.deepEqual(kodai.slice(0, 8), Array(8).fill(200));
  assert.equal(kodai[8], 429);
});

test("Groq klaidos tekstas nepersiunčiamas (gali būti apie raktą)", async () => {
  const W = (await import(KELIAS)).default;
  const senas = globalThis.fetch;
  globalThis.fetch = async () => new Response('{"error":{"message":"Invalid API Key gsk_testinis"}}', { status: 401 });
  const r = await W.fetch(uzk(GERAS, {}, "POST", "/v1/chat", "10.0.0.7"), ENV);
  globalThis.fetch = senas;
  assert.equal(r.status, 502);
  assert.ok(!(await r.text()).includes("gsk_"));
});

// ---------------------------------------------------------------- 2.4: AI visada (Groq modelių grandinė + Cloudflare Workers AI)
function groqAts(kodai) {          // modelis -> HTTP kodas; kiti - 200
  return async (url, o) => {
    const k = JSON.parse(o.body);
    siusta.push({ url, o, modelis: k.model, kunas: k });
    const kodas = kodai[k.model] || 200;
    if (kodas !== 200) return new Response('{"error":{"message":"Rate limit reached gsk_testinis"}}', { status: kodas, headers: { "retry-after": "120" } });
    return new Response(JSON.stringify({ model: k.model, choices: [{ message: { content: "Atsakė " + k.model } }] }), { status: 200 });
  };
}
function cfAI(atsakas) {
  const kvietimai = [];
  return { kvietimai, run: async (modelis, kunas) => { kvietimai.push({ modelis, kunas }); return typeof atsakas === "function" ? atsakas(modelis, kunas) : atsakas; } };
}
const TEKSTAS = { model: MODELIS, messages: [{ role: "user", content: "Kaip nubrėžti liniją?" }] };
let ipNr = 0;
const naujasIp = () => "172.16.0." + (++ipNr);

test("Groq modelis pasiekė ribą - atsako kitas Groq modelis, o pailsintas nebebandomas", async () => {
  const M = await import(KELIAS); const W = M.default; M._isvalyti();
  const senas = globalThis.fetch; siusta = [];
  globalThis.fetch = groqAts({ "qwen/qwen3.8-27b": 429 });
  let r = await W.fetch(uzk(TEKSTAS, {}, "POST", "/v1/chat", naujasIp()), ENV);
  assert.equal(r.status, 200);
  assert.equal((await r.json()).choices[0].message.content, "Atsakė openai/gpt-oss-120b");
  assert.deepEqual(siusta.map(s => s.modelis), ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"]);
  siusta = [];
  r = await W.fetch(uzk(TEKSTAS, {}, "POST", "/v1/chat", naujasIp()), ENV);
  assert.equal(r.status, 200);
  assert.deepEqual(siusta.map(s => s.modelis), ["openai/gpt-oss-120b"]);
  globalThis.fetch = senas;
});

test("visi Groq modeliai išnaudoti - atsako Cloudflare Workers AI", async () => {
  const M = await import(KELIAS); const W = M.default; M._isvalyti();
  const senas = globalThis.fetch; siusta = [];
  globalThis.fetch = groqAts({ "qwen/qwen3.8-27b": 429, "openai/gpt-oss-120b": 429, "openai/gpt-oss-20b": 429 });
  const AI = cfAI({ choices: [{ message: { role: "assistant", content: "Labas iš Cloudflare" } }] });
  const r = await W.fetch(uzk(TEKSTAS, {}, "POST", "/v1/chat", naujasIp()), { ...ENV, AI });
  globalThis.fetch = senas;
  assert.equal(r.status, 200);
  assert.equal((await r.json()).choices[0].message.content, "Labas iš Cloudflare");
  assert.equal(siusta.length, 3);
  assert.equal(AI.kvietimai[0].modelis, "@cf/google/gemma-4-26b-a4b-it");
  assert.equal(AI.kvietimai[0].kunas.max_tokens, 2048);
});

test("be Groq rakto, bet su Workers AI - Monge AI vis tiek veikia (ir {response} formatas tampa OpenAI)", async () => {
  const M = await import(KELIAS); const W = M.default; M._isvalyti();
  const senas = globalThis.fetch; siusta = [];
  globalThis.fetch = groqAts({});
  const AI = cfAI({ response: "Sveikas" });
  const b = await (await W.fetch(new Request("https://x.workers.dev/v1/busena"), { AI })).json();
  assert.equal(b.paruostas, true);
  assert.deepEqual(b.saltiniai, { groq: false, cloudflare: true });
  const r = await W.fetch(uzk(TEKSTAS, {}, "POST", "/v1/chat", naujasIp()), { AI });
  globalThis.fetch = senas;
  assert.equal(r.status, 200);
  assert.equal((await r.json()).choices[0].message.content, "Sveikas");
  assert.equal(siusta.length, 0);                       // į Groq nesikreipta
});

test("su nuotrauka: pirma mato nuotraukas; tekstiniam modeliui - tik tekstas su pastaba", async () => {
  const M = await import(KELIAS); const W = M.default; M._isvalyti();
  const senas = globalThis.fetch; siusta = [];
  globalThis.fetch = groqAts({ "qwen/qwen3.8-27b": 429 });
  const r = await W.fetch(uzk({ ...GERAS, model: "openai/gpt-oss-120b" }, {}, "POST", "/v1/chat", naujasIp()), ENV);
  globalThis.fetch = senas;
  assert.equal(r.status, 200);
  assert.deepEqual(siusta.map(s => s.modelis), ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"]);
  const z = siusta[1].kunas.messages[1];
  assert.equal(typeof z.content, "string");
  assert.match(z.content, /Kas čia\?/);
  assert.match(z.content, /nuotrauk/);
  assert.ok(!JSON.stringify(siusta[1].kunas).includes("base64"));
});

test("Workers AI neima nuotraukos - bando be jos; išnaudota dienos dalis - aiški 429 klaida be vidinių detalių", async () => {
  const M = await import(KELIAS); const W = M.default; M._isvalyti();
  const AI = cfAI((m, k) => {
    if (typeof k.messages[1].content !== "string") throw new Error("AiError: 5006: image input not supported");
    return { response: "Matau tik tekstą" };
  });
  let r = await W.fetch(uzk(GERAS, {}, "POST", "/v1/chat", naujasIp()), { AI });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).choices[0].message.content, "Matau tik tekstą");
  M._isvalyti();
  const AI2 = cfAI(() => { throw new Error("AiError: 4006: you have used up your daily free allocation of 10,000 neurons"); });
  r = await W.fetch(uzk(TEKSTAS, {}, "POST", "/v1/chat", naujasIp()), { AI: AI2 });
  assert.equal(r.status, 429);
  const t = await r.text();
  assert.match(t, /šiandien išnaudotas/);
  assert.ok(!t.includes("4006"));
  assert.equal(AI2.kvietimai.length, 1);                // kiti Cloudflare modeliai tos pačios dienos dalies nebando
});

test("blogas Groq raktas - kiti Groq modeliai nebandomi, atsako Workers AI", async () => {
  const M = await import(KELIAS); const W = M.default; M._isvalyti();
  const senas = globalThis.fetch; siusta = [];
  globalThis.fetch = groqAts({ "qwen/qwen3.8-27b": 401, "openai/gpt-oss-120b": 401, "openai/gpt-oss-20b": 401 });
  const AI = cfAI({ response: "Veikiu" });
  const r = await W.fetch(uzk(TEKSTAS, {}, "POST", "/v1/chat", naujasIp()), { ...ENV, AI });
  globalThis.fetch = senas;
  assert.equal(r.status, 200);
  assert.equal(siusta.length, 1);
});
