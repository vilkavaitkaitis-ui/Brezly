// Monge telefonui: app.js grynos funkcijos. Žymių skaitymas turi sutapti su programos.istraukti_zymes (Python).
const test = require("node:test");
const assert = require("node:assert");
const { execFileSync } = require("node:child_process");
const path = require("node:path");
const A = require("../telefonas/app.js");

const ATVEJAI = [
  "Pažymėk [[rodyk y=371 x=52 | Sketch1]]\nTada [[RODYK x=30, y=95|„Extruded Boss/Base“]].",
  "[[rodyk y=5000 x=3]] [[rodyk be koordinačių]] [[rodyk y=1 x=1]] [[rodyk y=2 x=2]] [[rodyk y=3 x=3]]",
  "Naudok Smart Dimension.",
  "1. Spausk [[rodyk y=12.6 x=999.4 | Line]]\n\n\n\n2. Toliau",
];

test("žymės kaip Python", () => {
  const py = JSON.parse(execFileSync("python3", ["-c",
    "import json,sys;sys.path.insert(0,sys.argv[1]);import programos as P;print(json.dumps([P.istraukti_zymes(t) for t in json.loads(sys.argv[2])],ensure_ascii=False))",
    path.join(__dirname, ".."), JSON.stringify(ATVEJAI)], { encoding: "utf8", env: { ...process.env, PYTHONUTF8: "1" } }));
  ATVEJAI.forEach((t, i) => {
    const js = A.istrauktiZymes(t);
    assert.strictEqual(js.tekstas, py[i][0], t);
    assert.deepStrictEqual(js.zymes, py[i][1], t);
  });
});

test("markdown saugus", () => {
  assert.strictEqual(A.md("**A** <img src=x onerror=1>"), "<p><b>A</b> &lt;img src=x onerror=1&gt;</p>");
  assert.strictEqual(A.md("1. `LINE`\n2. du"), "<ol><li><code>LINE</code></li><li>du</li></ol>");
});

test("užklausos kaip ai_tiekejai.py", () => {
  const z = [{ role: "user", tekstas: "Kas čia?", priedai: [{ tipas: "image/jpeg", duomenys: "QUJD" }] }];
  const g = A.uzklausa("gemini", "k", "gemini-x", "S", z, 100);
  assert.ok(g.url.endsWith("/models/gemini-x:generateContent"));
  assert.strictEqual(g.antrastes["x-goog-api-key"], "k");
  assert.deepStrictEqual(g.kunas.contents[0].parts, [{ inlineData: { mimeType: "image/jpeg", data: "QUJD" } }, { text: "Kas čia?" }]);
  const q = A.uzklausa("groq", "k", "m", "S", z, 100);
  assert.strictEqual(q.kunas.messages[1].content[1].image_url.url, "data:image/jpeg;base64,QUJD");
  const c = A.uzklausa("claude", "k", "m", "S", z, 100);
  assert.strictEqual(c.antrastes["anthropic-dangerous-direct-browser-access"], "true");
  assert.strictEqual(c.kunas.messages[0].content[0].type, "image");
  assert.strictEqual(A.atsakymoTekstas("groq", { choices: [{ message: { content: "<think>x</think> Labas" } }] }), "Labas");
  assert.strictEqual(A.atsakymoTekstas("gemini", { candidates: [{ content: { parts: [{ text: "a", thought: true }, { text: "b" }] } }] }), "b");
});

test("klaidų kodai", () => {
  const t = (s, ...a) => a.reduce((r, x) => r.replace("{}", x), s);
  assert.strictEqual(A.klaidaIs("Gemini", 400, "API key not valid", t).kodas, "raktas");
  assert.strictEqual(A.klaidaIs("Gemini", 429, "", t).kodas, "limitas");
  assert.strictEqual(A.klaidaIs("Gemini", 404, "", t).kodas, "modelis");
  assert.strictEqual(A.klaidaIs("Gemini", 503, "", t).kodas, "tiekejas");
});

test("Monge AI (be rakto): užklausa tarpininkui be Authorization, atsakymas kaip Groq", () => {
  const A = require("../telefonas/app.js");
  A.MONGE.url = "https://monge-ai.pvz.workers.dev/";
  const u = A.uzklausa("monge", "", "qwen/qwen3.8-27b", "Sistema", [{ role: "user", tekstas: "Kas čia?", priedai: [{ tipas: "image/jpeg", duomenys: "QUJD" }] }], 2048);
  assert.equal(u.url, "https://monge-ai.pvz.workers.dev/v1/chat");
  assert.deepEqual(u.antrastes, { "X-Monge-Klientas": "telefonas" });
  assert.equal(u.kunas.messages[1].content[1].image_url.url, "data:image/jpeg;base64,QUJD");
  assert.equal(A.atsakymoTekstas("monge", { choices: [{ message: { content: "<think>x</think>Labas" } }] }), "Labas");
});
