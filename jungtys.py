"""
Monge: SOLIDWORKS ir Inventor modelio skaitymas (COM) ir „Dėstytojo akis“ jiems.

santrauka(programa) -> žodynas (žr. _tuscia) arba None, jei programa atidaryta be failo; kelia Klaida, jei neprijungta.
tekstu(s)           -> tekstas AI korepetitoriui.
patikrinti(s)       -> [{"lygis": "klaida"|"ispejimas"|"patarimas"|"gerai", "tekstas", "kaip"}]

Visi COM kvietimai apgaubti: jei kurios nors savybės ta programos versija neturi, ji tiesiog praleidžiama.
Revit ir Fusion modelio kol kas neskaitomi - juos Monge mato per ekrano nuotrauką (programos.py).
"""

from vertimas import tr

SKAITOMOS = ("solidworks", "inventor")
MAKS_ELEMENTU = 60

# SOLIDWORKS: ModelDoc2.GetType, Sketch.GetConstrainedStatus (swConstrainedStatus_e)
SW_TIPAI = {1: "dalis", 2: "surinkimas", 3: "brezinys"}
SW_ESKIZAS = {2: "neapibreztas", 3: "pilnai", 4: "perapibreztas", 5: "klaida", 6: "klaida"}
SW_VIENETAI = {0: "mm", 1: "cm", 2: "m", 3: "in", 4: "ft"}
SW_ESKIZU_TIPAI = ("ProfileFeature", "3DProfileFeature")
SW_PRALEISTI = {"OriginProfileFeature", "RefPlane", "DetailCabinet", "MaterialFolder", "MateGroup", "Reference",
                "HistoryFolder", "SensorFolder", "DocsFolder", "CommentsFolder", "FavoriteFolder", "SelectionSetFolder",
                "EqnFolder", "InkMarkupFolder", "SolidBodyFolder", "SurfaceBodyFolder", "EnvFolder", "LiveSectionFolder"}
# Inventor: DocumentType, ConstraintStatusEnum, HealthStatusEnum
INV_TIPAI = {12290: "dalis", 12291: "surinkimas", 12292: "brezinys"}
INV_ESKIZAS = {51713: "pilnai", 51714: "neapibreztas", 51715: "perapibreztas"}
INV_GERA = 11778
INV_SUSTABDYTA = 11784
INV_KLAIDOS = {11780, 11781, 11783, 11786, 11789}
FORMATAI = {"A4": (210, 297), "A3": (297, 420), "A2": (420, 594), "A1": (594, 841), "A0": (841, 1189)}


class Klaida(Exception):
    pass


# ------------------------------------------------------------------ saugūs COM kvietimai
def _sav(obj, vardas, numatyta=None):
    """Savybė (property) arba numatyta reikšmė."""
    try:
        v = getattr(obj, vardas)
    except Exception:
        return numatyta
    return numatyta if v is None else v


def _met(obj, vardas, *args, numatyta=None):
    """Metodas. pywin32 be tipų informacijos kartais metodą be argumentų jau iškviečia - tada grąžinam reikšmę."""
    try:
        v = getattr(obj, vardas)
        if callable(v) and not hasattr(v, "_oleobj_"):
            v = v(*args)
    except Exception:
        return numatyta
    return numatyta if v is None else v


def _kolekcija(obj):
    """COM kolekcija (Count + Item(1..n)) arba Python sąrašas -> sąrašas."""
    if obj is None:
        return []
    if isinstance(obj, (list, tuple)):
        return list(obj)
    n = _sav(obj, "Count", 0) or 0
    rez = []
    for i in range(1, min(int(n), 400) + 1):
        el = _met(obj, "Item", i)
        if el is not None:
            rez.append(el)
    return rez


