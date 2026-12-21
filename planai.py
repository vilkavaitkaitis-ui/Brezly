"""
Monge planai (bandomoji versija 2.4): nemokamas planas su ribomis ir mokami planai studentams.

Bandomojoje versijoje tikrų mokėjimų nėra: mokamą planą atrakina bandomasis raktas (MONGE-<PLANAS>-XXXX-YYYY)
arba mygtukas „Išbandyti“. Ribos skaičiuojamos šiame kompiuteryje (Dokumentai\\<programa>\\planas.json).
Tikroje versijoje ribas ir raktus tikrintų Monge tarpininkas, o mokėjimus priimtų Paddle.

Skaičiuojama:
  klausimas - kiekviena užklausa AI pokalbyje (taip pat ir patikra);
  patikra   - darbo patikra su AI: „Nubraižiau / Padariau – patikrink“, „Patikrink pagal ekraną“,
              „Patikrink pagal kurso reikalavimus“ ir režimas „Atsiskaitymas“.
„Dėstytojo akis“ be AI, mini testai ir kurso reikalavimų nuskaitymas į ribas neįskaičiuojami.
"""

import datetime
import hashlib
import json
import os
import re
import threading

from vertimas import tr

# kaina - eurais su PVM; dienos - kiek galioja nuo atrakinimo (None - neribotai)
PLANAI = {
    "nemokamas": {"pavadinimas": "Nemokamas", "kaina": 0, "laikotarpis": "", "dienos": None,
                  "klausimai_dienai": 10, "patikros_savaitei": 3, "klausimai_30d": None},
    "savaite": {"pavadinimas": "Savaitė prieš atsiskaitymą", "kaina": 2.99, "laikotarpis": "7 dienos, be automatinio pratęsimo",
                "dienos": 7, "klausimai_dienai": None, "patikros_savaitei": None, "klausimai_30d": 600},
    "studentas": {"pavadinimas": "Studentas", "kaina": 5.99, "laikotarpis": "per mėnesį", "dienos": 30,
                  "klausimai_dienai": None, "patikros_savaitei": None, "klausimai_30d": 600},
    "semestras": {"pavadinimas": "Semestras", "kaina": 19.99, "laikotarpis": "5 mėnesiai, vienas mokėjimas", "dienos": 150,
                  "klausimai_dienai": None, "patikros_savaitei": None, "klausimai_30d": 600},
}
MOKAMI = ("savaite", "studentas", "semestras")
PAVADINIMAI_EN = {"nemokamas": "Free", "savaite": "Week before the deadline", "studentas": "Student", "semestras": "Semester"}
_KODAI = {"SAV": "savaite", "MEN": "studentas", "SEM": "semestras"}
_PLANO_KODAS = {v: k for k, v in _KODAI.items()}
_DRUSKA = "monge-bandymas-2.4"         # tik bandomiesiems raktams; tikri raktai būtų tikrinami tarpininke
_RAKTAS = re.compile(r"^MONGE-(SAV|MEN|SEM)-([0-9A-F]{4})-([0-9A-F]{4})$")
_UZRAKTAS = threading.RLock()
SIANDIEN = None                        # testams: funkcija, grąžinanti datetime.date


def _siandien():
    return SIANDIEN() if SIANDIEN else datetime.date.today()


def _kelias(aplankas):
    return os.path.join(aplankas, "planas.json")


