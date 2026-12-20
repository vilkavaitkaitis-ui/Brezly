# Brėžly privatumo politika

*Galioja nuo 2026-12-11.* English version below.

Brėžly – nemokama AutoCAD mokymosi programa. Ji sukurta taip, kad apie tave **nieko nesiųstų** – nebent pats įjungsi AI korepetitorių su savo raktu.

## Programa (Brezly_Setup.exe, Microsoft Store versija, AutoCAD priedas Brezly.lsp)

- **Ką saugo:** tavo progresą (pamokos, XP, nustatymai), praktikos brėžinius ir programos žurnalą
  (`brezly.log`). Viskas – tik tavo kompiuteryje, aplanke `Dokumentai\Brezly`. Nėra paskyrų, slaptažodžių,
  reklamos ir naudojimo statistikos rinkimo.
- **Ką skaito:** brėžinį, atidarytą tavo AutoCAD'e (tik tam, kad jį patikrintų), ir ar kompiuteryje įdiegtas
  AutoCAD. Šie duomenys niekur neišsiunčiami.
- **Internetas:** GitHub (diegimo programos) versija kartais patikrina, ar yra nauja versija – kreipiasi į
  GitHub (`github.com`) ir atsisiunčia atnaujinimą. Siunčiama tik įprasta interneto užklausa (GitHub mato
  IP adresą, kaip ir atidarius bet kurį puslapį). Microsoft Store versija pati internetu nesijungia –
  ją atnaujina Store. Šriftai ir paveikslėliai yra pačioje programoje, nieko nekraunama iš kitų svetainių.
- **„Pranešti apie klaidą“** sukuria ZIP failą tavo kompiuteryje (žurnalas, progresas, sistemos aprašas:
  Windows ir AutoCAD versijos, aplankų keliai). Jis niekur nesiunčiamas – jį persiųsti gali tik tu pats.
  Prieš siųsdamas gali jį atsidaryti ir peržiūrėti.
- **Progreso eksportas** sukuria failą `Dokumentai\Brezly\perkelimas` – tik tavo kompiuteryje.
- **AI korepetitorius** (nebūtinas, nuo 2.0): veikia tik kai pats įvedi savo AI tiekėjo raktą (Google Gemini,
  Groq arba Anthropic Claude). Raktas saugomas tik tavo kompiuteryje (`Dokumentai\Brezly\ai.json`). Kai klausi,
  pasirinktam tiekėjui siunčiama: tavo klausimas, atidaryto brėžinio santrauka (lapai, sluoksniai, objektų kiekiai,
  tekstai, matmenys, failo vardas – be failo kelio) ir tavo pridėtas užduoties failas. Tiekėjas duomenis tvarko pagal
  savo sąlygas: nemokamo Gemini lygio užklausas Google gali naudoti savo produktams tobulinti, jas gali skaityti žmonės.
  Todėl nesiųsk asmens duomenų. Brėžly šių duomenų niekur kitur nesiunčia ir nesaugo. Be rakto niekas nesiunčiama;
  „Dėstytojo akis“ (brėžinio patikra) veikia be interneto.
- **Monge AI** (nuo 2.2, numatytasis AI, nemokamas ir be rakto): klausimas, darbo santrauka ir lango nuotrauka
  (jei ją pridėjai) siunčiami Monge tarpininkui (Cloudflare Workers), o šis juos persiunčia Groq su Monge raktu.
  Tarpininkas nieko neįrašo ir nesaugo; IP adresas naudojamas tik užklausų ribai (kiek klausimų per minutę) ir
  laikomas tik atmintyje. Groq pagal savo sąlygas klausimų nenaudoja modeliams mokyti. Raktas programoje nesaugomas.
  Jei nenori naudoti tarpininko, Nustatymuose pasirink kitą tiekėją ir įvesk savo raktą.
- **„Mato ekraną“** (nuo 2.1): tik kai pats paspaudi „Ekranas“, „Patikrink pagal ekraną“, „Padariau – patikrink“ (ne AutoCAD)
  arba Ctrl+Alt+K, Monge nufotografuoja **vieną programos langą** (ne visą ekraną). Nuotrauka siunčiama tik tavo pasirinktam
  AI tiekėjui kartu su tuo klausimu. Išsiųsta nuotrauka lieka tavo išsaugotame pokalbyje (žr. žemiau); nufotografuota, bet
  neišsiųsta - tik programos atmintyje (paskutinės 6). Prieš spausdamas
  uždaryk langus su asmens duomenimis, jei jie dengia programą. SOLIDWORKS ir Inventor modelio santrauka (eskizų, elementų
  vardai, medžiaga, masė, lapai, failo vardas – be kelio) siunčiama taip pat, kaip AutoCAD brėžinio santrauka.
- **Pokalbiai ir mokymosi pažanga** (nuo 2.3): pokalbis su korepetitoriumi (klausimai, atsakymai, išsiųstos lango nuotraukos,
  paskutinė įkelta užduotis ir jos planas) ir išmoktų temų sąrašas saugomi **tik tavo kompiuteryje**:
  `Dokumentai\Monge\pokalbiai` ir `Dokumentai\Monge\pazanga.json`. Laikomos paskutinės 60 žinučių kiekvienai programai,
  senesnės (ir jų nuotraukos) ištrinamos. Niekur nesiunčiama; AI kitame klausime gauna tik ankstesnių žinučių tekstą,
  ne nuotraukas. Ištrinti: „Naujas pokalbis“ (vienos programos) arba Nustatymai → AI korepetitorius → „Ištrinti viską“.
