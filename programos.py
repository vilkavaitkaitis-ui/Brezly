"""
Monge: inžinerinės programos, kurių mokoma, jų langai, ekrano nuotrauka ir žymės ekrane.

PROGRAMOS - vienintelis sąrašas: pavadinimas, procesai, ar Monge moka perskaityti modelį (tikrinimas),
mokymosi kelias (temos), taisyklės AI instrukcijai ir užduoties pavyzdys. Nauja programa pridedama tik čia.

„Mato ekraną“: Monge nufotografuoja tik programos langą (ne visą ekraną), sumažina iki 1600 px ir siunčia
AI kartu su klausimu. AI atsakyme gali pažymėti vietas „[[rodyk y=… x=… | pavadinimas]]“ (skalė 0–1000):
Monge jas rodo paveikslėlyje ir pačiame ekrane - žiedu ties mygtuku (langas, pro kurį galima spausti).
Windows dalys (win32gui, PIL) importuojamos funkcijose, kad modulį būtų galima testuoti bet kur.
"""

import base64
import io
import os
import re
import threading
import time

from vertimas import tr

# ------------------------------------------------------------------ programos
PROGRAMOS = {
    "autocad": {
        "pavadinimas": "AutoCAD", "procesai": ("acad.exe",), "tikrinimas": True, "failas": "brėžinys",
        "temos": [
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
        ],
        "taisykles": "AutoCAD komandas rašyk angliškai didžiosiomis (pvz. VIEWSECTION, DIMLINEAR).",
        "pavyzdys": "„Nubraižyk 80×50 stačiakampį, kampuose R10“",
    },
    "solidworks": {
        "pavadinimas": "SOLIDWORKS", "procesai": ("sldworks.exe",), "tikrinimas": True, "failas": "modelis",
        "temos": [
            ("pradzia", "Pirmi žingsniai", "sąsaja (FeatureManager medis, CommandManager), nauja dalis (Part), vienetai MMGS, pelė: sukti, stumti, didinti, išsaugojimas .SLDPRT"),
            ("eskizai", "Eskizai", "Sketch plokštumoje, Line, Rectangle, Circle, Smart Dimension, sąryšiai (Horizontal, Coincident, Tangent), pilnai apibrėžtas eskizas - juodos linijos"),
            ("elementai", "Tūriniai elementai", "Extruded Boss/Base, Extruded Cut, Revolved Boss/Base, Fillet, Chamfer, Hole Wizard"),
            ("masyvai", "Masyvai ir veidrodis", "Linear Pattern, Circular Pattern, Mirror, dizaino intencija (matmenys nuo kilmės taško ir plokštumų)"),
            ("sudetingi", "Sudėtingesni elementai", "Shell, Rib, Draft, Sweep, Loft, Reference Geometry (Plane, Axis)"),
            ("medziaga", "Medžiaga ir savybės", "Edit Material, Mass Properties, Custom Properties (pavadinimas, autorius, medžiaga brėžiniui)"),
            ("surinkimas", "Surinkimas", "Assembly, Insert Components, Mate (Coincident, Concentric, Distance), Interference Detection, Exploded View"),
            ("brezinys", "Brėžinys iš modelio", "Drawing, Document Properties - Drafting Standard ISO, pirmo kampo projekcija, Model View, Projected View, Section View, Detail View, Model Items, Center Mark, Centerline"),
            ("pdf", "Lapas ir PDF", "Sheet Format su kampiniu įrašu, Sheet Properties (formatas, mastelis), Save As PDF"),
        ],
        "taisykles": ("SOLIDWORKS komandas ir elementus vadink taip, kaip jie vadinasi angliškoje sąsajoje (pvz. Extruded Boss/Base, "
                      "Smart Dimension), o paaiškinimą rašyk lietuviškai. Mokyk dizaino intencijos: eskizas turi būti pilnai apibrėžtas "
                      "(visos linijos juodos), matmenys - nuo kilmės taško ir plokštumų. Brėžiniams - Drafting Standard ISO ir pirmo kampo projekcija."),
        "pavyzdys": "„Išspausk 80×50×10 plokštelę, kampuose R10, centre Ø20 kiaurymė“",
    },
    "inventor": {
        "pavadinimas": "Inventor", "procesai": ("inventor.exe",), "tikrinimas": True, "failas": "modelis",
        "temos": [
            ("pradzia", "Pirmi žingsniai", "sąsaja (Browser, Ribbon, ViewCube), projektas (.ipj), nauja dalis Standard (mm).ipt, išsaugojimas"),
            ("eskizai", "Eskizai", "Start 2D Sketch, Line, Rectangle, Circle, Dimension, Constraints, Project Geometry, „Fully Constrained“ būsenos juostoje"),
            ("elementai", "Tūriniai elementai", "Extrude, Revolve, Hole, Fillet, Chamfer, Shell"),
            ("masyvai", "Masyvai ir veidrodis", "Rectangular Pattern, Circular Pattern, Mirror, darbo plokštumos (Work Plane)"),
            ("parametrai", "Parametrai ir savybės", "Parameters (fx), iProperties: Material, Mass, pavadinimas ir autorius"),
            ("surinkimas", "Surinkimas", "Assembly .iam, Place, Constrain (Mate, Flush, Insert), Joint, laisvės laipsniai"),
            ("brezinys", "Brėžinys iš modelio", "Drawing (.idw), ISO standartas, pirmo kampo projekcija, Base View, Projected View, Section View, Detail View, Retrieve Dimensions, Centerline"),
            ("pdf", "Lapas ir PDF", "Title Block su kampiniu įrašu, lapo formatas (Edit Sheet), Export - PDF"),
        ],
        "taisykles": ("Inventor komandas vadink taip, kaip jos vadinasi angliškoje sąsajoje (pvz. Extrude, Project Geometry, Retrieve Dimensions), "
                      "o paaiškinimą rašyk lietuviškai. Eskizas turi būti „Fully Constrained“ (būsenos juostoje). Mokyk naudotis parametrais (fx). "
                      "Brėžiniams - ISO standartas ir pirmo kampo projekcija."),
        "pavyzdys": "„Išspausk 80×50×10 plokštelę, kampuose R10, centre Ø20 kiaurymė“",
    },
    "revit": {
        "pavadinimas": "Revit", "procesai": ("revit.exe",), "tikrinimas": False, "failas": "projektas",
        "temos": [
            ("pradzia", "Pirmi žingsniai", "sąsaja (Project Browser, Properties), naujas projektas iš architektūrinio metrinio šablono, lygiai (Levels) ir ašys (Grids)"),
            ("sienos", "Sienos", "Wall: tipai, Location Line, aukštis iki lygio, sujungimai, Edit Type"),
            ("angos", "Durys ir langai", "Door, Window, šeimos (Families) ir tipai, Load Family"),
            ("grindys", "Grindys, lubos, stogas", "Floor, Ceiling, Roof by Footprint, šlaitas"),
            ("laiptai", "Laiptai ir turėklai", "Stair, Railing, laiptų skaičiavimas"),
            ("patalpos", "Patalpos ir lentelės", "Room, Room Tag, plotai, Schedule"),
            ("vaizdai", "Vaizdai", "planai, pjūviai, fasadai, 3D, View Templates, Visibility/Graphics"),
            ("lapai", "Lapai ir PDF", "Sheet, kampinis įrašas (Title Block), vaizdų dėjimas, matmenys (Aligned), žymos, Export - PDF"),
        ],
        "taisykles": ("Revit komandas vadink taip, kaip jos vadinasi angliškoje sąsajoje (pvz. Wall, Door, Level), o paaiškinimą rašyk lietuviškai. "
                      "Mokyk BIM logikos: elementai yra šeimų (Family) tipai, vaizdai gaunami iš modelio, todėl nebraižyk 2D linijomis to, "
                      "kas turi būti modelyje. Matmenys - milimetrais."),
        "pavyzdys": "„Nubraižyk 6×4 m patalpą 300 mm sienomis ir įdėk 900 mm duris“",
    },
    "fusion": {
        "pavadinimas": "Fusion", "procesai": ("fusion360.exe",), "tikrinimas": False, "failas": "modelis",
        "temos": [
            ("pradzia", "Pirmi žingsniai", "sąsaja (Browser, Timeline, Data Panel), Design darbo sritis, vienetai mm, išsaugojimas"),
            ("eskizai", "Eskizai", "Create Sketch, Line, Rectangle, Circle, Sketch Dimension, Constraints, pilnai apibrėžtas eskizas - juodos linijos"),
            ("elementai", "Tūriniai elementai", "Extrude, Revolve, Hole, Fillet, Chamfer, Shell"),
            ("komponentai", "Komponentai ir laiko juosta", "Bodies ir Components skirtumas, New Component, Timeline redagavimas"),
            ("parametrai", "Parametrai", "Change Parameters, User Parameters, matmenys pagal parametrus"),
            ("masyvai", "Masyvai ir veidrodis", "Rectangular Pattern, Circular Pattern, Mirror"),
            ("surinkimas", "Surinkimas", "Joint, As-built Joint, judesio tikrinimas"),
            ("brezinys", "Brėžinys ir PDF", "Drawing from Design, ISO standartas, pirmo kampo projekcija, Base View, Projected View, Section View, Dimension, kampinis įrašas, Export PDF"),
        ],
        "taisykles": ("Fusion komandas vadink taip, kaip jos vadinasi angliškoje sąsajoje (pvz. Create Sketch, Extrude, Joint), "
                      "o paaiškinimą rašyk lietuviškai. Mokyk dirbti su komponentais, ne vien kūnais, ir laiko juosta (Timeline); "
                      "eskizas turi būti pilnai apibrėžtas. Brėžiniams - ISO standartas ir pirmo kampo projekcija."),
        "pavyzdys": "„Išspausk 80×50×10 plokštelę, kampuose R10, centre Ø20 kiaurymė“",
    },
}
NUMATYTA = "autocad"
KITA = "kita"                     # bet kuri kita programa - Monge ją mato tik per ekrano nuotrauką
MAKS_PLOTIS = 1600
MAKS_ZYMIU = 3


