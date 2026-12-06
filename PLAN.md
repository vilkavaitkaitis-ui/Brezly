# Brėžly – planas: dizaino sistema (etapas iki beta testuotojų)

> Būsena: **patvirtinta 2026-11-28; 2026-12-06 Vilius pasirinko naują dizainą „Stiklas“ (žr. žemiau).** Milestones žymimi ☐ / ☑.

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
- `brezly.css` - žetonų blokas tarp `/* == ŽETONAI ==` ir `/* == ŽETONŲ PABAIGA == */`: paletė (`--popierius`, `--juoda`, `--balta`, `--geltona`, `--melyna`, `--raudona`, `--pilka`), atspalviai (`--pilka-25`, `--melyna-60`… - skaičius = tamsumas %), prasminiai žetonai šviesiai ir tamsiai temai (`--bg`, `--card`, `--text`, `--line`, `--accent`…), šriftai (`--font`, `--mono`) ir rėmelis (`--s`). Esami vardai palikti (jais jau parašyta ~550 vietų), todėl ne `--bh-*`. Po bloko - komponentai, po jų - ekranai. Senas sluoksnis pašalinamas.
- `brezly.js` - `rodytiDizaina()`: stiliaus puslapis programoje (Nustatymai → Apie → „Dizaino sistema“).
- `irankiai/dizainas_tikrinti.py` - randa spalvas ir šriftus ne iš sistemos (CSS, JS, HTML); `irankiai/dizainas_bazine.json` - dabartinė būklė; `testai/test_dizainas.py` neleidžia pridėti naujų pažeidimų.
- `irankiai/ekranai.py` - visų rodinių ekrano nuotraukos (LT/EN × šviesi/tamsi × 1280/480) ir palyginimas prieš/po pikseliais.
- `DIZAINAS.md` - trumpas žetonų ir komponentų aprašas (kuo naudotis, kada).

## Milestones
Kiekvienas - atskira šaka ir commit, patikrinamas atskirai.

1. ☑ **Planas** - šis failas. *Patikra:* Vilius patvirtina.
2. ☑ **Žetonai ir tikrintuvas** - visos spalvos/atspalviai pavadinti `:root` (šviesi + tamsi), `dizainas_tikrinti.py` parodo, kas dar ne iš sistemos.
   *Patikra:* tikrintuvas veikia; ekrano nuotraukos prieš/po sutampa (pikselių skirtumas ≈ 0).
   *Rezultatas:* 59 žetonai (40 spalvų reikšmių); Bauhaus sluoksnyje neliko nė vienos spalvos reikšme (154 pakeista į `var(--…)`); 112 nuotraukų prieš/po - 0 skirtingų pikselių. Tikrintuvas rado 345 pažeidimus - visi senajame sluoksnyje, `brezly.js` (34 `style` su spalvomis, 31 sena spalva) ir `brezly.html` (senas logotipas) - juos tvarko 5 etapas. `#1f1f1f` sujungta su `#1e1e1e` (skiriasi 1 vienetu, tik užvedus pelę).
3. ☐ **Stiliaus puslapis** - programoje rodomi visi komponentai: spalvos, šriftai, tarpai; mygtukai (pagrindinis, antrinis, Tikrinti, Užuomina, išjungtas); įvesties laukai, jungiklis, pasirinkimai; kortelės (pamoka, praktika, iššūkis, daiktas); žymės (BETA, lygis, XP); pranešimai (gerai / klaida / info, „toast“); langelis; viršutinė ir apatinė juostos; brėžinio lapas su pozicijomis, žingsnių langeliai; personažai ir nuotaikos. Perjungiklis šviesi/tamsi.
   *Patikra:* Playwright 1280 ir 480 px, šviesi ir tamsi, be JS klaidų; Viliui - nuoroda peržiūrai.
4. ☐ **Viliaus peržiūra** - pastabos taisomos tik žetonuose / stiliaus puslapyje.
   *Patikra:* Vilius patvirtina stiliaus puslapį.
5. ☐ **Pritaikymas visiems ekranams** - pašalinamas senas sluoksnis, JS šablonuose `style="..."` su spalvomis keičiami sistemos klasėmis/žetonais, senos spalvos iš `brezly.html`.
   *Patikra:* tikrintuvas - 0 pažeidimų; visų rodinių nuotraukos (pradžia, pamoka, testas, praktika, iššūkis, kartojimas, žinynas, spinta, lygiai, profilis, nustatymai, langeliai, mini, „Šalia AutoCAD“) LT/EN × šviesi/tamsi × 1280/480 - be regresijų; visi testai.
6. ☐ **Išleidimas** - naujienos, `PATIKRA.md` skyrius, versija 1.6 (kartu su T1–T3 žemiau), diegimo failas į Atsisiuntimus.
   *Patikra:* surinkimas sėkmingas, Vilius įdiegia ir atsidaro.

## 1.6 papildomai: tema pagal AutoCAD ir kontrolinis testas (Vilius patvirtino 2026-11-30)

**Tikslas.** (1) Brėžly pats persijungia į tamsią/šviesią temą pagal AutoCAD. (2) Kontrolinis testas tinka visiems:
nustato, ką jau moki, ir mokymas prasideda nuo spragų, ne nuo nulio.

**Sprendimai.** Testas = klausimai + 3 užduotys AutoCAD'e. Pamokos, kurias moki, gauna žymę „moki“ be XP ir lieka atidarytos.
Darbas į 1.6, lygiagrečiai su JS perkėlimu (`PLAN_JS.md` – šios funkcijos įtraukiamos į perkėlimą).