def formatas(plotis_mm, aukstis_mm):
    """Lapo matmenys -> „A3“ ar pan., kitaip „W×H mm“."""
    try:
        a, b = sorted((float(plotis_mm), float(aukstis_mm)))
    except (TypeError, ValueError):
        return ""
    for v, (x, y) in FORMATAI.items():
        if abs(a - x) <= 3 and abs(b - y) <= 3:
            return v
    return f"{round(b)}×{round(a)} mm"


def _tuscia(programa):
    return {"programa": programa, "failas": "", "kelias": "", "tipas": "", "issaugotas": False, "vienetai": "",
            "eskizai": [], "elementai": [], "medziaga": "", "mase_kg": None, "turis_cm3": None, "parametrai": [],
            "detales": None, "rysiai": None, "rysiu_klaidos": [], "lapai": [], "standartas": "", "sutrumpinta": False}


# ------------------------------------------------------------------ SOLIDWORKS
def _sw_elementai(doc, s):
    f = _met(doc, "FirstFeature")
    n = 0
    while f is not None and n < 400:
        n += 1
        tipas = str(_met(f, "GetTypeName2", numatyta="") or _met(f, "GetTypeName", numatyta=""))
        vardas = str(_sav(f, "Name", ""))
        if tipas in SW_ESKIZU_TIPAI:
            sk = _met(f, "GetSpecificFeature2")
            st = _met(sk, "GetConstrainedStatus", numatyta=0) if sk is not None else 0
            s["eskizai"].append({"vardas": vardas, "busena": SW_ESKIZAS.get(int(st or 0), "nezinoma")})
        elif tipas == "MateGroup":
            rysiai, klaidos = 0, []
            sub = _met(f, "GetFirstSubFeature")
            while sub is not None and rysiai < 400:
                rysiai += 1
                if _met(sub, "GetErrorCode", numatyta=0):
                    klaidos.append(str(_sav(sub, "Name", "")))
                sub = _met(sub, "GetNextSubFeature")
            s["rysiai"], s["rysiu_klaidos"] = rysiai, klaidos
        elif tipas and tipas not in SW_PRALEISTI and not tipas.endswith("Folder"):
            if len(s["elementai"]) < MAKS_ELEMENTU:
                s["elementai"].append({"vardas": vardas, "tipas": tipas,
                                       "klaida": bool(_met(f, "GetErrorCode", numatyta=0)),
                                       "isjungtas": bool(_met(f, "IsSuppressed", numatyta=False))})
            else:
                s["sutrumpinta"] = True
        f = _met(f, "GetNextFeature")


def _sw_brezinys(doc, s):
    vardai = list(_met(doc, "GetSheetNames", numatyta=()) or ())
    vaizdai = {}
    for grupe in list(_met(doc, "GetViews", numatyta=()) or ()):
        grupe = list(grupe or ())
        if not grupe:
            continue
        lapas = str(_sav(grupe[0], "Name", ""))
        matmenys = 0
        for v in grupe[1:]:
            matmenys += int(_met(v, "GetDimensionCount4", numatyta=None) or _met(v, "GetDimensionCount", numatyta=0) or 0)
        vaizdai[lapas] = (len(grupe) - 1, matmenys)
    for vardas in vardai[:12]:
        lap = _met(doc, "Sheet", vardas)
        sav = list(_met(lap, "GetProperties2", numatyta=()) or ()) if lap is not None else []
        pirmo = None
        if len(sav) >= 5:
            pirmo = bool(sav[4])
        plotis = sav[5] * 1000 if len(sav) >= 7 and sav[5] else None
        aukstis = sav[6] * 1000 if len(sav) >= 7 and sav[6] else None
        sablonas = str(_met(lap, "GetTemplateName", numatyta="") or "") if lap is not None else ""
        kiek_v, kiek_m = vaizdai.get(vardas, (None, None))
        s["lapai"].append({"vardas": vardas, "formatas": formatas(plotis, aukstis) if plotis and aukstis else "",
                           "pirmo_kampo": pirmo, "vaizdai": kiek_v, "matmenys": kiek_m,
                           "kampinis": bool(sablonas) if lap is not None else None,
                           "mastelis": f"{round(sav[2])}:{round(sav[3])}" if len(sav) >= 4 and sav[2] and sav[3] else ""})