def _skaityti(aplankas):
    try:
        with open(_kelias(aplankas), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _rasyti(aplankas, d):
    os.makedirs(aplankas, exist_ok=True)
    laikinas = _kelias(aplankas) + ".tmp"
    with open(laikinas, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(laikinas, _kelias(aplankas))


# ------------------------------------------------------------------ bandomieji raktai
def _kontrole(kodas, dalis):
    return hashlib.sha256(f"{_DRUSKA}:{kodas}:{dalis}".encode()).hexdigest()[:4].upper()


def bandomasis_raktas(planas, dalis="0001"):
    """Sugeneruoja bandomąjį raktą planui (testams ir mygtukui „Išbandyti“)."""
    kodas = _PLANO_KODAS[planas]
    dalis = dalis.upper()
    return f"MONGE-{kodas}-{dalis}-{_kontrole(kodas, dalis)}"


def tikrinti_rakta(raktas):
    """Raktas -> plano ID arba None."""
    m = _RAKTAS.match(re.sub(r"\s+", "", str(raktas or "")).upper())
    if not m or _kontrole(m.group(1), m.group(2)) != m.group(3):
        return None
    return _KODAI[m.group(1)]


# ------------------------------------------------------------------ būsena
def _dabartinis(d):
    """Galiojantis planas: pasibaigęs mokamas planas tampa nemokamu."""
    p = d.get("planas") if d.get("planas") in PLANAI else "nemokamas"
    if p != "nemokamas":
        try:
            if datetime.date.fromisoformat(d.get("galioja_iki") or "") < _siandien():
                return "nemokamas"
        except ValueError:
            return "nemokamas"
    return p


def _skaitikliai(d):
    """Skaitikliai su šiandienos data: nauja diena / savaitė / 30 d. laikotarpis - nuliai."""
    s = d.get("skaitikliai") if isinstance(d.get("skaitikliai"), dict) else {}
    diena = _siandien()
    sav = "%d-W%02d" % diena.isocalendar()[:2]
    if s.get("diena") != diena.isoformat():
        s["diena"], s["klausimai_dienos"] = diena.isoformat(), 0
    if s.get("savaite") != sav:
        s["savaite"], s["patikros_savaites"] = sav, 0
    try:
        nuo = datetime.date.fromisoformat(s.get("laikotarpio_pradzia") or "")
    except ValueError:
        nuo = None
    if not nuo or (diena - nuo).days >= 30:
        s["laikotarpio_pradzia"], s["klausimai_30d"] = diena.isoformat(), 0
    for k in ("klausimai_dienos", "patikros_savaites", "klausimai_30d"):
        s[k] = int(s.get(k) or 0)
    d["skaitikliai"] = s
    return s


def viesas(aplankas):
    """Planas sąsajai: kas galioja, kiek liko, kainos."""
    with _UZRAKTAS:
        d = _skaityti(aplankas)
        p = _dabartinis(d)
        s = _skaitikliai(d)
    P = PLANAI[p]
    liko = {}
    if P["klausimai_dienai"]:
        liko["klausimai_dienai"] = max(0, P["klausimai_dienai"] - s["klausimai_dienos"])
    if P["patikros_savaitei"]:
        liko["patikros_savaitei"] = max(0, P["patikros_savaitei"] - s["patikros_savaites"])
    if P["klausimai_30d"]:
        liko["klausimai_30d"] = max(0, P["klausimai_30d"] - s["klausimai_30d"])
    pasibaige = d.get("planas") in MOKAMI and p == "nemokamas"
    return {"planas": p, "pavadinimas": P["pavadinimas"], "mokamas": p in MOKAMI,
            "galioja_iki": d.get("galioja_iki") if p in MOKAMI else "", "pasibaige": pasibaige,
            "naudota": {"klausimai_dienos": s["klausimai_dienos"], "patikros_savaites": s["patikros_savaites"],
                        "klausimai_30d": s["klausimai_30d"]},
            "ribos": {k: P[k] for k in ("klausimai_dienai", "patikros_savaitei", "klausimai_30d")},
            "liko": liko,
            "planai": [{"id": k, "pavadinimas": v["pavadinimas"], "kaina": v["kaina"], "laikotarpis": v["laikotarpis"]}
                       for k, v in PLANAI.items()]}


def galima(aplankas, patikra=False):
    """None - galima klausti; kitaip AI klaidos pranešimas (kodas „riba“)."""
    with _UZRAKTAS:
        d = _skaityti(aplankas)
        p = _dabartinis(d)
        s = _skaitikliai(d)
    P = PLANAI[p]
    if P["klausimai_dienai"] and s["klausimai_dienos"] >= P["klausimai_dienai"]:
        return tr(f"Šiandien jau uždavei {P['klausimai_dienai']} nemokamų klausimų. Rytoj vėl galėsi klausti, "
                  "o su Studento planu - be dienos ribos.",
                  f"You've used today's {P['klausimai_dienai']} free questions. You can ask again tomorrow, "
                  "or without a daily limit on the Student plan.")
    if patikra and P["patikros_savaitei"] and s["patikros_savaites"] >= P["patikros_savaitei"]:
        return tr(f"Šią savaitę jau panaudojai {P['patikros_savaitei']} nemokamas darbo patikras. „Dėstytojo akis“ be AI "
                  "veikia ir toliau, o su Studento planu patikrų skaičius neribojamas.",
                  f"You've used this week's {P['patikros_savaitei']} free work checks. „Tutor's eye“ without AI still works, "
                  "and the Student plan has unlimited checks.")
    if P["klausimai_30d"] and s["klausimai_30d"] >= P["klausimai_30d"]:
        return tr(f"Pasiekta sąžiningo naudojimo riba - {P['klausimai_30d']} klausimų per 30 dienų. Ji atsinaujins "
                  "kito laikotarpio pradžioje.",
                  f"You've reached the fair-use limit of {P['klausimai_30d']} questions per 30 days. It resets "
                  "at the start of the next period.")
    return None


def skaiciuoti(aplankas, patikra=False):
    """Po sėkmingo AI atsakymo: +1 klausimas (ir +1 patikra)."""
    with _UZRAKTAS:
        d = _skaityti(aplankas)
        s = _skaitikliai(d)
        s["klausimai_dienos"] += 1
        s["klausimai_30d"] += 1
        if patikra:
            s["patikros_savaites"] += 1
        _rasyti(aplankas, d)


def aktyvuoti(aplankas, raktas):
    """Bandomasis raktas -> mokamas planas nuo šiandien. Grąžina (ok, pranešimas)."""
    p = tikrinti_rakta(raktas)
    if not p:
        return False, tr("Raktas netinka. Patikrink, ar nukopijavai visą: MONGE-...-....-....",
                         "The key doesn't work. Check that you copied all of it: MONGE-...-....-....")
    with _UZRAKTAS:
        d = _skaityti(aplankas)
        d["planas"] = p
        d["galioja_iki"] = (_siandien() + datetime.timedelta(days=PLANAI[p]["dienos"])).isoformat()
        d["rakto_pabaiga"] = re.sub(r"\s+", "", raktas).upper()[-4:]
        d["aktyvuota"] = _siandien().isoformat()
        _skaitikliai(d)["laikotarpio_pradzia"] = _siandien().isoformat()
        d["skaitikliai"]["klausimai_30d"] = 0
        _rasyti(aplankas, d)
    return True, tr(f"Planas „{PLANAI[p]['pavadinimas']}“ įjungtas.", f"The „{PAVADINIMAI_EN[p]}“ plan is on.")


def nemokamas(aplankas):
    """Grįžti į nemokamą planą (bandymui)."""
    with _UZRAKTAS:
        d = _skaityti(aplankas)
        d["planas"], d["galioja_iki"] = "nemokamas", ""
        _rasyti(aplankas, d)


def nunulinti(aplankas):
    """Bandymui: skaitikliai iš naujo."""
    with _UZRAKTAS:
        d = _skaityti(aplankas)
        d.pop("skaitikliai", None)
        _skaitikliai(d)
        _rasyti(aplankas, d)
