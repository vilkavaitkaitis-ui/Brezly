"""
Brėžly AI korepetitorius: režimai, sistemos instrukcija, kontekstas ir pokalbio istorija.

Brėžly 2.0 neturi pamokų - mokoma tik pokalbyje. Trys režimai (kaip Astra AI: Socratic / Solver / Exam prep):
  mokytis       - AI veda temą: paaiškina, duoda mažą užduotį AutoCAD'e, patikrina nubraižytą („Nubraižiau – patikrink“);
  pagalba       - trumpas tiesus atsakymas: komanda, kur spausti, ką reiškia klaida;
  atsiskaitymas - patikra pagal užduotį ir „Dėstytojo akies“ pastabas, sąrašas ką taisyti.

Nustatymai (tiekėjas, modelis, raktai) - Dokumentai\\Brezly\\ai.json. Raktai niekur kitur neįrašomi.
"""

import json
import os
import sys
import threading
import time

import ai_tiekejai as AI
import destytojo_akis
from vertimas import tr

PROGRAMOS_APLANKAS = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
REZIMAI = ("mokytis", "pagalba", "atsiskaitymas")
MAKS_ISTORIJA = 12              # paskutinių žinučių (klausimas + atsakymas = 2)
MAKS_PRIEDAS = 10 * 1024 * 1024
PRIEDU_TIPAI = ("image/png", "image/jpeg", "image/webp", "application/pdf")
# Mokymosi kelias: AI pagal jį veda „nuo nulio“ ir siūlo kitą temą. Pavadinimai rodomi sąsajoje.
TEMOS = [
    ("pradzia", "Pirmi žingsniai", "sąsaja, komandų eilutė, naujas failas iš acadiso.dwt, vienetai mm, ZOOM ir PAN, išsaugojimas"),
    ("linijos", "Linijos ir koordinatės", "LINE, absoliučios ir santykinės koordinatės (@x,y ir @ilgis<kampas), ORTHO, OSNAP, PLINE"),
    ("redagavimas", "Braižymas ir redagavimas", "CIRCLE, ARC, RECTANG, TRIM, EXTEND, OFFSET, FILLET, CHAMFER, MIRROR, ARRAY, MOVE, COPY, ROTATE"),
    ("sluoksniai", "Sluoksniai ir linijų tipai", "LAYER, ISO 128 linijos (kontūras storas, matmenų ir brūkšniavimo - perpus plonesnės, ašys - brūkšnys taškas), LTSCALE"),
    ("matmenys", "Matmenys", "DIMSTYLE pagal ISO 129, DIMLINEAR, DIMALIGNED, DIMRADIUS, DIMDIAMETER, DIMANGULAR, ⌀ ir R ženklai, matmenų neperrašyti ranka"),
    ("lapas", "Lapas, rėmelis ir kampinis įrašas", "Layout, formatai A4 ir A3, rėmelis, kampinis įrašas ISO 7200, MVIEW ir masteliai ISO 5455, šriftas ISOCPEUR"),
    ("pjuviai", "Pjūviai ir kirtiniai", "HATCH (ANSI31), pjūvio plokštuma ir žymėjimas A-A, kirtinys, pusiau vaizdas - pusiau pjūvis"),
    ("3d", "3D modelis", "EXTRUDE, REVOLVE, PRESSPULL, UNION, SUBTRACT, FILLETEDGE, UCS, vaizdo stiliai"),
    ("vaizdai", "Brėžinys iš 3D modelio", "VIEWBASE (pirmo kampo projekcija), VIEWPROJ, VIEWSECTION, VIEWDETAIL, izometrinis vaizdas, matmenys lape"),
    ("spausdinimas", "Spausdinimas į PDF", "PLOT, puslapio nustatymai, linijų storiai (monochrome.ctb), PUBLISH - keli lapai į vieną PDF"),
]
_UZRAKTAS = threading.Lock()
POKALBIS = {"zinutes": [], "uzduotis": None}      # uzduotis - paskutinis įkeltas failas {vardas, tipas, duomenys}


# ------------------------------------------------------------------ nustatymai
def _kelias(aplankas):
    return os.path.join(aplankas, "ai.json")