- **Brėžly Pilotas AI režimas** (nebūtinas, tik kodo pakete): jei pats įrašai savo Anthropic API raktą, tavo
  įvestas aprašymas ar nuotrauka siunčiami Anthropic, kad būtų sukurtas brėžinys. Be rakto niekas nesiunčiama.

Ištrinti viską: pašalink programą ir ištrink aplanką `Dokumentai\Brezly`.

## Demo versijos registracija (svetainė)

- **Ką renkame:** el. pašto adresą (ir, jei pats įrašai, vardą, mokymo įstaigą ar pastabą).
- **Kam:** tik pranešti, kai bus galima išbandyti demo versiją. Nesiunčiame reklamos ir neperduodame
  duomenų kitiems.
- **Kur laikoma:** formų paslaugoje, per kurią veikia registracija (Netlify Forms arba Google Forms).
- **Kiek laiko:** kol demo versija pradės veikti, bet ne ilgiau nei 12 mėnesių; vėliau ištrinama.
- **Pagrindas:** tavo sutikimas (BDAR 6 str. 1 d. a p.). Sutikimą gali atšaukti bet kada.
- **Tavo teisės:** sužinoti, kokie tavo duomenys saugomi, juos pataisyti arba ištrinti. Skundą gali pateikti
  Valstybinei duomenų apsaugos inspekcijai (vdai.lrv.lt).

## Kontaktai

Klausimams ir duomenų ištrynimui – el. paštu, nurodytu Brėžly svetainėje, arba per
[GitHub](https://github.com/vilkavaitkaitis-ui/Brezly/issues) (ten neskelbk savo el. pašto ar kitų asmens duomenų).

Brėžly – nepriklausoma programa, nesusijusi su Autodesk, Inc. AutoCAD® yra Autodesk, Inc. prekės ženklas.

---

# Brėžly privacy policy (English)

*Effective 2026-12-11.*

Brėžly is a free AutoCAD learning app built to **send nothing about you** – unless you turn on the AI tutor with your own key.

**The app** (Brezly_Setup.exe, the Microsoft Store version and the Brezly.lsp AutoCAD add-on) stores your progress,
practice drawings and a log only on your computer, in `Documents\Brezly`. There are no accounts, ads or usage
analytics. It reads the drawing open in your AutoCAD only to check it; nothing is sent anywhere. The GitHub
(installer) version checks GitHub for updates; the Microsoft Store version does not go online – the Store updates it.
Fonts and images ship inside the app;
nothing is loaded from other websites. „Report a problem“ (log, progress, Windows/AutoCAD versions and folder paths) and
progress export create files on your computer only – you decide whether to send them. The optional AI tutor (2.0) works only if you enter your own
AI provider key (Google Gemini, Groq or Anthropic Claude), kept on your computer only (`Documents\Brezly\ai.json`). When you ask,
it sends the chosen provider your question, a summary of the open drawing (sheets, layers, object counts, texts, dimensions,
file name without its path) and the task file you attach. The provider handles them under its own terms – Google may use
free-tier Gemini requests to improve its products and people may read them, so don't send personal data. „Tutor's eye“
(the drawing check) works offline. Monge AI (2.2, the default, free and keyless): your question, the work summary and the window
screenshot (if attached) go to the Monge relay (Cloudflare Workers), which forwards them to Groq with Monge's key. The relay stores
nothing; your IP address is used only for the request limit and kept in memory only. Under its terms Groq doesn't use the requests
to train models. No key is stored in the app; to avoid the relay, choose another provider in Settings and enter your own key.
„Sees your screen“ (2.1): only when you press „Screen“, „Check from the screen“,
„I did it – check it“ (not AutoCAD) or Ctrl+Alt+K, Monge captures **one program window** (not the whole screen); it is sent only to
your chosen AI provider with that question, kept in memory only (last 6) and never written to disk. SOLIDWORKS and Inventor model
summaries (sketch and feature names, material, mass, sheets, file name without its path) are sent like the AutoCAD drawing summary.
The optional Brėžly Pilot AI mode sends
your text or photo to Anthropic only if you enter your own API key.

**Demo sign-up** (website) collects your e-mail address (and anything else you choose to enter) only to tell you when
the demo is available. It is kept in the form service (Netlify Forms or Google Forms) until the demo launches, at most
12 months, and is never shared or used for marketing. Legal basis: your consent (GDPR Art. 6(1)(a)), which you can
withdraw at any time. You may ask to see, correct or delete your data, and complain to the Lithuanian State Data
Protection Inspectorate (vdai.lrv.lt).

**Contact:** the e-mail address on the Brėžly website, or [GitHub](https://github.com/vilkavaitkaitis-ui/Brezly/issues)
(don't post personal data there).

Brėžly is independent and not affiliated with Autodesk, Inc. AutoCAD® is a registered trademark of Autodesk, Inc.
