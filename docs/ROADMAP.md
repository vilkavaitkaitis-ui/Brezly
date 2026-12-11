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

## Fazė 2 – mokymosi kelias
- [ ] Pažanga: kurias temas AI patvirtino kaip išmoktas, ir „tęsk nuo ten, kur baigei“
- [ ] Pokalbis išsaugomas tarp paleidimų
- [ ] Užduoties planas išsaugomas kaip kontrolinis sąrašas (žymimi atlikti punktai)

## Fazė 3 – daugiau programų
- [ ] Inventor jungtis (COM): dalies santrauka, eskizai, ypatybės, brėžinio lapai
- [ ] Bendra `programa` sąsaja santraukai, kad korepetitorius nežinotų, kuri programa atidaryta

## Fazė 4 – B2C augimas ir „Plus“ (tik kai bus naudotojų)
- [ ] Svetainė: korepetitorius kaip pagrindinė žinutė
- [ ] „Brėžly Plus“: savas AI serveris, mokėjimai, privatumo politika – tik po atskiro Viliaus sprendimo
