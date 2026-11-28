# Brėžly – planas: dizaino sistema (etapas iki beta testuotojų)

> Būsena: **juodraštis – laukia Viliaus patvirtinimo.** Milestones žymimi ☐ / ☑.

## Tikslas
Brėžly (Windows programa) turi atrodyti ir elgtis vienodai kiekviename ekrane, kad beta testuotojai
pranešinėtų apie tikras klaidas, o ne apie „čia mygtukas kitoks“. Tam – viena **dizaino sistema**:
žetonai (spalvos, šriftai, tarpai) ir pakartotiniai komponentai, matomi viename **stiliaus puslapyje**.

## MVP (kada „baigta“)
- Visos spalvos, šriftai ir rėmeliai programoje ateina iš vieno žetonų rinkinio (šviesi ir tamsi tema).
- Yra stiliaus puslapis su visais komponentais; Vilius jį peržiūrėjo ir patvirtino.
- Visi ekranai naudoja tik sistemos komponentus; ekrano nuotraukose (LT/EN, šviesi/tamsi, 1280 ir 480 px) nėra „senojo tamsaus“ stiliaus likučių.
- Testai praeina, išleista nauja versija.

## Technologijos (keisti negalima)
- Python 3 (`http.server`, pywin32 COM su AutoCAD), HTML + CSS + JS **be karkasų**.
- Dizainas „Brėžinys yra sąsaja“ (Bauhaus, 1.3): popierius `#f7f5f0`, juoda `#111111`, geltona `#ffc400`, mėlyna `#1f4fd1`, raudona `#e2362b`; šriftai Archivo + Space Mono (WOFF, be interneto); 3 px rėmeliai, be apvalinimų.
- PyInstaller + Inno Setup, GitHub Actions, viskas nemokama.

## Kas NEĮEINA
- Naujos pamokos (15 lieka, kaip yra).
- Telefono programėlė ir svetainė (šis etapas - tik Windows programa).
- Naujas dizainas ar nauji personažai - tik esamos sistemos sutvarkymas.
- Naujos funkcijos (iššūkių įjungimas visiems, testavimo įrankiai, likusios idėjos) - atskiri planai vėliau.

## Dabartinė būklė (išmatuota 2026-11-28)
- `brezly.css` - 1085 eil.: **senasis tamsus sluoksnis** (667 eil., 69 spalvos ne iš paletės) + **Bauhaus sluoksnis** (417 eil.) jį perrašo. Dalis senų taisyklių vis dar matosi.
- Bauhaus sluoksnyje 27 atspalviai be pavadinimų (tamsios temos ir šviesūs fonai) - turi tapti žetonais.
- `brezly.js` - 20 spalvų ne iš paletės ir 125 `style="..."` HTML šablonuose; `brezly.html` - 7 senos spalvos.

## Failai
- `brezly.css` - viršuje vienas `:root` blokas su žetonais (`--bh-*` spalvos, `--sp-*` tarpai, `--sriftas`, `--mono`, `--remas`), po jo - komponentai, po jų - ekranai. Senas sluoksnis pašalinamas.
- `brezly.js` - `rodytiDizaina()`: stiliaus puslapis programoje (Nustatymai → Apie → „Dizaino sistema“).
- `irankiai/dizainas_tikrinti.py` - randa spalvas ir stilius ne iš sistemos (CSS, JS, HTML); testas neleidžia pridėti naujų.
- `DIZAINAS.md` - trumpas žetonų ir komponentų aprašas (kuo naudotis, kada).

## Milestones
Kiekvienas - atskira šaka ir commit, patikrinamas atskirai.

1. ☐ **Planas** - šis failas. *Patikra:* Vilius patvirtina.
2. ☐ **Žetonai ir tikrintuvas** - visos spalvos/atspalviai pavadinti `:root` (šviesi + tamsi), `dizainas_tikrinti.py` parodo, kas dar ne iš sistemos.
   *Patikra:* tikrintuvas veikia; ekrano nuotraukos prieš/po sutampa (pikselių skirtumas ≈ 0).
3. ☐ **Stiliaus puslapis** - programoje rodomi visi komponentai: spalvos, šriftai, tarpai; mygtukai (pagrindinis, antrinis, Tikrinti, Užuomina, išjungtas); įvesties laukai, jungiklis, pasirinkimai; kortelės (pamoka, praktika, iššūkis, daiktas); žymės (BETA, lygis, XP); pranešimai (gerai / klaida / info, „toast“); langelis; viršutinė ir apatinė juostos; brėžinio lapas su pozicijomis, žingsnių langeliai; personažai ir nuotaikos. Perjungiklis šviesi/tamsi.
   *Patikra:* Playwright 1280 ir 480 px, šviesi ir tamsi, be JS klaidų; Viliui - nuoroda peržiūrai.
4. ☐ **Viliaus peržiūra** - pastabos taisomos tik žetonuose / stiliaus puslapyje.
   *Patikra:* Vilius patvirtina stiliaus puslapį.
5. ☐ **Pritaikymas visiems ekranams** - pašalinamas senas sluoksnis, JS šablonuose `style="..."` su spalvomis keičiami sistemos klasėmis/žetonais, senos spalvos iš `brezly.html`.
   *Patikra:* tikrintuvas - 0 pažeidimų; visų rodinių nuotraukos (pradžia, pamoka, testas, praktika, iššūkis, kartojimas, žinynas, spinta, lygiai, profilis, nustatymai, langeliai, mini, „Šalia AutoCAD“) LT/EN × šviesi/tamsi × 1280/480 - be regresijų; visi testai.
6. ☐ **Išleidimas** - naujienos, `PATIKRA.md` skyrius, versija 1.6, diegimo failas į Atsisiuntimus.
   *Patikra:* surinkimas sėkmingas, Vilius įdiegia ir atsidaro.
