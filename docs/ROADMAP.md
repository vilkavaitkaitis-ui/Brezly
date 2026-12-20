# Brėžly 2.0 – planas

Kiekvienas žingsnis su patikros kriterijumi. Nuorodos – į `docs/PRD.md` skyrius.

## Fazė 0 – pamatai
- [x] Vizija, techninis aprašas, planas (`docs/`)
- [x] Šaka `versija-2.0` nuo `versija-1.6` (1.6 išleidžiama atskirai, kai Vilius pasakys „gerai“)

## Fazė 1 – AI korepetitorius (MVP)
- [x] `ai_tiekejai.py`: Gemini, Groq, Claude per `urllib` (PRD „Tiekėjai“) – testai su netikru tinklu praeina
- [x] `brezinio_santrauka.py` (PRD „Moduliai“) – testas su netikru brėžiniu
- [x] `destytojo_akis.py` – taisyklės: rėmelis, kampinis įrašas (ir kairė jo linija A3), šriftas, sluoksniai, Defpoints, matmenys, 3D Model'e ir vaizdai lape – testai
- [x] `korepetitorius.py`: 3 režimai, instrukcija, kontekstas, priedai – testai
- [x] API `/api/kor_*`, `/api/akis` (PRD „API“) – saugumo testai praeina, AI užklausa ne AutoCAD gijoje
- [x] Rodinys „Korepetitorius“ + rakto vedlys + Nustatymai → AI – ekrano nuotraukos 1280 ir 480 (390 pločio visa programa jau anksčiau netilpo – atskiras darbas), jokių JS klaidų
- [x] Privatumo politika ir „Kas naujo“ 2.0
- [ ] Išbandyti su tikru Gemini raktu Viliaus kompiuteryje (aplinkoje, kur kuriama, tinklas į AI tiekėjus uždarytas)

## Fazė 1b – tik AI, be pamokų (Viliaus sprendimas 2026-12-11)
- [x] Meniu – tik Korepetitorius ir Nustatymai; pamokos, praktika, spinta, lygiai, profilis, kartojimas, žinynas, XP ir gidas nerodomi (`KURSAS=false`)
- [x] Naujam naudotojui – iškart AI rakto vedlys (be pamokų vedlio)
- [x] Temų kelias (10 temų) pokalbio pradžioje ir AI instrukcijoje
- [x] Mokymosi ciklas: AI užduotis → „Nubraižiau – patikrink“ / Ctrl+Alt+T AutoCAD'e / mini kortelė → AI patikra
- [x] Brėžinio santraukoje – objektų geometrija (LINE, CIRCLE, ARC, POLYLINE, 3DSOLID...), kad AI galėtų patikrinti užduotį – testas
- [x] Nustatymai be kurso punktų; „Kas naujo“ 2.0; vertimai EN
- [ ] Kai 2.0 pasiteisins – ištrinti nenaudojamą kurso kodą iš programos (svetainė ir AutoCAD priedas naudoja `pamokos.json` ir `praktika/` – juos palikti arba perkelti)

