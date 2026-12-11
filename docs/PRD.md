# Brėžly 2.0 – techninis aprašas

Brėžly lieka ta pati Windows programa (Python vietinis serveris + HTML sąsaja „--app“ lange + AutoCAD per COM).
2.0 prideda AI korepetitorių. **Jokių naujų Python paketų:** AI kalbinamas per `urllib` (standartinė biblioteka),
todėl `.exe`, MSIX ir diegimas nesikeičia.

## Moduliai

| Failas | Ką daro |
|---|---|
| `ai_tiekejai.py` | Vienoda sąsaja AI tiekėjams: Gemini, Groq, Claude. Užklausa → tekstas. Klaidos lietuviškai ir angliškai. |
| `brezinio_santrauka.py` | Iš AutoCAD per COM surenka brėžinio santrauką: lapai, sluoksniai, objektų kiekiai, matmenys, tekstai, 3D kūnai, rėmelis ir kampinis įrašas. Ribota (iki 4000 objektų), kad neužstrigtų. |
| `destytojo_akis.py` | Taisyklių patikra iš santraukos – be AI, be interneto. Grąžina pastabų sąrašą (lygis, tekstas, kaip taisyti). |
| `korepetitorius.py` | Režimai, temų kelias `TEMOS`, sistemos instrukcija (mokymosi ciklas, standartų atmintinė), kontekstas (santrauka, pastabos), pokalbio istorija, priedai (PDF/nuotrauka). |
| `brezly.py` | Nauji veiksmai `/api/kor_*`, `/api/akis`. |
| `brezly.js`, `brezly.css`, `brezly.html` | Rodinys „Korepetitorius“ (pagrindinis), rakto vedlys, pokalbis, „Dėstytojo akis“. |

## Sujungimo eilė

1. `ai_tiekejai.py` (testuojama be tinklo – netikras atsakymas).
2. `brezinio_santrauka.py` + `destytojo_akis.py` (testuojama su netikru brėžiniu).
3. `korepetitorius.py` (instrukcija + kontekstas).
4. API veiksmai `brezly.py`.
5. Sąsaja.

## API (vietinis serveris, tik POST, su sesijos raktu kaip ir visi kiti)

| Kelias | Gija | Įvestis → išvestis |
|---|---|---|
| `/api/kor_nustatymai` | greitas | `{}` → `{tiekejas, modelis, turi_rakta, rakto_pabaiga}`; `{tiekejas, raktas?, modelis?}` → išsaugo |
| `/api/kor_tikrinti_rakta` | lygiagretus | `{}` → `{ok, klaida?}` – trumpa užklausa tiekėjui |
| `/api/kor_kontekstas` | AutoCAD | `{}` → `{santrauka, pastabos}` |
| `/api/akis` | AutoCAD | `{}` → `{pastabos, santrauka}` – tik taisyklės, be AI |
| `/api/kor_klausti` | lygiagretus | `{rezimas, tekstas, kontekstas?, priedas?{tipas, duomenys(base64), vardas}}` → `{ok, atsakymas, klaida?}` |
| `/api/kor_isvalyti` | greitas | pokalbio istorija išvaloma |

AI užklausa vyksta **ne AutoCAD gijoje** – sąsaja ir tikrinimas neužstringa, kol AI galvoja.

## Raktai ir duomenys

- `Dokumentai\Brezly\ai.json`: `{tiekejas, modelis, raktai:{gemini, groq, claude}}`. Niekada į repozitoriją,
  niekada į žurnalą (`brezly.log`), sąsajai grąžinami tik 4 paskutiniai simboliai.
- Senasis `api_raktas.txt` (Pilotas) lieka kaip buvo ir niekada neskelbiamas.
- AI siunčiama tik tai, ką studentas paklausia, brėžinio santrauka ir jo įkeltas failas – tik kai AI įjungtas.

## Tiekėjai (2026-12)

| Tiekėjas | Numatytas modelis | Priedai | Pastaba |
|---|---|---|---|
| Gemini | `gemini-3.6-flash` (atsarginis `gemini-3.5-flash`) | nuotrauka, PDF | Nemokamas lygis, veikia ES; nemokamo lygio duomenys gali būti naudojami Google produktams tobulinti |
| Groq | `qwen/qwen3.8-27b` (atsarginis `openai/gpt-oss-120b`) | nuotrauka | Nemokamas be kortelės, griežti limitai |
| Claude | `claude-haiku-5-5` | nuotrauka, PDF | Mokamas raktas – pasirinktinai |
| Brėžly Plus | – | – | Vieta ateičiai, neįjungta |

Modelių vardai keičiasi – jie laikomi viename žodyne `ai_tiekejai.MODELIAI`, o 404 atveju bandomas atsarginis.

## Dažniausios klaidos

- 400/403 su netinkamu raktu → „Raktas netinka“ + nuoroda, kur gauti naują.
- 429 → „Nemokamas limitas išnaudotas – pabandyk po minutės arba pakeisk tiekėją“.
- Nėra interneto / užkarda → „Nepavyko pasiekti {tiekėjas}“. „Dėstytojo akis“ veikia toliau.
- Per didelis priedas → riba 10 MB (base64 pavidalu ~13,5 MB; serverio riba 20 MB).

## Ekranai

- **Korepetitorius** (pagrindinis): viršuje režimai, centre pokalbis, apačioje įvestis + „Pridėti užduotį“ + „Patikrink mano brėžinį“.
  Kairėje/viršuje – AutoCAD būsena ir trumpa brėžinio santrauka.
- **Rakto vedlys** (kai rakto nėra): 3 žingsniai – pasirink tiekėją → gauk raktą (nuoroda) → įklijuok ir patikrink.
- **Nustatymai → AI**: tiekėjas, modelis, raktas, „Pamiršti raktą“.

## Dizaino sistema

1.6 „Stiklas“ žetonai (`brezly.css`). Pokalbio burbulai – esami `kortele` paviršiai; jokių naujų spalvų.
