# Brėžly – planas: visa programa JavaScript (Node.js)

> Būsena: **patvirtinta 2026-11-28.** Milestones žymimi ☐ / ☑.

## Tikslas
Visa Brėžly Windows programa parašyta JavaScript. Ekranai (`brezly.js`, `brezly.html`, `brezly.css`) jau yra JS.
Į JS perkeliama Python dalis, kuri įeina į diegimo failą (~6 500 eil.): serveris, ryšys su AutoCAD,
pamokų, praktikos ir iššūkių tikrinimas, kalba, progresas, atnaujinimai.
Studentas pokyčio nepastebi: tos pačios funkcijos, tas pats langas, progresas išlieka.

## Kada „baigta“ (MVP)
- `Brezly_Setup.exe` įdiegia JS versiją. Veikia visos 15 pamokų, praktika, kartojimas, testas, iššūkiai (beta), spinta, profilis, LT/EN, atnaujinimai.
- Ryšys su AutoCAD: prisijungimas, būsena, automatinis tikrinimas, „Parodyk“ (braižymas AutoCAD'e), komandų įrašymas iššūkiams.
- Progresas iš 1.x versijos perimamas savaime: tas pats aplankas, tas pats JSON.
- Saugumas kaip 1.5.1: sesijos raktas, Host/Origin patikra, saugumo antraštės, užklausos dydžio riba.
- Visi 137 dabartiniai testai perrašyti į JS ir praeina. Vilius pereina bent vieną pamoką su tikru AutoCAD.
- Išleidžiama versija **2.0**.

## Technologijos (siūlomos; po patvirtinimo – keisti negalima)
- **Node.js LTS.** Diegimo faile – oficialus `node.exe` kartu su programa. Electron nenaudojamas, nes padidintų diegimo failą iki ~100 MB.
- **Langas** – kaip dabar: Edge arba Chrome programos režimu.
- **Ryšys su AutoCAD** – `winax` (COM iš JavaScript), surenkamas GitHub Actions'e.
  Atsarginis variantas, jei `winax` neveiks su AutoCAD įvykiais: tarpininkas per Windows integruotą PowerShell (be papildomų priedų).
- **Testai** – įmontuotas `node:test`, be papildomų bibliotekų. Ekranų palyginimas – `irankiai/ekranai.py`.
- **Surinkimas** – Inno Setup, MSIX (Microsoft Store), GitHub Actions. Viskas nemokama.

## Kas NEĮEINA
- **Brėžly Pilotas** (`langas.py`, `meniu.py`, `programa.py`, `zenklas.py`, `ui.html`, AI braižymas) – atskira programa, į diegimo failą neįeina.
- **Kūrėjo įrankiai** `irankiai/*.py` (svetainės generatorius, ikonos, iššūkių generatorius, MSIX) – studentams nediegiami, lieka Python.
- Nauji ekranai, funkcijos ar pamokos.
- Dizaino sistemos 3–6 etapai (`PLAN.md`) – tęsiami po perkėlimo. 2 etapas jau padarytas ir lieka galioti, nes jis liečia tik ekranus.
- Svetainė ir programėlė (`app/`) – jau JS.

## Ką reikia žinoti
- **Atsisiuntimo perspėjimų perkėlimas nepanaikina.** Juos panaikina Microsoft Store arba pasirašymas (atskiras darbas).
- **Diegimo failas padidės** iš 13 MB iki ~21 MB su Node 24 arba ~24 MB su Node 26 (išmatuota 1 etape, LZMA2 suspaudimas kaip Inno Setup).
- **AutoCAD čia neturiu.** Kiekvieną etapą su ryšiu Vilius išbando savo kompiuteryje (gauna ZIP į Atsisiuntimus).
- Kol vyksta perkėlimas, Python 1.x lieka išleidžiama versija – joje taisomos tik klaidos.

## Failai
- `js/serveris.js` – HTTP serveris, saugumas, `/api` maršrutai, lango atidarymas (vietoj `serveris.py`).
- `js/brezly.js` (serverio pusė) – progresas, nustatymai, info, atnaujinimai (vietoj `brezly.py`). Ekranų `brezly.js` nesikeičia.
- `js/autocad.js` – ryšys su AutoCAD per COM, braižymas, įvykiai (vietoj reikiamų `branduolys.py` dalių).
- `js/pamokos.js`, `js/praktika.js`, `js/issukiai.js`, `js/kalba.js` – tikrinimas (vietoj atitinkamų `.py`).
- `testai/*.test.js` – perrašyti testai; `testai/palyginimas.test.js` – Python ir JS tikrinimas gauna tą patį brėžinį ir turi atsakyti vienodai (kol Python dar yra).

## Milestones
Kiekvienas – atskira šaka ir commit, patikrinamas atskirai.

0. ☑ **Planas** – šis failas. *Patikra:* Vilius patvirtina.
1. ☐ **Ryšio su AutoCAD prototipas** – mažas Node + `winax` scenarijus: prisijungti prie AutoCAD, perskaityti brėžinio objektus, nubrėžti liniją, pagauti komandos pradžią ir pabaigą. Surenkamas GitHub Actions'e, ZIP – į Atsisiuntimus.
   *Patikra:* Viliaus kompiuteryje pavyksta visi 4 veiksmai; išmatuotas diegimo failo dydis. Jei įvykiai neveikia – bandomas atsarginis variantas.
   *Eiga:* `winax` 3.6.10 susirenka su Node 24 ir 26, imitacija Windows'e praeina, dydis išmatuotas; laukiama Viliaus bandymo su AutoCAD (`Brezly_JS_bandymas.zip`).
2. ☐ **Serveris JS** – HTTP, saugumas, maršrutai, progresas, nustatymai, kalba, naujienos, atnaujinimai; AutoCAD – imitacija.
   *Patikra:* perrašyti saugumo ir serverio testai; 112 ekrano nuotraukų (LT/EN × šviesi/tamsi × 1280/480) sutampa su Python versija.
3. ☐ **Pamokos ir tikrinimas** – 15 pamokų, žingsniai, patikros pastabos, praktika, kartojimas, testas.
   *Patikra:* palyginimo testas – Python ir JS atsako vienodai visiems pamokų ir praktikos pavyzdžiams; perrašyti pamokų testai.
4. ☐ **Iššūkiai ir komandų įrašymas** – `issukiai.py` → JS, AutoCAD įvykiai.
   *Patikra:* perrašyti iššūkių testai; Vilius įveikia vieną iššūkį su AutoCAD.
5. ☐ **Surinkimas ir perėjimas iš 1.x** – Inno Setup su `node.exe`, MSIX, atnaujinimas iš 1.5.x į 2.0 perima progresą, GitHub Actions.
   *Patikra:* Vilius įdiegia 2.0 ant 1.5.3, progresas lieka, praeina vieną pamoką su AutoCAD.
6. ☐ **Išleidimas 2.0** – naujienos, `PATIKRA.md` skyrius, Python programos failai pašalinami (lieka istorijoje).
   *Patikra:* surinkimas sėkmingas, automatinis atnaujinimas iš 1.5.3 veikia.