## Fazė 2 – mokymosi kelias (Monge 2.3, Viliaus sprendimai 2026-12-20)
Tik kompiuterio Monge (telefonas – vėliau). Duomenys – tik šiame kompiuteryje, `Dokumentai\Monge\`:
`pazanga.json` (temos) ir `pokalbiai\<programa>.json` + `pokalbiai\nuotraukos\`, `pokalbiai\uzduotys\` (Vilius pasirinko saugoti ir lango nuotraukas bei įkeltą užduotį).
AI atsakyme – naujos žymės (kaip `[[rodyk …]]`), Monge jas išima iš teksto:
`[[tema ID]]` – dabar mokoma tema; `[[ismokta ID]]` – tema išmokta (po teisingai atliktų užduočių);
`[[planas | pavadinimas]]` + numeruoti žingsniai – užduoties planas; `[[atlikta N]]` – plano žingsnis patikrintas.
- [x] Pažanga: AI pažymi išmoktas temas, studentas gali varnelę uždėti ar nuimti pats; „Tęsti: <tema>“ pokalbio pradžioje ir šone; AI instrukcijoje – kas jau išmokta.
  *Patikra:* Python testai (žymės, rankinis keitimas, nežinomos temos ignoruojamos); Playwright – varnelės ir „Tęsti“.
- [x] Pokalbis išsaugomas tarp paleidimų – atskirai kiekvienai programai, su lango nuotraukomis ir žymėmis; „Naujas pokalbis“ išvalo; Nustatymuose – „Ištrinti pokalbius ir pažangą“.
  *Patikra:* testas – naujas procesas (išvalyta atmintis) atkuria pokalbį, AI istorija be nuotraukų; senos nuotraukos trinamos, kai pokalbis ilgesnis nei 60 žinučių.
- [x] Užduoties planas automatiškai tampa varnelių sąrašu šone (`[[planas]]`, o jei AI žymės nepadėjo – pirmas numeruotas sąrašas po įkeltos užduoties); AI pažymi atliktus po patikros, studentas gali pažymėti pats.
  *Patikra:* testai (planas su žyme ir be jos, `[[atlikta 2]]`); Playwright 1280 ir 480, šviesi ir tamsi, be JS klaidų; dizaino tikrintuvas – be naujų pažeidimų.
- [ ] Išleidimas: „Kas naujo“ 2.3, privatumo tekstas (pokalbiai saugomi kompiuteryje), Monge_Setup Viliui į Atsisiuntimus.
  *Rezultatas (kol kas):* `pazanga.py`, API `/api/kor_pokalbis` ir `/api/kor_pazanga`, `testai/test_pazanga.py` (15 testų); Playwright
  (LT/EN, tamsi/šviesi, 1280/480): tema → išmokta, užduotis → planas, paleidimas iš naujo → pokalbis ir planas atkurti, be JS klaidų
  ir horizontalaus slinkimo; dizaino tikrintuvas - 337 (be naujų). Liko: Vilius išbando su tikru AI savo kompiuteryje.

## Fazė 3 – pagalbininkas inžinerinėms programoms (Monge 2.1, Viliaus sprendimas 2026-12-12)
Tikslas: Monge padeda mokytis AutoCAD, SOLIDWORKS, Inventor, Revit ir Fusion. Du būdai: „Mato ekraną“ (veikia su bet kuria programa)
ir „Tikrina darbą“ (skaito modelį per programos jungtį).
- [x] `programos.py` – vienas programų sąrašas: procesai, mokymosi kelias (7–10 temų), taisyklės AI, užduoties pavyzdys – testai
- [x] Programos pasirinkimas korepetitoriuje; atidaryta programa atpažįstama pati; apatinė juosta ir „Šalia programos“ – pagal ją
- [x] „Mato ekraną“: mygtukas „Ekranas“ ir Ctrl+Alt+K bet kurioje programoje – tik to lango nuotrauka (iki 1600 px, JPEG), siunčiama AI tik su tuo klausimu, neišsaugoma
- [x] AI žymės `[[rodyk y x | pavadinimas]]` → numeriai nuotraukoje pokalbyje ir raudoni žiedai ekrane (permatomas langas, pro kurį galima spausti, dingsta po 8 s)
- [x] SOLIDWORKS ir Inventor jungtis (COM, `jungtys.py`): eskizų būsena, elementų klaidos, medžiaga, masė, parametrai, surinkimo ryšiai, brėžinio lapai (formatas, projekcija, vaizdai, matmenys, kampinis įrašas) + „Dėstytojo akis“ – testai su netikrais COM objektais
- [x] Revit ir Fusion – patikra pagal lango nuotrauką („Patikrink pagal ekraną“)
- [x] Windows patikra GitHub'e: Notepad lango nuotrauka ir žiedas ekrane (`irankiai/windows_ekrano_patikra.py`)
- [ ] Išbandyti Viliaus kompiuteryje su tikrais SOLIDWORKS ir Inventor failais (aplinkoje, kur kuriama, šių programų nėra)
- [ ] Fusion jungtis: Python priedas Fusion viduje, kuris siunčia modelio santrauką į Monge (localhost)
- [ ] Revit jungtis: pyRevit plėtinys arba .NET priedas – modelio santrauka (lygiai, sienos, patalpos, lapai)
- [ ] Balsu: klausimas balsu ir atsakymas balsu (nemokamai, Windows kalbos atpažinimas)

## Fazė 3b – Monge telefonui (Viliaus prašymas 2026-12-14)
Tikslas: Monge korepetitorius ir telefone (iPhone ir Android), nemokamai. Telefonas nesusijęs su kompiuterio programa,
todėl „mato“ per telefonu padarytą ekrano ar brėžinio nuotrauką.
- [x] `telefonas/` – programėlė (PWA) futuristine „Epiūras iš šviesos“ tema; AI tiesiai iš telefono su studento raktu
- [x] Tos pačios temos ir AI instrukcijos kaip kompiuteryje (`korepetitorius.sistema(..., telefonas=True)`), duomenys surenkami `irankiai/telefonas.py`
- [x] Nuotrauka kamera → AI žymės ant nuotraukos; „Padariau – patikrink“ atidaro kamerą; užduoties PDF; standartų atmintinė be interneto
- [x] Android APK per GitHub Actions (Capacitor, `monge-telefonas.yml`) – nemokamai, diegiama iš failo
- [ ] Paskelbti programėlę viešu adresu (iPhone diegiama tik per Safari „Į pradžios ekraną“) – laukia Viliaus sutikimo
- [ ] App Store / Google Play – mokami kūrėjo mokesčiai (Apple 99 $/m., Google 25 $ vienkart.), todėl kol kas ne

## Fazė 4 – B2C augimas ir „Plus“ (tik kai bus naudotojų)
- [ ] Svetainė: korepetitorius kaip pagrindinė žinutė
- [ ] „Brėžly Plus“: savas AI serveris, mokėjimai, privatumo politika – tik po atskiro Viliaus sprendimo