class Klaida(Exception):
    pass


def pavadinimas(programa):
    return PROGRAMOS.get(programa, {}).get("pavadinimas") or tr("programa", "the program")


def is_exe(exe):
    """Proceso vardas („SLDWORKS.exe“) -> programos id arba KITA."""
    exe = re.split(r"[\\/]", str(exe or ""))[-1].lower()
    for pid, p in PROGRAMOS.items():
        if exe in p["procesai"]:
            return pid
    return KITA


def sarasas(veikia=()):
    """Sąsajai: [{id, pavadinimas, tikrinimas, veikia}]"""
    return [{"id": k, "pavadinimas": v["pavadinimas"], "tikrinimas": v["tikrinimas"], "veikia": k in veikia}
            for k, v in PROGRAMOS.items()]


# ------------------------------------------------------------------ AI žymės: [[rodyk y=… x=… | pavadinimas]]
_ZYMES = re.compile(r"\[\[\s*rodyk\b([^\]]*)\]\]", re.I)
_SKAITMUO = "①②③④⑤"


def istraukti_zymes(tekstas):
    """AI atsakymas -> (tekstas be žymių, [{nr, y, x, pavadinimas}]). y ir x - 0..1000 nuotraukoje.
    Žymė tekste pakeičiama numeriu (①), netinkamos ir perteklinės - išmetamos."""
    zymes = []

    def keisti(m):
        vidus = m.group(1)
        y, x = re.search(r"\by\s*[=:]\s*(\d{1,4}(?:\.\d+)?)", vidus, re.I), re.search(r"\bx\s*[=:]\s*(\d{1,4}(?:\.\d+)?)", vidus, re.I)
        if not (y and x) or len(zymes) >= MAKS_ZYMIU:
            return ""
        pav = vidus.split("|", 1)[1].strip().strip("\"'„“”") if "|" in vidus else ""
        zymes.append({"nr": len(zymes) + 1, "y": max(0, min(1000, round(float(y.group(1))))),
                      "x": max(0, min(1000, round(float(x.group(1))))), "pavadinimas": pav[:60]})
        return f"**{_SKAITMUO[len(zymes) - 1]}**"
    svarus = _ZYMES.sub(keisti, tekstas or "")
    svarus = re.sub(r"[ \t]{2,}", " ", svarus)
    svarus = re.sub(r"[ \t]+\n", "\n", svarus)
    svarus = re.sub(r"\n{3,}", "\n\n", svarus).strip()
    return svarus, zymes


