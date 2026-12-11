"""
Brėžinio santrauka AI korepetitoriui ir „Dėstytojo akiai“.

surinkti(doc) per COM perskaito atidarytą AutoCAD brėžinį ir grąžina paprastą žodyną (JSON):
lapai, sluoksniai, objektų kiekiai, matmenys, tekstai, 3D kūnai, rėmeliai, vaizdai lape.
Skaitoma tik tai, ko reikia: iki RIBA objektų, iki 60 tekstų ir matmenų - kad AutoCAD neužstrigtų.
Failo kelias į santrauką nepatenka - tik failo vardas.
"""

import math

try:
    import branduolys as A
    _kartoti = A.kartoti
except Exception:                     # testams be branduolio
    def _kartoti(f, bandymu=20, pauze=0.5):
        return f()

RIBA = 4000
MAKS_TEKSTU = 60
MAKS_MATMENU = 60
MAKS_STACIAKAMPIU = 40
MAKS_VERTIKALIU = 200
MAKS_GEOMETRIJOS = 60          # objektų aprašų AI patikrai (užduotims „nubraižyk...“)
VAIZDAI = ("ViewBorder", "ViewRep", "DrawingView")
FORMATAI = {"A4": (210, 297), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}


def _sk(v, n=1):
    try:
        return round(float(v), n)
    except Exception:
        return None


def _gauti(o, vardas, numatyta=None):
    try:
        return getattr(o, vardas)
    except Exception:
        return numatyta


def _ribos(o):
    try:
        mn, mx = o.GetBoundingBox()
        return [_sk(mn[0]), _sk(mn[1]), _sk(mn[2])], [_sk(mx[0]), _sk(mx[1]), _sk(mx[2])]
    except Exception:
        return None


def _f(v):
    """Skaičius trumpai: 80, 12.5, -3.25."""
    x = _sk(v, 2)
    if x is None:
        return "?"
    return f"{x:.2f}".rstrip("0").rstrip(".") if x != int(x) else str(int(x))


def _taskas(p):
    try:
        return f"({_f(p[0])},{_f(p[1])})" + (f",{_f(p[2])}" if abs(float(p[2])) > 1e-6 else "")
    except Exception:
        return "?"


def _geometrija(o, tipas, r):
    """Vieno objekto aprašas AI patikrai, pvz. „LINE (0,0)→(80,0) L=80“. None - neaprašoma."""
    g = lambda v: _gauti(o, v)
    dydis = ""
    if r:
        (x0, y0, z0), (x1, y1, z1) = r
        if None not in (x0, y0, x1, y1):
            dydis = f", ribos {_f(x1 - x0)}×{_f(y1 - y0)}"
    if tipas == "AcDbLine":
        return f"LINE {_taskas(g('StartPoint'))}→{_taskas(g('EndPoint'))} L={_f(g('Length'))}"
    if tipas == "AcDbCircle":
        return f"CIRCLE c{_taskas(g('Center'))} R={_f(g('Radius'))}"
    if tipas == "AcDbArc":
        try:
            kampai = f" {_f(math.degrees(g('StartAngle')))}°→{_f(math.degrees(g('EndAngle')))}°"
        except Exception:
            kampai = ""
        return f"ARC c{_taskas(g('Center'))} R={_f(g('Radius'))}{kampai}"
    if tipas in ("AcDbPolyline", "AcDb2dPolyline"):
        k = g("Coordinates") or ()
        n = len(k) // (2 if tipas == "AcDbPolyline" else 3)
        lankai = 0
        for i in range(min(n, 64)):
            try:
                if abs(o.GetBulge(i)) > 1e-9:
                    lankai += 1
            except Exception:
                break
        uzd = bool(g("Closed"))
        return (f"POLYLINE {'uždara' if uzd else 'atvira'}, {n} virš." + (f", lankų {lankai}" if lankai else "")
                + f", ilgis {_f(g('Length'))}" + (f", plotas {_f(g('Area'))}" if uzd else "") + dydis)
    if tipas == "AcDbEllipse":
        return f"ELLIPSE c{_taskas(g('Center'))} R {_f(g('MajorRadius'))}/{_f(g('MinorRadius'))}"
    if tipas == "AcDbSpline":
        return "SPLINE" + dydis
    if tipas == "AcDbHatch":
        return f"HATCH {g('PatternName') or ''}, plotas {_f(g('Area'))}"
    if tipas == "AcDbRegion":
        return f"REGION plotas {_f(g('Area'))}" + dydis
    if tipas == "AcDb3dSolid":
        z = ""
        if r and None not in (r[0][2], r[1][2]):
            z = f"×{_f(r[1][2] - r[0][2])}"
        return f"3DSOLID tūris {_f(g('Volume'))}" + (dydis + z if dydis else "")
    if tipas == "AcDbBlockReference":
        return f"BLOCK „{g('EffectiveName') or g('Name') or ''}“ {_taskas(g('InsertionPoint'))}"
    return None


