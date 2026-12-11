"""
„Dėstytojo akis“ - brėžinio patikra prieš atsiskaitymą pagal inžinerinės grafikos taisykles.

Veikia be AI ir be interneto: tik iš brezinio_santrauka.surinkti() žodyno.
patikrinti(santrauka) -> [{"lygis": "klaida"|"ispejimas"|"patarimas"|"gerai", "tekstas", "kaip"}]
AI korepetitorius šias pastabas gauna kaip kontekstą ir paaiškina žmogiškai.
"""

import re

from brezinio_santrauka import formatas, kampinis, remelis
from vertimas import tr

STANDARTINIAI_SRIFTAI = ("isocpeur", "isocp", "iso", "gost", "simplex", "romans", "txt.shx")
_PJUVIO_UZRASAS = re.compile(r"^\s*([A-ZĄČĘĖĮŠŲŪŽ])\s*[-–]\s*\1\s*\(", re.I)
_GRAZINAMI = ("klaida", "ispejimas", "patarimas", "gerai")


def _p(lygis, tekstas, kaip=""):
    return {"lygis": lygis, "tekstas": tekstas, "kaip": kaip}


def _visos_erdves(s):
    rez = []
    if s.get("model"):
        rez.append(("Model", s["model"]))
    rez += [(L.get("vardas", "?"), L) for L in s.get("lapai") or []]
    return rez