def nustatymai(aplankas):
    try:
        with open(_kelias(aplankas), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    tiek = d.get("tiekejas") if d.get("tiekejas") in AI.TIEKEJAI else AI.NUMATYTAS
    raktai = {k: v for k, v in (d.get("raktai") or {}).items() if k in AI.TIEKEJAI and isinstance(v, str)}
    return {"tiekejas": tiek, "modelis": d.get("modelis") or "", "raktai": raktai,
            "rezimas": d.get("rezimas") if d.get("rezimas") in REZIMAI else "mokytis"}


def issaugoti(aplankas, **pakeitimai):
    """Pakeičia ir įrašo nustatymus. raktas="" - pamiršti dabartinio tiekėjo raktą."""
    n = nustatymai(aplankas)
    if pakeitimai.get("tiekejas") in AI.TIEKEJAI:
        if pakeitimai["tiekejas"] != n["tiekejas"]:
            n["modelis"] = ""
        n["tiekejas"] = pakeitimai["tiekejas"]
    if "modelis" in pakeitimai:
        n["modelis"] = str(pakeitimai["modelis"] or "").strip()[:80]
    if pakeitimai.get("rezimas") in REZIMAI:
        n["rezimas"] = pakeitimai["rezimas"]
    if "raktas" in pakeitimai:
        r = str(pakeitimai["raktas"] or "").strip()
        if r:
            n["raktai"][n["tiekejas"]] = r[:300]
        else:
            n["raktai"].pop(n["tiekejas"], None)
    os.makedirs(aplankas, exist_ok=True)
    laikinas = _kelias(aplankas) + ".tmp"
    with open(laikinas, "w", encoding="utf-8") as f:
        json.dump(n, f, ensure_ascii=False, indent=1)
    os.replace(laikinas, _kelias(aplankas))
    return n


def viesi(n):
    """Nustatymai sąsajai: be rakto (tik 4 paskutiniai simboliai)."""
    r = n["raktai"].get(n["tiekejas"], "")
    return {"tiekejas": n["tiekejas"], "modelis": n["modelis"], "rezimas": n["rezimas"],
            "turi_rakta": bool(r), "rakto_pabaiga": r[-4:] if len(r) >= 8 else "",
            "tiekejai": [{"id": k, "pavadinimas": v["pavadinimas"], "nemokamas": v["nemokamas"],
                          "rakto_url": v["rakto_url"], "modeliai": v["modeliai"],
                          "pdf": "application/pdf" in v["priedai"], "turi_rakta": bool(n["raktai"].get(k))}
                         for k, v in AI.TIEKEJAI.items()],
            "temos": [{"id": i, "pavadinimas": p} for i, p, _ in TEMOS]}


# ------------------------------------------------------------------ žinios
def _json(vardas):
    try:
        with open(os.path.join(PROGRAMOS_APLANKAS, vardas), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _kelias_tekstas():
    return "\n".join(f"{n}. {p}: {apie}" for n, (_, p, apie) in enumerate(TEMOS, 1))


def _atmintine():
    eil = []
    for sk in _json("zinynas.json").get("atmintine") or []:
        eil.append(f"{sk.get('pavadinimas')}: " + "; ".join(" – ".join(map(str, e)) for e in sk.get("eilutes") or [])
                   + (f". {sk['pastaba']}" if sk.get("pastaba") else ""))
    return "\n".join(eil)


REZIMU_INSTRUKCIJOS = {
    "mokytis": (
        "REŽIMAS: MOKYTIS. Brėžly neturi pamokų - mokymąsi vedi tu, čia, pokalbyje. Tikslas - kad studentas suprastų ir padarytų pats.\n"
        "Kai studentas nori išmokti temą arba pradėti nuo nulio:\n"
        "1) jei nežinai, ką jis jau moka, paklausk vienu trumpu klausimu (sako „nuo nulio“ - pradėk nuo 1 temos);\n"
        "2) paaiškink esmę iki 5 sakinių, su komandomis;\n"
        "3) duok VIENĄ mažą užduotį AutoCAD'e su konkrečiais skaičiais, kurią galima patikrinti iš brėžinio "
        "(pvz. „Nubraižyk 80×50 stačiakampį, kampuose R10“);\n"
        "4) paprašyk nubraižyti ir spausti „Nubraižiau – patikrink“.\n"
        "Kai studentas parašo „Nubraižiau – patikrink“, palygink brėžinio objektų sąrašą ir matmenis su paskutine užduotimi: "
        "pirma konkrečiai pasakyk, kas teisinga, tada vieną svarbiausią klaidą ir kaip ją ištaisyti. "
        "Jei viskas teisinga - pagirk ir duok kitą, šiek tiek sunkesnę užduotį; kai tema išmokta - pasiūlyk kitą temą iš kelio. "
        "Jei brėžinio nematai (AutoCAD neprijungtas), paprašyk atidaryti brėžinį ir spausti dar kartą.\n"
        "Kai studentas klausia ar stringa - pradėk nuo užuominos ar klausimo, pilną eigą duok tik paprašytas. "
        "Baik vienu konkrečiu veiksmu, ką daryti dabar."),
    "pagalba": (
        "REŽIMAS: GREITA PAGALBA. Atsakyk trumpai ir tiesiai: kokia komanda, kokia seka, kur spausti, ką reiškia klaida. "
        "Iki 6 eilučių, jei nepaprašyta daugiau."),
    "atsiskaitymas": (
        "REŽIMAS: ATSISKAITYMAS. Peržiūrėk darbą kaip dėstytoja prieš priimdama: remkis užduotimi (jei įkelta), "
        "„Dėstytojo akies“ pastabomis ir brėžinio santrauka. Pateik numeruotą sąrašą, ką taisyti, svarbiausia pirma, "
        "ir trumpai - kas jau gerai. Jei ko nors iš santraukos negali patikrinti (pvz. linijų storio spaudinyje), taip ir pasakyk."),
}


def sistema(rezimas, kalba="lt"):
    lt = kalba != "en"
    return "\n\n".join(x for x in [
        ("Tu - Brėžly, AI korepetitorius inžinerinės grafikos studentams, kurie braižo AutoCAD'e (vėliau - ir kitose inžinerinėse programose). "
         "Kalbi kaip vyresnio kurso draugas, gerai mokantis AutoCAD: trumpai, aiškiai, draugiškai, be pamokslavimo."),
        ("Atsakyk lietuviškai." if lt else "Answer in English."),
        ("Taisyklės: AutoCAD komandas rašyk angliškai didžiosiomis (pvz. VIEWSECTION, DIMLINEAR). "
         "Remkis LST EN ISO standartais (ISO 128 linijos, ISO 5455 masteliai, ISO 7200 kampinis įrašas, ISO 3098 šriftas ISOCPEUR, "
         "ISO 129 matmenys, projekcijos - pirmo kampo metodas). Nesugalvok matmenų ir reikalavimų, kurių nėra užduotyje ar brėžinyje - "
         "jei kažko nežinai ar nematai, pasakyk ir paklausk. Brėžinio santrauka - tai, ką Brėžly perskaitė iš AutoCAD; ji gali būti nepilna."),
        ("Sąžiningumas: nedaryk viso darbo už studentą ir nekurk pilno brėžinio jo vardu. Jei prašo „padaryk už mane“ - "
         "pasiūlyk eiti žingsniais kartu ir patikrinti jo rezultatą."),
        ("Formatas: paprastas tekstas, trumpos pastraipos, numeruoti žingsniai. Galima **paryškinti** ir `KOMANDA`. "
         "Be lentelių ir antraščių. Įprastai iki 150 žodžių."),
        ("Mokymosi kelias (temos eilės tvarka; Brėžly jų nerodo kaip pamokų - tai tavo planas):\n" + _kelias_tekstas()),
        ("Standartų atmintinė:\n" + _atmintine()) if _atmintine() else "",
        REZIMU_INSTRUKCIJOS.get(rezimas, REZIMU_INSTRUKCIJOS["mokytis"]),
    ] if x)


def konteksto_tekstas(kontekstas):
    """Brėžinio santrauka + „Dėstytojo akies“ pastabos -> tekstas, pridedamas prie klausimo."""
    dalys = []
    if kontekstas and kontekstas.get("santrauka"):
        dalys.append("BRĖŽINYS AutoCAD'e:\n" + destytojo_akis.santrauka_tekstu(kontekstas["santrauka"]))
        pastabos = kontekstas.get("pastabos")
        if pastabos is None:
            pastabos = destytojo_akis.patikrinti(kontekstas["santrauka"])
        if pastabos:
            dalys.append("„DĖSTYTOJO AKIES“ PASTABOS:\n" + "\n".join(
                f"- [{p['lygis']}] {p['tekstas']}" + (f" Kaip: {p['kaip']}" if p.get("kaip") else "") for p in pastabos))
    elif kontekstas is not None:
        dalys.append("AutoCAD neprijungtas arba brėžinys neatidarytas - brėžinio nematai.")
    return "\n\n".join(dalys)


# ------------------------------------------------------------------ pokalbis
def isvalyti():
    with _UZRAKTAS:
        POKALBIS["zinutes"] = []
        POKALBIS["uzduotis"] = None


def _priedas(p):
    if not p:
        return None
    tipas = str(p.get("tipas") or "").lower()
    duom = str(p.get("duomenys") or "")
    if "," in duom[:80] and duom.startswith("data:"):
        duom = duom.split(",", 1)[1]
    if tipas not in PRIEDU_TIPAI:
        raise AI.AIKlaida("priedas", tr("Galima įkelti PDF, PNG, JPG arba WEBP.", "You can upload PDF, PNG, JPG or WEBP."))
    if len(duom) * 3 // 4 > MAKS_PRIEDAS:
        raise AI.AIKlaida("priedas", tr("Failas per didelis (daugiausia 10 MB).", "The file is too large (10 MB max)."))
    return {"tipas": tipas, "duomenys": duom, "vardas": str(p.get("vardas") or "")[:120]}


def klausti(aplankas, tekstas, rezimas=None, kontekstas=None, priedas=None, kalba="lt"):
    """Vienas klausimas korepetitoriui. Grąžina atsakymo tekstą arba kelia AI.AIKlaida."""
    n = nustatymai(aplankas)
    rezimas = rezimas if rezimas in REZIMAI else n["rezimas"]
    tekstas = (tekstas or "").strip()[:4000]
    p = _priedas(priedas)
    if not tekstas and not p:
        raise AI.AIKlaida("turinys", tr("Parašyk klausimą arba pridėk užduotį.", "Type a question or attach a task."))
    if p and not tekstas:
        tekstas = tr("Čia mano užduotis. Išskaidyk ją į žingsnius: kokio formato lapas, kokie vaizdai ir masteliai, nuo ko pradėti.",
                     "Here is my task. Break it into steps: sheet size, which views and scales, where to start.")
    kont = konteksto_tekstas(kontekstas)
    klausimas = (kont + "\n\nKLAUSIMAS:\n" + tekstas) if kont else tekstas
    with _UZRAKTAS:
        if p:
            POKALBIS["uzduotis"] = p
        uzd = POKALBIS["uzduotis"]
        istorija = list(POKALBIS["zinutes"][-MAKS_ISTORIJA:])
    zinutes = [{"role": z["role"], "tekstas": z["tekstas"]} for z in istorija]
    nauja = {"role": "user", "tekstas": klausimas, "priedai": []}
    if uzd:     # paskutinė įkelta užduotis siunčiama kartu su kiekvienu klausimu, kol pokalbis neišvalytas
        nauja["priedai"] = [{"tipas": uzd["tipas"], "duomenys": uzd["duomenys"]}]
        if not p:
            nauja["tekstas"] = f"(Užduoties failas: {uzd['vardas'] or 'užduotis'})\n" + nauja["tekstas"]
    zinutes.append(nauja)
    pradzia = time.time()
    atsakymas = AI.klausti(n["tiekejas"], n["raktai"].get(n["tiekejas"], ""), sistema(rezimas, kalba), zinutes,
                           modelis=n["modelis"] or None)
    with _UZRAKTAS:         # į istoriją - be ilgo konteksto, kad pokalbis neaugtų
        POKALBIS["zinutes"].append({"role": "user", "tekstas": tekstas})
        POKALBIS["zinutes"].append({"role": "assistant", "tekstas": atsakymas})
        POKALBIS["zinutes"] = POKALBIS["zinutes"][-MAKS_ISTORIJA:]
    return {"atsakymas": atsakymas, "rezimas": rezimas, "tiekejas": n["tiekejas"],
            "sekundes": round(time.time() - pradzia, 1), "uzduotis": (uzd or {}).get("vardas", "") if uzd else ""}