def ekrano_taskai(ribos, zymes):
    """Žymės (0..1000 nuotraukoje) -> ekrano taškai pagal lango ribas (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = ribos
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    return [{"nr": z.get("nr", i + 1), "x": x0 + round(z["x"] / 1000 * w), "y": y0 + round(z["y"] / 1000 * h),
             "pavadinimas": str(z.get("pavadinimas") or "")[:60]} for i, z in enumerate(zymes[:MAKS_ZYMIU])]


# ------------------------------------------------------------------ nuotraukos paruošimas (PIL)
def paruosti(img, maks=MAKS_PLOTIS, kokybe=82):
    """PIL paveikslėlis -> (JPEG base64, plotis, aukštis). Ilgiausia kraštinė - iki maks."""
    from PIL import Image
    img = img.convert("RGB")
    w, h = img.size
    k = min(1.0, maks / max(w, h, 1))
    if k < 1:
        img = img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=kokybe)
    return base64.b64encode(buf.getvalue()).decode("ascii"), img.size[0], img.size[1]


def imituota_nuotrauka(programa):
    """Kūrėjo imitacijai ir sąsajos ekrano nuotraukoms (be Windows): pilkas CAD langas su medžiu ir eskizu."""
    from PIL import Image, ImageDraw
    w, h = 1280, 760
    img = Image.new("RGB", (w, h), (236, 238, 241))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 34], fill=(46, 52, 62))
    d.rectangle([0, 34, w, 112], fill=(248, 249, 250))
    for i in range(14):
        d.rounded_rectangle([14 + i * 62, 44, 62 + i * 62, 100], 6, fill=(226, 230, 235), outline=(200, 206, 213))
    d.rectangle([0, 112, 250, h], fill=(250, 250, 251), outline=(210, 214, 219))
    for i, t in enumerate(("Part1", "History", "Front Plane", "Top Plane", "Right Plane", "Origin", "Sketch1", "Boss-Extrude1")):
        d.text((18, 126 + i * 26), t, fill=(40, 44, 52))
    d.rectangle([250, 112, w, h], fill=(214, 222, 232))
    d.rectangle([520, 300, 920, 560], outline=(20, 30, 50), width=3)
    d.ellipse([680, 390, 760, 470], outline=(20, 30, 50), width=3)
    d.text((14, 10), f"{pavadinimas(programa)} - [Part1]", fill=(240, 240, 240))
    return img


# ------------------------------------------------------------------ Windows: langai
_EXE = {}


def _exe(pid):
    if pid in _EXE:
        return _EXE[pid]
    import ctypes
    from ctypes import wintypes
    k = ctypes.windll.kernel32
    vardas = ""
    h = k.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
    if h:
        try:
            buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
            if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                vardas = os.path.basename(buf.value).lower()
        finally:
            k.CloseHandle(h)
    if len(_EXE) > 500:
        _EXE.clear()
    _EXE[pid] = vardas
    return vardas


class _DPI:
    """Šioje gijoje - fiziniai ekrano taškai (kaip PIL ImageGrab), kitur programa lieka kaip buvo."""

    def __enter__(self):
        import ctypes
        self.buvo = None
        try:
            f = ctypes.windll.user32.SetThreadDpiAwarenessContext
            f.restype = ctypes.c_void_p
            f.argtypes = [ctypes.c_void_p]
            self.buvo = f(ctypes.c_void_p(-4))      # PER_MONITOR_AWARE_V2
            self.f = f
        except Exception:
            pass
        return self

    def __exit__(self, *_):
        if self.buvo:
            import ctypes
            try:
                self.f(ctypes.c_void_p(self.buvo))
            except Exception:
                pass


def _ribos(h):
    """Lango ribos be šešėlio (DWM), fiziniais taškais."""
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    try:
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(h), 9, ctypes.byref(r), ctypes.sizeof(r)) == 0:
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    import win32gui
    return tuple(win32gui.GetWindowRect(h))


def _paslepas(h):
    import ctypes
    from ctypes import wintypes
    v = ctypes.c_int(0)
    try:
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(h), 14, ctypes.byref(v), ctypes.sizeof(v))   # DWMWA_CLOAKED
    except Exception:
        return False
    return bool(v.value)


_NE_LANGAI = {"progman", "workerw", "shell_traywnd", "shell_secondarytraywnd", "windows.ui.core.corewindow", "mongeziedas"}


def lango_info(h, savas_pid=None, monge_pavadinimas="Monge"):
    """Tinkamas pagrindinis langas -> {h, pavadinimas, exe, programa}, kitaip None."""
    import win32con
    import win32gui
    import win32process
    try:
        if not h or not win32gui.IsWindow(h) or not win32gui.IsWindowVisible(h) or win32gui.GetWindow(h, win32con.GW_OWNER):
            return None
        if win32gui.GetClassName(h).lower() in _NE_LANGAI or _paslepas(h):
            return None
        if win32gui.GetWindowLong(h, win32con.GWL_EXSTYLE) & win32con.WS_EX_TOOLWINDOW:
            return None
        pavad = win32gui.GetWindowText(h)
        if not pavad or pavad.startswith(monge_pavadinimas):
            return None
        _, pid = win32process.GetWindowThreadProcessId(h)
        if pid == (savas_pid or os.getpid()):
            return None
        exe = _exe(pid)
    except Exception:
        return None
    return {"h": h, "pavadinimas": pavad[:160], "exe": exe, "programa": is_exe(exe)}


def langai(savas_pid=None):
    """Visi tinkami langai z tvarka (viršutinis - pirmas)."""
    import win32gui
    rez = []

    def f(h, _):
        i = lango_info(h, savas_pid)
        if i:
            rez.append(i)
    with _DPI():
        win32gui.EnumWindows(f, None)
    return rez


def veikiancios():
    """Kurių programų langai atidaryti (id rinkinys) ir kuri viršuje."""
    try:
        ls = [l for l in langai() if l["programa"] != KITA]
    except Exception:
        return set(), None
    return {l["programa"] for l in ls}, (ls[0]["programa"] if ls else None)


def rasti_langa(programa=None):
    """Viršutinis tos programos langas; be programos - bet kurios žinomos, o jei nėra - bet koks kitas."""
    ls = langai()
    if programa and programa != KITA:
        return next((l for l in ls if l["programa"] == programa), None)
    return next((l for l in ls if l["programa"] != KITA), None) or (ls[0] if ls else None)


def aktyvus_langas():
    """Langas, kuriame studentas dirba dabar (ne Monge), arba None."""
    import win32gui
    with _DPI():
        return lango_info(win32gui.GetForegroundWindow())


def _kertasi(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def nufotografuoti(langas=None, programa=None, monge_h=None):
    """Programos lango nuotrauka -> {programa, pavadinimas, lango_pavadinimas, h, ribos, tipas, duomenys, plotis, aukstis}.
    Jei Monge langas uždengia programą - trumpam paslepiamas."""
    import win32con
    import win32gui
    from PIL import ImageGrab
    if langas is None:
        langas = rasti_langa(programa)
    if not langas:
        raise Klaida(tr(f"Neradau {pavadinimas(programa)} lango. Atidaryk programą ir bandyk dar kartą.",
                        f"I can't find the {pavadinimas(programa)} window. Open the program and try again.")
                     if programa and programa != KITA else
                     tr("Neradau programos lango.", "I can't find a program window."))
    h = langas["h"]
    paslepta = False
    with _DPI():
        if win32gui.IsIconic(h):
            win32gui.ShowWindow(h, win32con.SW_RESTORE)
            time.sleep(0.45)
        r = _ribos(h)
        if r[2] - r[0] < 80 or r[3] - r[1] < 60:
            raise Klaida(tr("Programos langas per mažas.", "The program window is too small."))
        try:
            if monge_h and win32gui.IsWindowVisible(monge_h) and _kertasi(_ribos(monge_h), r):
                win32gui.ShowWindow(monge_h, win32con.SW_HIDE)
                paslepta = True
                time.sleep(0.3)
            img = ImageGrab.grab(bbox=r, all_screens=True)
        finally:
            if paslepta:
                win32gui.ShowWindow(monge_h, win32con.SW_SHOW)
    duom, w, hh = paruosti(img)
    prog = langas["programa"]
    vardas = pavadinimas(prog) if prog != KITA else (langas["pavadinimas"].rsplit(" - ", 1)[-1].strip()[:40]
                                                     or os.path.splitext(langas["exe"])[0])
    return {"programa": prog, "pavadinimas": vardas, "lango_pavadinimas": langas["pavadinimas"], "h": h, "ribos": list(r),
            "tipas": "image/jpeg", "duomenys": duom, "plotis": w, "aukstis": hh}


def dabartines_ribos(h, buvusios):
    """Lango ribos dabar (jei studentas langą pastūmė) arba Klaida, jei langas uždarytas."""
    import win32gui
    if not h or not win32gui.IsWindow(h):
        raise Klaida(tr("Programos langas jau uždarytas.", "The program window is already closed."))
    with _DPI():
        return _ribos(h) if not win32gui.IsIconic(h) else tuple(buvusios)


def lango_h(programa):
    """Programos lango rankena (lango išdėstymui „Šalia programos“) arba None."""
    try:
        l = rasti_langa(programa)
    except Exception:
        return None
    return l["h"] if l else None


# ------------------------------------------------------------------ Windows: žiedai ekrane
# Permatomas, pro kurį galima spausti, visada viršuje esantis langas kiekvienai žymei: šviesus ir vermiliono žiedas,
# numeris ir trumpas pavadinimas. Dingsta po kelių sekundžių. Spalva #FF00FF - permatoma (color key).
_ZIEDAI = {"klase": False, "langai": {}}
_ZIEDU_UZRAKTAS = threading.Lock()
_R, _PLOTIS, _AUKSTIS = 30, 260, 128


def _ziedo_piesimas(h):
    import win32api
    import win32con
    import win32gui
    hdc, ps = win32gui.BeginPaint(h)
    try:
        info = _ZIEDAI["langai"].get(h, {})
        fonas = win32gui.CreateSolidBrush(win32api.RGB(255, 0, 255))
        win32gui.FillRect(hdc, (0, 0, _PLOTIS, _AUKSTIS), fonas)
        win32gui.DeleteObject(fonas)
        cx, cy = _R + 14, _R + 14
        tuscias = win32gui.GetStockObject(win32con.NULL_BRUSH)
        for storis, spalva in ((12, win32api.RGB(239, 232, 216)), (6, win32api.RGB(242, 100, 58))):   # popierius + vermilionas (2.2)
            pie = win32gui.CreatePen(win32con.PS_SOLID, storis, spalva)
            sena_p, sena_b = win32gui.SelectObject(hdc, pie), win32gui.SelectObject(hdc, tuscias)
            win32gui.Ellipse(hdc, cx - _R, cy - _R, cx + _R, cy + _R)
            win32gui.SelectObject(hdc, sena_p)
            win32gui.SelectObject(hdc, sena_b)
            win32gui.DeleteObject(pie)
        lf = win32gui.LOGFONT()
        lf.lfHeight, lf.lfWeight, lf.lfFaceName = -17, 700, "Segoe UI"
        sriftas = win32gui.CreateFontIndirect(lf)
        senas_s = win32gui.SelectObject(hdc, sriftas)
        win32gui.SetBkMode(hdc, win32con.TRANSPARENT)
        tekstas = f"{info.get('nr', 1)}  {info.get('pavadinimas', '')}".strip()
        tamsi = win32gui.CreateSolidBrush(win32api.RGB(14, 21, 29))       # naktis #0E151D
        x, y = cx + _R - 6, cy + _R - 2
        _, (_, _, tw, th) = win32gui.DrawText(hdc, tekstas, -1, (0, 0, _PLOTIS, 40), win32con.DT_CALCRECT | win32con.DT_SINGLELINE)
        tw = min(tw, _PLOTIS - x - 12)
        win32gui.FillRect(hdc, (x, y, x + tw + 18, y + th + 8), tamsi)
        win32gui.DeleteObject(tamsi)
        win32gui.SetTextColor(hdc, win32api.RGB(239, 232, 216))
        win32gui.DrawText(hdc, tekstas, -1, (x + 9, y + 4, x + 9 + tw, y + 4 + th),
                          win32con.DT_SINGLELINE | win32con.DT_END_ELLIPSIS | win32con.DT_NOPREFIX)
        win32gui.SelectObject(hdc, senas_s)
        win32gui.DeleteObject(sriftas)
    finally:
        win32gui.EndPaint(h, ps)


def _ziedo_proc(h, msg, wp, lp):
    import win32con
    import win32gui
    if msg == win32con.WM_PAINT:
        _ziedo_piesimas(h)
        return 0
    if msg == win32con.WM_NCHITTEST:
        return -1                                   # HTTRANSPARENT: pelė eina kiaurai
    if msg == win32con.WM_TIMER:
        win32gui.DestroyWindow(h)
        return 0
    if msg == win32con.WM_DESTROY:
        with _ZIEDU_UZRAKTAS:
            _ZIEDAI["langai"].pop(h, None)
            liko = any(v.get("gija") == threading.get_ident() for v in _ZIEDAI["langai"].values())
        if not liko:
            win32gui.PostQuitMessage(0)
        return 0
    return win32gui.DefWindowProc(h, msg, wp, lp)


def _ziedu_gija(taskai, sekundes):
    import ctypes
    from ctypes import wintypes
    import win32api
    import win32con
    import win32gui
    with _DPI():
        hinst = win32api.GetModuleHandle(None)
        if not _ZIEDAI["klase"]:
            wc = win32gui.WNDCLASS()
            wc.lpszClassName, wc.hInstance, wc.lpfnWndProc = "MongeZiedas", hinst, _ziedo_proc
            try:
                win32gui.RegisterClass(wc)
            except win32gui.error as e:
                if getattr(e, "winerror", 0) != 1410:     # klasė jau užregistruota
                    raise
            _ZIEDAI["klase"] = True
        ex = (win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT | win32con.WS_EX_TOPMOST
              | win32con.WS_EX_TOOLWINDOW | 0x08000000)    # WS_EX_NOACTIVATE
        for t in taskai:
            h = win32gui.CreateWindowEx(ex, "MongeZiedas", "Monge žymė", win32con.WS_POPUP,
                                        t["x"] - _R - 14, t["y"] - _R - 14, _PLOTIS, _AUKSTIS, 0, 0, hinst, None)
            with _ZIEDU_UZRAKTAS:
                _ZIEDAI["langai"][h] = {**t, "gija": threading.get_ident()}
            win32gui.SetLayeredWindowAttributes(h, win32api.RGB(255, 0, 255), 0, 0x1)     # LWA_COLORKEY
            win32gui.SetWindowPos(h, win32con.HWND_TOPMOST, 0, 0, 0, 0,
                                  win32con.SWP_NOMOVE | win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE | win32con.SWP_SHOWWINDOW)
            win32gui.UpdateWindow(h)
            ctypes.windll.user32.SetTimer(wintypes.HWND(h), 1, int(sekundes * 1000), None)
        win32gui.PumpMessages()


def paslepti_zymes():
    import win32con
    import win32gui
    with _ZIEDU_UZRAKTAS:
        hs = list(_ZIEDAI["langai"])
    for h in hs:
        try:
            win32gui.PostMessage(h, win32con.WM_TIMER, 1, 0)
        except Exception:
            pass


def rodyti_zymes(h, ribos, zymes, sekundes=8):
    """Žiedai ekrane ties AI pažymėtomis vietomis. Grąžina ekrano taškus."""
    taskai = ekrano_taskai(dabartines_ribos(h, ribos), zymes)
    if not taskai:
        return []
    paslepti_zymes()
    threading.Thread(target=_ziedu_gija, args=(taskai, sekundes), daemon=True).start()
    return taskai
