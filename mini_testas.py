"""
Mini testas prieš „išmokta“ (bandomoji versija 2.4): tema pažymima išmokta tik tada, kai studentas teisingai atsako
bent į 2 iš 3 klausimų.

Klausimai:
  AutoCAD - pirmiausia iš Brėžly pamokų testų (pamokos.json / pamokos_en.json), veikia ir be interneto;
  kitos programos ir temos be pamokų - AI sudaro 3 klausimus su 4 atsakymais.
Teisingi atsakymai lieka serveryje (atmintyje), kol studentas atsako.
"""

import json
import os
import random
import re
import sys
import threading
import time

import programos
from vertimas import tr

KLAUSIMU = 3
REIKIA = 2
PROGRAMOS_APLANKAS = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
# AutoCAD temų kelias -> Brėžly pamokos, kurių testai tinka temai
AUTOCAD_PAMOKOS = {
    "pradzia": ["failas"], "linijos": ["tikslumas", "2d"], "redagavimas": ["redagavimas", "masyvai"],
    "matmenys": ["matmenys"], "lapas": ["lapas", "kampinis-irasas"], "pjuviai": ["pjuviai", "bruksniavimas"],
    "3d": ["pirmoji-3d"], "vaizdai": ["projekcijos", "aksonometrija"],
}
GALIOJA = 3600                       # s - neatsakytas testas pamirštamas
_TESTAI = {}
_UZRAKTAS = threading.Lock()

GENERAVIMO_INSTRUKCIJA = (
    "Tu sudarai trumpą žinių patikrinimą inžinerijos studentui. Sudaryk {n} klausimus su 4 atsakymų variantais apie "
    "{programa} temą „{tema}“ ({apie}). Klausimai - praktiniai: kokia komanda, kur spausti, kas nutiks, kokia klaida. "
    "Tik vienas variantas teisingas, kiti - tikėtinos klaidos. Prie kiekvieno - vienas sakinys, kodėl teisinga.\n"
    "Kalba: {kalba}.\n"
    "Atsakyk TIK JSON, be jokio kito teksto: {{\"klausimai\": [{{\"k\": \"klausimas\", \"v\": [\"a\", \"b\", \"c\", \"d\"], "
    "\"t\": teisingo varianto numeris nuo 0, \"p\": \"paaiškinimas\"}}]}}")


def _json(vardas):
    try:
        with open(os.path.join(PROGRAMOS_APLANKAS, vardas), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _tinkamas(q):
    try:
        v = [str(x).strip() for x in q["v"]]
        t = int(q["t"])
        return bool(str(q["k"]).strip()) and 2 <= len(v) <= 5 and all(v) and 0 <= t < len(v)
    except (KeyError, TypeError, ValueError):
        return False


def is_pamoku(programa, tema, kalba="lt", seklos=None):
    """AutoCAD temos klausimai iš pamokų testų (iki 3) arba []."""
    if programa != "autocad" or tema not in AUTOCAD_PAMOKOS:
        return []
    lt = {p["id"]: p for p in _json("pamokos.json").get("pamokos") or []}
    en = (_json("pamokos_en.json").get("pamokos") or {}) if kalba == "en" else {}
    visi = []
    for pid in AUTOCAD_PAMOKOS[tema]:
        for i, q in enumerate((lt.get(pid) or {}).get("testas") or []):
            qe = ((en.get(pid) or {}).get("testas") or [])
            q = {**q, **(qe[i] if i < len(qe) else {})}       # anglų tekstai, teisingas atsakymas - iš lietuviško
            q["t"] = lt[pid]["testas"][i]["t"]
            if _tinkamas(q):
                visi.append({"k": q["k"], "v": list(q["v"]), "t": int(q["t"]), "p": q.get("p", "")})
    r = random.Random(seklos)
    r.shuffle(visi)
    return visi[:KLAUSIMU]


def is_ai_atsakymo(tekstas):
    """AI atsakymas (JSON) -> klausimų sąrašas (tik tinkami) arba []."""
    m = re.search(r"\{.*\}", str(tekstas or ""), re.S)
    if not m:
        return []
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return []
    rez = []
    for q in (d.get("klausimai") if isinstance(d, dict) else None) or []:
        if isinstance(q, dict) and _tinkamas(q):
            rez.append({"k": str(q["k"]).strip()[:300], "v": [str(x).strip()[:160] for x in q["v"]], "t": int(q["t"]),
                        "p": str(q.get("p") or "").strip()[:300]})
    return rez[:KLAUSIMU]


def generavimo_instrukcija(programa, tema, kalba="lt"):
    for i, p, apie in programos.PROGRAMOS[programa]["temos"]:
        if i == tema:
            return GENERAVIMO_INSTRUKCIJA.format(n=KLAUSIMU, programa=programos.pavadinimas(programa), tema=p, apie=apie,
                                                 kalba="lietuvių" if kalba != "en" else "English")
    raise KeyError(tema)


def pradeti(programa, tema, klausimai):
    """Įsimena testą ir grąžina jį sąsajai (be teisingų atsakymų)."""
    with _UZRAKTAS:
        dabar = time.time()
        for k in [k for k, t in _TESTAI.items() if dabar - t["laikas"] > GALIOJA]:
            _TESTAI.pop(k, None)
        tid = f"{int(dabar * 1000):x}{random.randrange(1 << 16):04x}"
        _TESTAI[tid] = {"programa": programa, "tema": tema, "klausimai": klausimai, "laikas": dabar}
    return {"id": tid, "programa": programa, "tema": tema, "reikia": min(REIKIA, len(klausimai)),
            "klausimai": [{"k": q["k"], "v": q["v"]} for q in klausimai]}


def atsakyti(tid, atsakymai):
    """Įvertina atsakymus. Grąžina {programa, tema, teisingi, is_viso, islaikyta, rezultatai[]} arba None."""
    with _UZRAKTAS:
        t = _TESTAI.pop(str(tid or ""), None)
    if not t:
        return None
    rez = []
    for n, q in enumerate(t["klausimai"]):
        try:
            a = int(atsakymai[n])
        except (IndexError, TypeError, ValueError):
            a = -1
        rez.append({"teisinga": a == q["t"], "pasirinkta": a, "teisingas": q["t"], "paaiskinimas": q.get("p", "")})
    teisingi = sum(r["teisinga"] for r in rez)
    reikia = min(REIKIA, len(rez))
    return {"programa": t["programa"], "tema": t["tema"], "teisingi": teisingi, "is_viso": len(rez),
            "islaikyta": teisingi >= reikia, "rezultatai": rez,
            "klaidos": [t["klausimai"][n]["k"] for n, r in enumerate(rez) if not r["teisinga"]],
            "pranesimas": tr(f"Teisingai {teisingi} iš {len(rez)}.", f"{teisingi} of {len(rez)} correct.")}