def solidworks(app):
    doc = _sav(app, "ActiveDoc")
    if doc is None:
        return None
    s = _tuscia("solidworks")
    s["failas"] = str(_met(doc, "GetTitle", numatyta="") or "")
    s["kelias"] = str(_met(doc, "GetPathName", numatyta="") or "")
    s["issaugotas"] = bool(s["kelias"])
    s["tipas"] = SW_TIPAI.get(int(_met(doc, "GetType", numatyta=0) or 0), "")
    vnt = _met(doc, "GetUnits", numatyta=None)
    if vnt:
        s["vienetai"] = SW_VIENETAI.get(int(list(vnt)[0]), "")
    if s["tipas"] == "brezinys":
        _sw_brezinys(doc, s)
        return s
    _sw_elementai(doc, s)
    if s["tipas"] == "dalis":
        mat = str(_sav(doc, "MaterialIdName", "") or "")
        s["medziaga"] = mat.split("|")[1] if mat.count("|") >= 1 else mat
    if s["tipas"] == "surinkimas":
        s["detales"] = _met(doc, "GetComponentCount", True, numatyta=None)
    ext = _sav(doc, "Extension")
    mp = _met(ext, "CreateMassProperty") if ext is not None else None
    if mp is not None:
        m, v = _sav(mp, "Mass"), _sav(mp, "Volume")
        s["mase_kg"] = round(float(m), 4) if m else None
        s["turis_cm3"] = round(float(v) * 1e6, 2) if v else None
    return s


# ------------------------------------------------------------------ Inventor
def _inv_dalis(cd, s):
    for sk in _kolekcija(_sav(cd, "Sketches")):
        s["eskizai"].append({"vardas": str(_sav(sk, "Name", "")),
                             "busena": INV_ESKIZAS.get(int(_sav(sk, "ConstraintStatus", 0) or 0), "nezinoma")})
    for f in _kolekcija(_sav(cd, "Features")):
        if len(s["elementai"]) >= MAKS_ELEMENTU:
            s["sutrumpinta"] = True
            break
        sveikata = int(_sav(f, "HealthStatus", INV_GERA) or INV_GERA)
        s["elementai"].append({"vardas": str(_sav(f, "Name", "")), "tipas": "",
                               "klaida": sveikata in INV_KLAIDOS,
                               "isjungtas": bool(_sav(f, "Suppressed", False)) or sveikata == INV_SUSTABDYTA})
    par = _sav(_sav(cd, "Parameters"), "UserParameters")
    for p in _kolekcija(par)[:20]:
        s["parametrai"].append({"vardas": str(_sav(p, "Name", "")), "israiska": str(_sav(p, "Expression", ""))})
    mp = _sav(cd, "MassProperties")
    if mp is not None:
        m, v = _sav(mp, "Mass"), _sav(mp, "Volume")
        s["mase_kg"] = round(float(m), 4) if m else None
        s["turis_cm3"] = round(float(v), 2) if v else None          # Inventor vidiniai vienetai - cm


def _inv_brezinys(doc, s):
    s["standartas"] = str(_sav(_sav(_sav(doc, "StylesManager"), "ActiveStandardStyle"), "Name", "") or "")
    for lap in _kolekcija(_sav(doc, "Sheets"))[:12]:
        w, h = _sav(lap, "Width"), _sav(lap, "Height")                 # cm
        s["lapai"].append({"vardas": str(_sav(lap, "Name", "")),
                           "formatas": formatas(w * 10, h * 10) if w and h else "",
                           "pirmo_kampo": None,
                           "vaizdai": int(_sav(_sav(lap, "DrawingViews"), "Count", 0) or 0),
                           "matmenys": int(_sav(_sav(lap, "DrawingDimensions"), "Count", 0) or 0),
                           "kampinis": _sav(lap, "TitleBlock") is not None, "mastelis": ""})