**Kas neįeina.** Nauji klausimai ar pamokos (naudojami esami 45 pamokų testų klausimai ir esami iššūkių brėžiniai), 3D užduotys teste.

**Kaip veikia testas.**
- Kur: vedlyje trečias pasirinkimas „Jau moku – pasitikrinti“; bet kada – iš Pamokų.
- Klausimai: po 2 kiekvienai iš 15 pamokų (iš `pamokos.json` → `testas`), pamokų tvarka. Abu teisingi – „moki“, vienas – „pakartok“, nė vieno – „mokysiesi“.
  Jei 3 pamokos iš eilės – „mokysiesi“, testas baigiasi (likusios – „mokysiesi“).
- Užduotys AutoCAD'e (tik jei klausimai rodo, kad tą sritį moki ar beveik moki):
  1) iššūkio „Plokštelė“ brėžinys – tikslus braižymas, 2D (pamokos „Tikslus braižymas“, „2D brėžinys“);
  2) matmenys pirmajam brėžiniui (pamoka „Matmenys“; tame pačiame brėžinyje);
  3) „Užapvalinta plokštė“ – redagavimas (FILLET, COPY/MIRROR; pamoka „Redagavimas“). „Masyvai“ – tik klausimai.
  Užduotis įveikta – susijusios pamokos „moki“; neįveikta ar praleista – „moki“ tampa „pakartok“. Tikrina esamas iššūkių variklis (`issukiai.py`) + naujas matmenų palyginimas.
- Rezultatas: 15 pamokų žemėlapis (moki / pakartok / mokysiesi), „Pradėti“ veda į pirmą ne „moki“ pamoką; „KITA:“ juostoje praleidžia „moki“. Išsaugoma `S.kontrolinis`.

**Milestones**
- T1. ☑ **Tema pagal AutoCAD** – `busena` grąžina `tema_acad` (COLORTHEME: 0 tamsi, 1 šviesi); Nustatymuose ir vedlyje – Tamsi / Šviesi / Kaip AutoCAD (naujiems – numatytoji); be AutoCAD – pagal Windows.
  *Patikra:* Python testas (imitacinis AutoCAD su COLORTHEME 0/1), Playwright: tema persijungia, kai pasikeičia `tema_acad`; LT/EN; ekranų nuotraukos.
  *Rezultatas:* veikia (2 Python testai, Playwright: AutoCAD tamsi→šviesi persijungia; pasirinkta „Tamsi“ nekeičiama; be AutoCAD – pagal Windows). Ekranuose pasikeitė tik Nustatymai. Pakeliui pataisyta: langeliai 480 px pločio nebeišlenda už krašto, Nustatymų pasirinkimai siaurame lange eina po pavadinimu.
- T2. ☑ **Kontrolinis testas: klausimai ir žemėlapis** – testo ekranas, ankstyvas sustojimas, rezultatų žemėlapis, „moki“ žymės pamokų sąraše, vedlio pasirinkimas.
  *Patikra:* Playwright scenarijai (pradedantysis – sustoja po 3 pamokų; patyręs – visi „moki“; mišrus), 1280/480, LT/EN, jokių JS klaidų; dizaino tikrintuvas – be naujų pažeidimų.
  *Rezultatas:* veikia; `testai/test_kontrolinis.py` (3 scenarijai), `ekranai.py` + 3 rodiniai (įžanga, klausimas, rezultatas), 136 nuotraukos be JS klaidų ir horizontalaus slinkimo; tikrintuvas – 345 (be naujų). Mygtukas „Nežinau“, „Kita:“ ir „Pradėti“ praleidžia „moki“ pamokas.
- T3. ☑ **Kontrolinis testas: užduotys AutoCAD'e** – 3 užduotys, matmenų palyginimas, žemėlapio korekcija.
  *Patikra:* Python testai su imitaciniais brėžiniais (teisingas / su klaida / tuščias); Vilius išbando su AutoCAD.
  *Rezultatas:* `issukiai.tikrinti_matmenis`, `/api/kt_uzduotis_pradeti` ir `/api/kt_uzduotis_tikrinti`; užduotys rezultatų ekrane („2 dalis“), galima atlikti ir vėliau. Testai: 4 Python (matmenys, plokštelė, nežinoma užduotis) + Playwright scenarijus (neįveikta → „pakartok“, įveikta → „moki“). Liko: Vilius išbando su tikru AutoCAD (1.6 beta).

## 2026-12-06: dizainas „Stiklas“ (1.6)
Vilius peržiūrėjo naujas kryptis (dizaino lapas „Brėžly – naujas dizainas“) ir pasirinko **„Stiklas“**: permatomi skydeliai virš
tamsiai mėlyno / šviesaus fono, oranžinė (veiksmas) ir žydra (atlikta), šriftai Geist ir Geist Mono (`sriftai/`, OFL).
Bauhaus 3–5 etapai (stiliaus puslapis, peržiūra, pritaikymas) **pakeisti**: tas pats žetonų blokas `brezly.css` gavo naujas reikšmes,
o „1.6 STIKLAS“ sluoksnis failo gale perrašo formą (kampai, briaunos, šešėliai, šriftai, sakinio raidės). Senas tamsus sluoksnis ir
Bauhaus sluoksnis lieka po juo - jų išvalymas (dizaino tikrintuvo 337 pažeidimai) - kitas darbas.
Personažai lieka Bauhaus spalvų (`--pers-*` žetonai). „Kas naujo“ langą uždaro tik žmogus („Supratau“ arba ✕).
Išleidimas: pirma bandomasis diegimo failas Viliui, visiems - kai patvirtins.