def formatas(plotis, aukstis, tol=6):
    """Kuriam formatui tinka matmenys (bet kuria orientacija) arba None."""
    a, b = sorted((plotis, aukstis))
    for vardas, (w, h) in FORMATAI.items():
        if abs(a - min(w, h)) <= tol and abs(b - max(w, h)) <= tol:
            return vardas
    return None


def _erdve(talpa, likutis):
    """Vienos erdvės (ModelSpace ar lapo Block) santrauka. Grąžina (santrauka, kiek objektų perskaityta)."""
    s = {"objektai": 0, "tipai": {}, "sluoksniai": {}, "ribos": None, "kunai": 0, "vaizdai": 0,
         "apskritimai": 0, "asiu_linijos": 0, "tekstai": [], "matmenys": [], "staciakampiai": [],
         "vertikalios": [], "horizontalios": [], "blokai": [], "geometrija": [], "sutrumpinta": False}
    try:
        n = _kartoti(lambda: talpa.Count)
    except Exception:
        return s, 0
    s["objektai"] = n
    mn, mx = [math.inf, math.inf], [-math.inf, -math.inf]
    perskaityta = 0
    for i in range(n):
        if perskaityta >= likutis:
            s["sutrumpinta"] = True
            break
        try:
            o = _kartoti(lambda: talpa.Item(i), bandymu=3)
            tipas = o.ObjectName
        except Exception:
            continue
        perskaityta += 1
        s["tipai"][tipas] = s["tipai"].get(tipas, 0) + 1
        sl = _gauti(o, "Layer", "") or ""
        s["sluoksniai"][sl] = s["sluoksniai"].get(sl, 0) + 1
        r = _ribos(o)
        if r and tipas != "AcDbViewport":
            (x0, y0, _), (x1, y1, _) = r
            if None not in (x0, y0, x1, y1):
                mn = [min(mn[0], x0), min(mn[1], y0)]
                mx = [max(mx[0], x1), max(mx[1], y1)]
        if len(s["geometrija"]) < MAKS_GEOMETRIJOS and "Dimension" not in tipas and tipas not in ("AcDbText", "AcDbMText", "AcDbViewport"):
            try:
                aprasas = _geometrija(o, tipas, r)
            except Exception:
                aprasas = None
            if aprasas:
                s["geometrija"].append(aprasas + (f" [{sl}]" if sl and sl != "0" else ""))
        if tipas == "AcDb3dSolid":
            s["kunai"] += 1
        elif any(v in tipas for v in VAIZDAI):
            s["vaizdai"] += 1
        elif tipas == "AcDbCircle":
            s["apskritimai"] += 1
        lt = (_gauti(o, "Linetype", "") or "").upper()
        if any(z in lt for z in ("CENTER", "ACAD_ISO04", "ACAD_ISO10", "DASHDOT")):
            s["asiu_linijos"] += 1
        if tipas in ("AcDbText", "AcDbMText") and len(s["tekstai"]) < MAKS_TEKSTU:
            s["tekstai"].append({"tekstas": (_gauti(o, "TextString", "") or "")[:120], "stilius": _gauti(o, "StyleName", ""),
                                 "aukstis": _sk(_gauti(o, "Height")), "sluoksnis": sl, "mtext": tipas == "AcDbMText",
                                 "vieta": r[0][:2] if r else None})
        elif "Dimension" in tipas and len(s["matmenys"]) < MAKS_MATMENU:
            s["matmenys"].append({"tipas": tipas.replace("AcDb", ""), "reiksme": _sk(_gauti(o, "Measurement"), 2),
                                  "perrasyta": _gauti(o, "TextOverride", "") or "", "stilius": _gauti(o, "StyleName", ""),
                                  "sluoksnis": sl})
        elif tipas == "AcDbPolyline" and r and len(s["staciakampiai"]) < MAKS_STACIAKAMPIU:
            if _gauti(o, "Closed", False) and len(_gauti(o, "Coordinates", ()) or ()) in (8, 10):
                s["staciakampiai"].append({"min": r[0][:2], "max": r[1][:2], "sluoksnis": sl})
        elif tipas == "AcDbLine" and r and len(s["vertikalios"]) < MAKS_VERTIKALIU:
            (x0, y0, _), (x1, y1, _) = r
            if abs(x1 - x0) < 0.5 and (y1 - y0) >= 15:
                s["vertikalios"].append([x0, y0, y1])
            elif abs(y1 - y0) < 0.5 and (x1 - x0) >= 150 and len(s["horizontalios"]) < MAKS_VERTIKALIU:
                s["horizontalios"].append([y0, x0, x1])
        elif tipas == "AcDbBlockReference" and r and len(s["blokai"]) < 40:
            s["blokai"].append({"vardas": _gauti(o, "EffectiveName", "") or _gauti(o, "Name", ""), "min": r[0][:2], "max": r[1][:2]})
    if mn[0] != math.inf:
        s["ribos"] = [[_sk(mn[0]), _sk(mn[1])], [_sk(mx[0]), _sk(mx[1])]]
    return s, perskaityta