def patikrinti(s):
    """Pastabos, surikiuotos: klaidos, įspėjimai, patarimai, tada kas gerai."""
    P = []
    model = s.get("model") or {}
    lapai = [L for L in s.get("lapai") or [] if L.get("turinys", L.get("objektai", 0)) > 0]
    is_viso = model.get("objektai", 0) + sum(L.get("turinys", 0) for L in lapai)

    if is_viso == 0:
        return [_p("klaida", tr("Brėžinys tuščias - nėra ką tikrinti.", "The drawing is empty - nothing to check."),
                   tr("Atidaryk savo darbo failą AutoCAD'e ir spausk „Patikrink“ dar kartą.",
                      "Open your assignment file in AutoCAD and press „Check“ again."))]

    # --- failas
    if not s.get("turi_kelia"):
        P.append(_p("ispejimas", tr("Brėžinys dar neišsaugotas.", "The drawing hasn't been saved yet."),
                    tr("SAVEAS → pavadink pagal užduotį, pvz. Pavarde_PD4.dwg.", "SAVEAS → name it after the task, e.g. Surname_PD4.dwg.")))
    elif not s.get("issaugotas"):
        P.append(_p("patarimas", tr("Yra neišsaugotų pakeitimų.", "There are unsaved changes."), tr("Ctrl+S.", "Ctrl+S.")))

    # --- rėmelis ir kampinis įrašas (lape, o jei lapų nėra - Model'e)
    vietos = [(L.get("vardas", "?"), L) for L in lapai] or ([("Model", model)] if model else [])
    rasta_remeliu = 0
    for vardas, erdve in vietos:
        rem = remelis(erdve)
        if not rem:
            continue
        rasta_remeliu += 1
        # Paraštės: 20 kairėje ir 5 kitur (dažniausia) arba 20 ir 10 (LST EN ISO 5457 dideliems formatams)
        fmt = next((f for f in (formatas(rem["plotis"] + dx, rem["aukstis"] + dy) for dx, dy in ((25, 10), (30, 20), (10, 10))) if f), None)
        ki = kampinis(erdve, rem)
        if not ki["rastas"]:
            P.append(_p("klaida", tr(f"„{vardas}“: rėmelis yra, bet neradau kampinio įrašo.", f"„{vardas}“: there's a border, but I couldn't find a title block."),
                        tr("Kampinis įrašas - apatiniame dešiniame rėmelio kampe, 185 × 40 (LST EN ISO 7200).",
                           "The title block goes in the bottom right corner of the border, 185 × 40 (ISO 7200).")))
        elif ki["kaire"] is False:
            P.append(_p("klaida", tr(f"„{vardas}“: kampinio įrašo lentelei trūksta kairės linijos.",
                                     f"„{vardas}“: the title block table is missing its left line."),
                        tr(f"Nubrėžk vertikalią liniją ties x = {ki['x']} nuo rėmelio apačios iki lentelės viršaus. A4 lape ji sutampa su rėmeliu, A3 - ne.",
                           f"Draw a vertical line at x = {ki['x']} from the bottom of the border to the top of the table. On A4 it coincides with the border, on A3 it doesn't.")))
        else:
            P.append(_p("gerai", tr(f"„{vardas}“: rėmelis{(' (' + fmt + ')') if fmt else ''} ir kampinis įrašas yra.",
                                    f"„{vardas}“: border{(' (' + fmt + ')') if fmt else ''} and title block are there.")))
    if not rasta_remeliu:
        P.append(_p("klaida", tr("Neradau rėmelio.", "No border found."),
                    tr("Rėmelis: kairėje 20 mm, kitur 5 mm nuo lapo krašto, pvz. A3 - RECTANG → 20,5 → 415,292.",
                       "Border: 20 mm on the left, 5 mm elsewhere, e.g. A3 - RECTANG → 20,5 → 415,292.")))

    # --- 3D modelis: Model'e tik detalė, vaizdai - lape
    kunai = model.get("kunai", 0)
    vaizdai = sum(L.get("vaizdai", 0) for L in lapai)
    if kunai:
        if not vaizdai:
            P.append(_p("ispejimas", tr(f"Model'e yra 3D detalė ({kunai} kūn.), bet lape nėra vaizdų.",
                                        f"Model has a 3D part ({kunai} solid(s)), but the sheet has no views."),
                        tr("Lape: VIEWBASE → From Model Space → priekinis vaizdas, tada VIEWPROJ - kiti vaizdai.",
                           "On the sheet: VIEWBASE → From Model Space → front view, then VIEWPROJ for the other views.")))
        else:
            P.append(_p("gerai", tr(f"3D detalė Model'e, lape {vaizdai} vaizd.", f"3D part in Model, {vaizdai} view(s) on the sheet.")))
        if remelis(model):
            P.append(_p("ispejimas", tr("Model'e kartu su 3D detale yra rėmelis.", "Model holds a border next to the 3D part."),
                        tr("Model'e - tik detalė. Rėmelį, kampinį įrašą ir vaizdus dėk lape (Layout).",
                           "Keep only the part in Model. Put the border, title block and views on the sheet (Layout).")))

    # --- sluoksniai
    naudojami = {}
    for _, e in _visos_erdves(s):
        for sl, k in (e.get("sluoksniai") or {}).items():
            naudojami[sl] = naudojami.get(sl, 0) + k
    if naudojami:
        geometrija = {k: v for k, v in naudojami.items() if not k.upper().startswith("MD_") and k.upper() != "VP"}
        visi_0 = set(geometrija) <= {"0"} and sum(geometrija.values()) >= 10
        if visi_0:
            P.append(_p("ispejimas", tr("Viskas nubraižyta sluoksnyje 0.", "Everything is drawn on layer 0."),
                        tr("Sukurk sluoksnius (kontūrai 0,5 mm, plonos, ašys CENTER, matmenys) - LAYER.",
                           "Create layers (outlines 0.5 mm, thin, axes CENTER, dimensions) - LAYER.")))
        defp = naudojami.get("Defpoints", 0) + naudojami.get("DEFPOINTS", 0)
        matm = sum(1 for _, e in _visos_erdves(s) for m in e.get("matmenys") or [] if m.get("sluoksnis", "").upper() == "DEFPOINTS")
        if defp - matm > 0:
            P.append(_p("klaida", tr(f"{defp - matm} obj. sluoksnyje Defpoints - jie nespausdinami.",
                                     f"{defp - matm} object(s) on layer Defpoints - they won't print."),
                        tr("Perkelk juos į tinkamą sluoksnį (savybių juosta → Layer).", "Move them to a proper layer (Properties → Layer).")))

    # --- šriftas
    stiliai = {x["vardas"]: (x.get("sriftas") or "").lower() for x in s.get("tekstu_stiliai") or []}
    naudoti = {t.get("stilius") for _, e in _visos_erdves(s) for t in e.get("tekstai") or [] if t.get("stilius")}
    blogi = sorted(st for st in naudoti if st in stiliai and stiliai[st] and not any(z in stiliai[st] for z in STANDARTINIAI_SRIFTAI))
    if blogi:
        P.append(_p("ispejimas", tr(f"Tekstas ne standartiniu šriftu (stilius: {', '.join(blogi)}).",
                                    f"Text uses a non-standard font (style: {', '.join(blogi)})."),
                    tr("Brėžiniuose - ISOCPEUR (kursyvas). STYLE → Font: isocpeur.ttf.", "Drawings use ISOCPEUR (italic). STYLE → Font: isocpeur.ttf.")))

    # --- matmenys
    matmenys = [m for _, e in _visos_erdves(s) for m in e.get("matmenys") or []]
    geometrijos = sum(e.get("objektai", 0) for _, e in _visos_erdves(s))
    if not matmenys and geometrijos >= 15 and (kunai == 0 or vaizdai):
        P.append(_p("ispejimas", tr("Neradau nė vieno matmens.", "I couldn't find a single dimension."),
                    tr("Jei užduotis reikalauja matmenų: DIMLINEAR, DIMRADIUS, DIMDIAMETER. Matmenis dėk lape arba Model'e - kur ir geometrija.",
                       "If the task needs dimensions: DIMLINEAR, DIMRADIUS, DIMDIAMETER. Put them where the geometry is.")))
    perrasyti = [m for m in matmenys if m.get("perrasyta") and "<>" not in m["perrasyta"]]
    if perrasyti:
        P.append(_p("ispejimas", tr(f"{len(perrasyti)} matm. skaičius perrašytas ranka.", f"{len(perrasyti)} dimension value(s) typed over by hand."),
                    tr("Jei skaičius netinka, netikslus brėžinys - taisyk geometriją, o ne matmenį.",
                       "If the number is wrong, the drawing is inaccurate - fix the geometry, not the dimension.")))

    # --- ašys
    apsk = sum(e.get("apskritimai", 0) for _, e in _visos_erdves(s))
    asys = sum(e.get("asiu_linijos", 0) for _, e in _visos_erdves(s))
    sluoksnio_asys = any(("CENTER" in (x.get("linijos_tipas") or "").upper() or "ISO04" in (x.get("linijos_tipas") or "").upper())
                         and naudojami.get(x["vardas"]) for x in s.get("sluoksniai") or [])
    if apsk and not asys and not sluoksnio_asys and not vaizdai:
        P.append(_p("ispejimas", tr(f"Yra {apsk} apskr., bet neradau ašių.", f"There are {apsk} circle(s), but I couldn't find axes."),
                    tr("Apskritimams - ašių kryžiai, simetrijai - ašies linija (CENTER), išeinanti 3-5 mm už kontūro.",
                       "Circles need centre crosses, symmetry needs an axis line (CENTER) 3-5 mm past the outline.")))

    # --- pjūvių užrašai
    uzrasai = [t["tekstas"] for L in lapai for t in L.get("tekstai") or [] if _PJUVIO_UZRASAS.match(t.get("tekstas") or "")]
    if uzrasai:
        P.append(_p("patarimas", tr(f"Pjūvio užrašas su masteliu: „{uzrasai[0]}“.", f"Section label with a scale: „{uzrasai[0]}“."),
                    tr("Jei mastelis sutampa su lapo masteliu, palik tik „A-A“: dukart spustelėk užrašą ir ištrink skliaustus.",
                       "If the scale is the sheet's scale, keep just „A-A“: double-click the label and delete the brackets.")))

    if s.get("sutrumpinta"):
        P.append(_p("patarimas", tr("Brėžinys didelis - patikrinau tik dalį objektų.", "The drawing is large - I checked only part of the objects.")))

    eile = {k: i for i, k in enumerate(_GRAZINAMI)}
    return sorted(P, key=lambda p: eile.get(p["lygis"], 9))


