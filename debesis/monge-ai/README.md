# Monge AI tarpininkas

Nemokamas AI Monge programoms be rakto: programa siunčia klausimą čia, tarpininkas prideda slaptą Groq raktą.

- Adresas: https://monge-ai.vilkavaitkaitis.workers.dev (`GET /v1/busena` – ar paruoštas, `POST /v1/chat` – klausimas, Groq/OpenAI formatas).
- Raktas: Cloudflare → Workers & Pages → monge-ai → Settings → Variables and Secrets → **GROQ_KEY** (tipas Secret). Į kodą ar repozitoriją nerašyti.
- Kodo atnaujinimas: monge-ai → Edit code → įklijuoti `worker.js` → Deploy.
- Ribos: 8 klausimai per minutę ir ~200 per parą vienam IP; žurnalai išjungti.
- Kodėl Groq, o ne Gemini: Gemini API sąlygos ES naudotojams viešose programose leidžia tik mokamas paslaugas; Groq sąlygos leidžia viešą programą ir nemoko modelių iš užklausų.
- Testai: `node --test testai/monge_ai.test.js`.