def inventor(app):
    doc = _sav(app, "ActiveDocument")
    if doc is None:
        return None
    s = _tuscia("inventor")
    s["failas"] = str(_sav(doc, "DisplayName", "") or "")
    s["kelias"] = str(_sav(doc, "FullFileName", "") or "")
    s["issaugotas"] = bool(s["kelias"])
    s["tipas"] = INV_TIPAI.get(int(_sav(doc, "DocumentType", 0) or 0), "")
    if s["tipas"] == "brezinys":
        _inv_brezinys(doc, s)
        return s
    cd = _sav(doc, "ComponentDefinition")
    if s["tipas"] == "dalis" and cd is not None:
        _inv_dalis(cd, s)
        mat = _sav(doc, "ActiveMaterial")
        s["medziaga"] = str(_sav(mat, "DisplayName", "") or _sav(_sav(cd, "Material"), "Name", "") or "")
    elif s["tipas"] == "surinkimas" and cd is not None:
        s["detales"] = int(_sav(_sav(cd, "Occurrences"), "Count", 0) or 0)
        rysiai = _kolekcija(_sav(cd, "Constraints")) + _kolekcija(_sav(cd, "Joints"))
        s["rysiai"] = len(rysiai)
        s["rysiu_klaidos"] = [str(_sav(r, "Name", "")) for r in rysiai
                              if int(_sav(r, "HealthStatus", INV_GERA) or INV_GERA) in INV_KLAIDOS][:20]
        mp = _sav(cd, "MassProperties")
        if mp is not None and _sav(mp, "Mass"):
            s["mase_kg"] = round(float(_sav(mp, "Mass")), 4)
    return s


# ------------------------------------------------------------------ prisijungimas
COM_VARDAI = {"solidworks": "SldWorks.Application", "inventor": "Inventor.Application"}
SKAITYTOJAI = {"solidworks": solidworks, "inventor": inventor}


def santrauka(programa):
    """Atidaryto failo santrauka. Kviečiama atskiroje gijoje (CoInitialize)."""
    if programa not in SKAITOMOS:
        raise Klaida(tr("Šios programos modelio Monge dar neskaito.", "Monge can't read this program's model yet."))
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        raise Klaida(tr("Veikia tik Windows.", "Windows only."))
    pythoncom.CoInitialize()
    try:
        try:
            app = win32com.client.GetActiveObject(COM_VARDAI[programa])
        except Exception:
            vardas = {"solidworks": "SOLIDWORKS", "inventor": "Inventor"}[programa]
            raise Klaida(tr(f"{vardas} neatidarytas arba dar kraunasi.", f"{vardas} is not open or is still loading."))
        return SKAITYTOJAI[programa](app)
    finally:
        pythoncom.CoUninitialize()


# ------------------------------------------------------------------ tekstas AI
_ESK_LT = {"pilnai": "pilnai apibrėžtas", "neapibreztas": "ne iki galo apibrėžtas", "perapibreztas": "perapibrėžtas",
           "klaida": "su klaida", "nezinoma": "būsena nežinoma"}
_TIPAS_LT = {"dalis": "dalis", "surinkimas": "surinkimas", "brezinys": "brėžinys"}