def santrauka_tekstu(s):
    """Trumpas santraukos tekstas AI kontekstui (be didelių sąrašų)."""
    def erdve(vardas, e):
        tipai = ", ".join(f"{k.replace('AcDb', '')} {v}" for k, v in sorted((e.get("tipai") or {}).items(), key=lambda x: -x[1])[:10])
        rem = remelis(e)
        dalys = [f"{vardas}: {e.get('objektai', 0)} obj." + (f" ({tipai})" if tipai else "")]
        if e.get("popierius"):
            dalys.append(f"popierius {e['popierius']}")
        if rem:
            dalys.append(f"rėmelis {rem['plotis']}×{rem['aukstis']}")
        if e.get("vaizdai"):
            dalys.append(f"brėžinio vaizdai {e['vaizdai']}")
        if e.get("kunai"):
            dalys.append(f"3D kūnai {e['kunai']}")
        tekstai = [t["tekstas"] for t in e.get("tekstai") or [] if t.get("tekstas")][:15]
        if tekstai:
            dalys.append("tekstai: " + " | ".join(tekstai))
        matm = [str(m.get("reiksme")) + (f" (perrašyta „{m['perrasyta']}“)" if m.get("perrasyta") else "")
                for m in e.get("matmenys") or [] if m.get("reiksme") is not None][:20]
        if matm:
            dalys.append("matmenys: " + ", ".join(matm))
        lapas = "eile" in e or "vardas" in e         # lapuose - tik rėmelis ir vaizdai, objektų sąrašo nereikia
        if e.get("ribos") and not lapas:
            (x0, y0), (x1, y1) = e["ribos"]
            if None not in (x0, y0, x1, y1):
                dalys.append(f"visa geometrija telpa {round(x1 - x0, 2):g}×{round(y1 - y0, 2):g}")
        tekstas = "; ".join(dalys)
        geom = e.get("geometrija") or []
        if geom and not lapas:
            kiti = sum(v for k, v in (e.get("tipai") or {}).items()
                       if "Dimension" in k or k in ("AcDbText", "AcDbMText", "AcDbViewport"))
            liko = e.get("objektai", 0) - kiti - min(len(geom), 40)
            tekstas += "\n  objektai:\n" + "\n".join("  - " + g for g in geom[:40]) + (f"\n  - ... ir dar {liko}" if liko > 0 else "")
        return tekstas
    eil = [f"Failas: {s.get('failas') or '?'}" + ("" if s.get("turi_kelia") else " (neišsaugotas)")]
    if s.get("model"):
        eil.append(erdve("Model", s["model"]))
    for L in s.get("lapai") or []:
        eil.append(erdve(f"Lapas „{L.get('vardas')}“", L))
    sl = [x["vardas"] + (f" ({x['linijos_tipas']})" if x.get("linijos_tipas") not in (None, "", "Continuous") else "")
          for x in s.get("sluoksniai") or []][:25]
    if sl:
        eil.append("Sluoksniai: " + ", ".join(sl))
    return "\n".join(eil)