def _sluoksniai(doc):
    rez = []
    try:
        L = doc.Layers
        for i in range(_kartoti(lambda: L.Count)):
            try:
                x = L.Item(i)
                rez.append({"vardas": x.Name, "linijos_tipas": _gauti(x, "Linetype", ""), "storis": _gauti(x, "Lineweight"),
                            "spalva": _gauti(x, "Color"), "ijungtas": bool(_gauti(x, "LayerOn", True)),
                            "spausdinamas": bool(_gauti(x, "Plottable", True))})
            except Exception:
                continue
    except Exception:
        pass
    return rez[:80]


def _stiliai(doc):
    rez = []
    try:
        T = doc.TextStyles
        for i in range(_kartoti(lambda: T.Count)):
            try:
                x = T.Item(i)
                sriftas = _gauti(x, "fontFile", "") or ""
                if not sriftas:
                    try:
                        sriftas = x.GetFont()[0]
                    except Exception:
                        sriftas = ""
                rez.append({"vardas": x.Name, "sriftas": sriftas})
            except Exception:
                continue
    except Exception:
        pass
    return rez[:40]


def surinkti(doc, riba=RIBA):
    """Atidaryto brėžinio santrauka (žodynas, tinkamas JSON). doc - AutoCAD Document (COM)."""
    s = {"failas": _gauti(doc, "Name", ""), "issaugotas": bool(_gauti(doc, "FullName", "")) and bool(_gauti(doc, "Saved", False)),
         "turi_kelia": bool(_gauti(doc, "FullName", "")), "vienetai": None, "model": None, "lapai": [],
         "sluoksniai": _sluoksniai(doc), "tekstu_stiliai": _stiliai(doc), "sutrumpinta": False}
    try:
        s["vienetai"] = int(doc.GetVariable("INSUNITS"))
    except Exception:
        pass
    likutis = riba
    try:
        s["model"], k = _erdve(doc.ModelSpace, likutis)
        likutis -= k
    except Exception:
        s["model"] = None
    try:
        Ls = doc.Layouts
        for i in range(_kartoti(lambda: Ls.Count)):
            try:
                L = Ls.Item(i)
                if L.ModelType:
                    continue
                erdve, k = _erdve(L.Block, max(likutis, 0))
                likutis -= k
                # Lape visada yra bent vienas Viewport (pats lapas) - jo neskaičiuojame kaip turinio
                vp = erdve["tipai"].get("AcDbViewport", 0)
                erdve["turinys"] = erdve["objektai"] - vp
                erdve.update({"vardas": L.Name, "popierius": _gauti(L, "CanonicalMediaName", "") or "",
                              "eile": _gauti(L, "TabOrder", i)})
                s["lapai"].append(erdve)
            except Exception:
                continue
    except Exception:
        pass
    s["lapai"].sort(key=lambda x: x.get("eile") or 0)
    s["sutrumpinta"] = likutis <= 0
    return s