def tekstu(s):
    vardas = {"solidworks": "SOLIDWORKS", "inventor": "Inventor"}.get(s.get("programa"), "")
    eil = [f"Failas: {s.get('failas') or '?'} ({_TIPAS_LT.get(s.get('tipas'), s.get('tipas') or '?')}), "
           f"išsaugotas: {'taip' if s.get('issaugotas') else 'ne'}" + (f", vienetai: {s['vienetai']}" if s.get("vienetai") else "")]
    if s.get("eskizai"):
        eil.append("Eskizai: " + "; ".join(f"{e['vardas']} - {_ESK_LT.get(e['busena'], e['busena'])}" for e in s["eskizai"][:30]))
    if s.get("elementai"):
        eil.append("Elementai (eilės tvarka): " + ", ".join(
            e["vardas"] + (" [KLAIDA]" if e.get("klaida") else "") + (" [išjungtas]" if e.get("isjungtas") else "")
            for e in s["elementai"]) + (" ..." if s.get("sutrumpinta") else ""))
    if s.get("tipas") == "dalis":
        eil.append(f"Medžiaga: {s.get('medziaga') or 'nepriskirta'}")
    if s.get("mase_kg") is not None:
        eil.append(f"Masė: {s['mase_kg']} kg" + (f", tūris: {s['turis_cm3']} cm³" if s.get("turis_cm3") is not None else ""))
    if s.get("parametrai"):
        eil.append("Naudotojo parametrai: " + ", ".join(f"{p['vardas']} = {p['israiska']}" for p in s["parametrai"]))
    if s.get("detales") is not None:
        eil.append(f"Detalių surinkime: {s['detales']}, ryšių (mates/constraints): {s.get('rysiai') if s.get('rysiai') is not None else '?'}"
                   + (f", su klaidomis: {', '.join(s['rysiu_klaidos'])}" if s.get("rysiu_klaidos") else ""))
    if s.get("standartas"):
        eil.append(f"Brėžinio standartas: {s['standartas']}")
    for L in s.get("lapai") or []:
        dal = [L["formatas"] or "formatas ?"]
        if L.get("mastelis"):
            dal.append(f"mastelis {L['mastelis']}")
        if L.get("pirmo_kampo") is not None:
            dal.append("pirmo kampo projekcija" if L["pirmo_kampo"] else "TREČIO kampo projekcija")
        if L.get("vaizdai") is not None:
            dal.append(f"vaizdų {L['vaizdai']}")
        if L.get("matmenys") is not None:
            dal.append(f"matmenų {L['matmenys']}")
        if L.get("kampinis") is not None:
            dal.append("kampinis įrašas " + ("yra" if L["kampinis"] else "NĖRA"))
        eil.append(f"Lapas {L['vardas']}: " + ", ".join(dal))
    return f"{vardas} " + "\n".join(eil)


# ------------------------------------------------------------------ „Dėstytojo akis“
def _p(lygis, tekstas, kaip=""):
    return {"lygis": lygis, "tekstas": tekstas, "kaip": kaip}


