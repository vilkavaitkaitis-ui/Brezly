# Monge AI tarpininkas

Nemokamas AI Monge programoms be rakto: programa siunčia klausimą čia, o tarpininkas atsako per nemokamus šaltinius.
Kai vienas išnaudoja dienos ribą, tarpininkas pats pereina prie kito, todėl AI veikia visada.

| Eilė | Šaltinis | Nemokama riba | Reikia |
|---|---|---|---|
| 1 | Groq `qwen/qwen3.8-27b` (mato nuotraukas) | ~100 klausimų per dieną | slapto rakto **GROQ_KEY** |
| 2 | Groq `openai/gpt-oss-120b` | ~100 per dieną | to paties rakto |
| 3 | Groq `openai/gpt-oss-20b` | ~100 per dieną | to paties rakto |
| 4 | Cloudflare Workers AI `@cf/google/gemma-4-26b-a4b-it` (mato nuotraukas) | 10 000 „neuronų“ per dieną (~200 klausimų) | prijungimo **AI** (rakto nereikia) |
| 5 | Cloudflare Workers AI `@cf/meta/llama-4-scout-17b-16e-instruct` | ta pati dienos dalis | to paties prijungimo |

Groq ribos skaičiuojamos visai Groq paskyrai ir kiekvienam modeliui atskirai. Modelis, pasiekęs ribą, kurį laiką nebebandomas.
Workers AI dienos dalis atsinaujina 00:00 UTC (02:00 Lietuvoje).

- Adresas: https://monge-ai.vilkavaitkaitis.workers.dev (`GET /v1/busena` – ar paruoštas ir kurie šaltiniai prijungti, `POST /v1/chat` – klausimas, Groq/OpenAI formatas).
- **Workers AI prijungimas** (vieną kartą): Cloudflare → Workers & Pages → monge-ai → Settings → Bindings → Add → **Workers AI** → Variable name `AI` → Save.
- **Groq raktas**: console.groq.com/keys → Create API Key; Cloudflare → monge-ai → Settings → Variables and Secrets → Add → tipas **Secret**, vardas **GROQ_KEY**. Į kodą ar repozitoriją nerašyti.
- Kodo atnaujinimas: monge-ai → Edit code → įklijuoti `worker.js` → Deploy.
- Ribos vienam IP: 8 klausimai per minutę ir ~200 per parą; žurnalai išjungti.
- Kodėl ne Gemini: Gemini API sąlygos ES naudotojams viešose programose leidžia tik mokamas paslaugas. Groq ir Cloudflare leidžia viešą programą ir nemoko modelių iš užklausų.
- Testai: `node --test testai/monge_ai.test.js`.