# ------------------------------------------------------------------ rėmelis ir kampinis įrašas
def remelis(erdve):
    """Didžiausias stačiakampis (rėmelis) erdvėje: {"min","max","plotis","aukstis"} arba None."""
    kandidatai = [{"min": r["min"], "max": r["max"]} for r in erdve.get("staciakampiai") or []]
    # Rėmelis iš 4 atskirų linijų: dvi vienodo ilgio horizontalios ir vertikalios jų galuose
    hor = sorted(erdve.get("horizontalios") or [], key=lambda h: h[0])
    ver = erdve.get("vertikalios") or []
    for i, (ya, xa0, xa1) in enumerate(hor):
        for yb, xb0, xb1 in hor[i + 1:]:
            if abs(xa0 - xb0) > 2 or abs(xa1 - xb1) > 2 or yb - ya < 170:
                continue
            kaire_ = any(abs(vx - xa0) <= 2 and vy0 <= ya + 2 and vy1 >= yb - 2 for vx, vy0, vy1 in ver)
            desine_ = any(abs(vx - xa1) <= 2 and vy0 <= ya + 2 and vy1 >= yb - 2 for vx, vy0, vy1 in ver)
            if kaire_ and desine_:
                kandidatai.append({"min": [xa0, ya], "max": [xa1, yb]})
    dideli = []
    for k in kandidatai:
        w, h = k["max"][0] - k["min"][0], k["max"][1] - k["min"][1]
        if w >= 170 and h >= 170:
            dideli.append({**k, "plotis": round(w, 1), "aukstis": round(h, 1)})
    dideli.sort(key=lambda k: -k["plotis"] * k["aukstis"])
    if not dideli:
        return None
    # Didžiausias gali būti lapo kraštas (pvz. 420 × 297), o rėmelis - jo viduje
    if len(dideli) > 1 and formatas(dideli[0]["plotis"], dideli[0]["aukstis"], tol=2):
        v = dideli[1]
        if v["min"][0] >= dideli[0]["min"][0] - 1 and v["max"][0] <= dideli[0]["max"][0] + 1:
            return v
    return dideli[0]


RAKTAZODZIAI = ("studentas", "vadovas", "brėžė", "breze", "tikrino", "mastelis", "medžiaga", "lapas", "lapų",
                "student", "scale", "sheet", "drawn", "checked", "material", "savininkas", "dokumento")


def kampinis(erdve, rem):
    """Kampinio įrašo paieška rėmelio apatiniame dešiniame kampe.
    Grąžina {"rastas", "kaire": bool|None, "x": kairio krašto x} - kaire None, kai kraštas nenustatytas."""
    if not rem:
        return {"rastas": False, "kaire": None}
    (x0, y0), (x1, y1) = rem["min"], rem["max"]
    zona_x, zona_y = x1 - 200, y0 + 70
    zodziai = [t for t in erdve.get("tekstai") or [] if t.get("vieta") and t["vieta"][0] >= zona_x and t["vieta"][1] <= zona_y
               and any(z in (t.get("tekstas") or "").lower() for z in RAKTAZODZIAI)]
    lentele = None
    for r in erdve.get("staciakampiai") or []:
        w, h = r["max"][0] - r["min"][0], r["max"][1] - r["min"][1]
        if 170 <= w <= 190 and 25 <= h <= 70 and abs(r["max"][0] - x1) <= 2 and abs(r["min"][1] - y0) <= 2:
            lentele = r
            break
    blokas = None
    for bl in erdve.get("blokai") or []:
        w = bl["max"][0] - bl["min"][0]
        if 170 <= w <= 190 and abs(bl["max"][0] - x1) <= 3 and abs(bl["min"][1] - y0) <= 3:
            blokas = bl
            break
    if lentele or blokas:
        return {"rastas": True, "kaire": True, "x": (lentele or blokas)["min"][0]}
    if not zodziai:
        return {"rastas": False, "kaire": None}
    # Lentelė iš atskirų linijų: kairysis kraštas - 180 ar 185 mm nuo rėmelio dešinės
    for plotis in (180, 185):
        x = x1 - plotis
        for vx, vy0, vy1 in erdve.get("vertikalios") or []:
            if abs(vx - x) <= 1.5 and vy0 <= y0 + 2 and vy1 - vy0 >= 20:
                return {"rastas": True, "kaire": True, "x": round(x, 1)}
    return {"rastas": True, "kaire": False, "x": round(x1 - 180, 1)}