def patikrinti(s):
    sw = s.get("programa") == "solidworks"
    P = []
    if not s.get("issaugotas"):
        P.append(_p("ispejimas", tr("Failas dar neišsaugotas.", "The file is not saved yet."),
                    tr("Išsaugok į savo darbų aplanką (Ctrl+S) - kitaip brėžinys negalės nuo jo atsinaujinti.",
                       "Save it to your work folder (Ctrl+S) - otherwise the drawing can't update from it.")))
    if sw and s.get("vienetai") and s["vienetai"] != "mm":
        P.append(_p("ispejimas", tr(f"Vienetai - {s['vienetai']}, ne milimetrai.", f"Units are {s['vienetai']}, not millimetres."),
                    tr("Tools → Options → Document Properties → Units → MMGS.", "Tools → Options → Document Properties → Units → MMGS.")))
    for e in s.get("eskizai") or []:
        if e["busena"] == "neapibreztas":
            P.append(_p("ispejimas", tr(f"Eskizas „{e['vardas']}“ ne iki galo apibrėžtas.", f"Sketch \"{e['vardas']}\" is under-defined."),
                        tr("Pridėk matmenis (Smart Dimension) ir sąryšius, kol visos linijos taps juodos.",
                           "Add dimensions (Smart Dimension) and relations until all lines turn black.") if sw else
                        tr("Pridėk matmenis ir apribojimus, kol būsenos juostoje bus „Fully Constrained“.",
                           "Add dimensions and constraints until the status bar says \"Fully Constrained\".")))
        elif e["busena"] in ("perapibreztas", "klaida"):
            P.append(_p("klaida", tr(f"Eskizas „{e['vardas']}“ perapibrėžtas arba su klaida.", f"Sketch \"{e['vardas']}\" is over-defined or has an error."),
                        tr("Atidaryk eskizą ir ištrink pasikartojantį matmenį ar sąryšį (jis paryškintas raudonai ar geltonai).",
                           "Open the sketch and delete the duplicate dimension or relation (highlighted red or yellow).")))
    for e in s.get("elementai") or []:
        if e.get("klaida"):
            P.append(_p("klaida", tr(f"Elementas „{e['vardas']}“ su klaida.", f"Feature \"{e['vardas']}\" has an error."),
                        tr("Atidaryk jį (Edit Feature) ir pataisyk - dažniausiai dingo nuoroda į briauną, paviršių ar plokštumą.",
                           "Open it (Edit Feature) and fix it - usually a reference to an edge, face or plane was lost.")))
        elif e.get("isjungtas"):
            P.append(_p("patarimas", tr(f"Elementas „{e['vardas']}“ išjungtas (suppressed).", f"Feature \"{e['vardas']}\" is suppressed."),
                        tr("Jei jo reikia modelyje - Unsuppress.", "If the model needs it - Unsuppress.")))
    if s.get("tipas") == "dalis":
        if not [e for e in s.get("elementai") or [] if not e.get("isjungtas")]:
            P.append(_p("ispejimas", tr("Modelyje dar nėra tūrinio elemento.", "The model has no solid feature yet."),
                        tr("Iš eskizo padaryk tūrį: Extruded Boss/Base.", "Make a solid from the sketch: Extruded Boss/Base.") if sw else
                        tr("Iš eskizo padaryk tūrį: Extrude.", "Make a solid from the sketch: Extrude.")))
        if not s.get("medziaga"):
            P.append(_p("ispejimas", tr("Nepriskirta medžiaga.", "No material assigned."),
                        tr("Medžiaga reikalinga kampiniam įrašui ir masei: FeatureManager medyje Material → Edit Material.",
                           "The title block and mass need it: FeatureManager tree → Material → Edit Material.") if sw else
                        tr("Medžiaga reikalinga kampiniam įrašui ir masei: iProperties → Physical → Material.",
                           "The title block and mass need it: iProperties → Physical → Material.")))
    if s.get("tipas") == "surinkimas":
        if s.get("rysiu_klaidos"):
            P.append(_p("klaida", tr(f"Ryšiai su klaidomis: {', '.join(s['rysiu_klaidos'][:5])}.", f"Mates with errors: {', '.join(s['rysiu_klaidos'][:5])}."),
                        tr("Atidaryk ryšį ir parink kitą paviršių ar briauną, arba ištrink pasikartojantį ryšį.",
                           "Edit the mate and pick another face or edge, or delete the duplicate mate.")))
        if (s.get("detales") or 0) > 1 and s.get("rysiai") == 0:
            P.append(_p("ispejimas", tr("Detalės nesurištos tarpusavyje.", "The parts are not mated to each other."),
                        tr("Pridėk ryšius: Mate (Coincident, Concentric).", "Add mates: Mate (Coincident, Concentric).") if sw else
                        tr("Pridėk ryšius: Constrain arba Joint.", "Add relationships: Constrain or Joint.")))
    if s.get("tipas") == "brezinys":
        lapai = s.get("lapai") or []
        if s.get("standartas") and "iso" not in s["standartas"].lower():
            P.append(_p("ispejimas", tr(f"Brėžinio standartas „{s['standartas']}“, ne ISO.", f"The drawing standard is \"{s['standartas']}\", not ISO."),
                        tr("Manage → Styles Editor → Standard: pasirink ISO arba naudok ISO šabloną.",
                           "Manage → Styles Editor → Standard: choose ISO or use an ISO template.")))
        for L in lapai:
            if L.get("vaizdai") == 0:
                P.append(_p("klaida", tr(f"Lape „{L['vardas']}“ nėra vaizdų.", f"Sheet \"{L['vardas']}\" has no views."),
                            tr("Įdėk vaizdus iš modelio: Model View ir Projected View.", "Insert views from the model: Model View and Projected View.") if sw else
                            tr("Įdėk vaizdus iš modelio: Base View ir Projected View.", "Insert views from the model: Base View and Projected View.")))
            if L.get("pirmo_kampo") is False:
                P.append(_p("klaida", tr(f"Lape „{L['vardas']}“ trečio kampo projekcija.", f"Sheet \"{L['vardas']}\" uses third-angle projection."),
                            tr("Pagal ISO (Lietuvoje) - pirmo kampo: Sheet Properties → Type of projection → First angle.",
                               "ISO needs first angle: Sheet Properties → Type of projection → First angle.")))
            if L.get("kampinis") is False:
                P.append(_p("klaida", tr(f"Lape „{L['vardas']}“ nėra kampinio įrašo.", f"Sheet \"{L['vardas']}\" has no title block."),
                            tr("Sheet Properties → Sheet Format: pasirink formatą su kampiniu įrašu.",
                               "Sheet Properties → Sheet Format: choose a format with a title block.") if sw else
                            tr("Drawing Resources → Title Blocks: įdėk kampinį įrašą į lapą.",
                               "Drawing Resources → Title Blocks: insert a title block on the sheet.")))
        if lapai and all(L.get("matmenys") == 0 for L in lapai) and any(L.get("vaizdai") for L in lapai):
            P.append(_p("ispejimas", tr("Brėžinyje nėra matmenų.", "The drawing has no dimensions."),
                        tr("Model Items (perkelti iš modelio) arba Smart Dimension.", "Model Items (from the model) or Smart Dimension.") if sw else
                        tr("Retrieve Dimensions (iš modelio) arba Dimension.", "Retrieve Dimensions (from the model) or Dimension.")))
    eile = {"klaida": 0, "ispejimas": 1, "patarimas": 2, "gerai": 3}
    P.sort(key=lambda p: eile.get(p["lygis"], 9))
    if not [p for p in P if p["lygis"] in ("klaida", "ispejimas")]:
        P.append(_p("gerai", tr("Klaidų nerasta.", "No problems found."),
                    tr("Monge patikrino eskizus, elementus ir lapus - tai ne visa patikra, tad peržiūrėk ir su užduotimi.",
                       "Monge checked sketches, features and sheets - not a full review, so compare with the task too.")))
    return P


def imituota(programa="solidworks"):
    """Kūrėjo imitacijai (be Windows): dalis su neapibrėžtu eskizu ir be medžiagos."""
    s = _tuscia(programa)
    s.update(failas="Plokstele.SLDPRT" if programa == "solidworks" else "Plokstele.ipt", issaugotas=True, tipas="dalis",
             vienetai="mm" if programa == "solidworks" else "",
             eskizai=[{"vardas": "Sketch1", "busena": "pilnai"}, {"vardas": "Sketch2", "busena": "neapibreztas"}],
             elementai=[{"vardas": "Boss-Extrude1", "tipas": "Extrusion", "klaida": False, "isjungtas": False},
                        {"vardas": "Cut-Extrude1", "tipas": "Cut", "klaida": False, "isjungtas": False},
                        {"vardas": "Fillet1", "tipas": "Fillet", "klaida": False, "isjungtas": False}],
             mase_kg=0.3046, turis_cm3=38.83)
    return s
