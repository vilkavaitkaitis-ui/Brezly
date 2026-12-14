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
