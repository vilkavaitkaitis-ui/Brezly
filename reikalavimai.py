"""
Kurso reikalavimai (bandomoji versija 2.4): studentas įkelia dėstytojo reikalavimų lapą (nuotrauką, PDF arba tekstą),
Monge paverčia jį patikrinamų taisyklių sąrašu, o AI tikrina darbą pirmiausia pagal jį.

Duomenys - tik šiame kompiuteryje: Dokumentai\\<programa>\\reikalavimai\\<programa>.json
  {"pavadinimas", "saltinis": "nuotrauka"|"pdf"|"tekstas", "data", "taisykles": [{"tekstas", "kas": "ai"|"studentas"}]}
"""

import json
import os
import re
import threading
import time

import programos
from vertimas import tr

MAKS_TAISYKLIU = 30
MAKS_ILGIS = 240
_UZRAKTAS = threading.RLock()

ISTRAUKIMO_INSTRUKCIJA = (
    "Tu padedi studentui susidaryti dėstytojo reikalavimų sąrašą. Pridėtas failas - kurso ar užduoties reikalavimų lapas "
    "(nuotrauka arba PDF). Ištrauk iš jo TIK patikrinamus brėžinio ar modelio reikalavimus (formatas, rėmelis, kampinis įrašas, "
    "šriftas ir jo aukštis, sluoksniai, linijų tipai ir storiai, masteliai, matmenys, vaizdai, pjūviai, failo pavadinimas, "
    "spausdinimas). Kiekvienas reikalavimas - vienas trumpas sakinys su konkrečiais skaičiais, jei jie yra. "
    "Nesugalvok nieko, ko lape nėra. Neįrašyk terminų, balų ir organizacinių dalykų.\n"
    "Atsakyk TIK JSON, be jokio kito teksto: {\"pavadinimas\": \"trumpas lapo pavadinimas\", \"taisykles\": [\"...\", \"...\"]} "
    f"(daugiausia {MAKS_TAISYKLIU} taisyklių). Jei lapas neįskaitomas arba reikalavimų nėra - {{\"pavadinimas\": \"\", \"taisykles\": []}}.")


def _kelias(aplankas, programa):
    return os.path.join(aplankas, "reikalavimai", f"{programa}.json")


def gauti(aplankas, programa):
    """Programos reikalavimai arba None."""
    try:
        with open(_kelias(aplankas, programa), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("taisykles"), list):
        return None
    d["taisykles"] = [t for t in d["taisykles"] if isinstance(t, dict) and str(t.get("tekstas") or "").strip()]
    return d


def _rasyti(aplankas, programa, d):
    kelias = _kelias(aplankas, programa)
    os.makedirs(os.path.dirname(kelias), exist_ok=True)
    laikinas = kelias + ".tmp"
    with open(laikinas, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(laikinas, kelias)


def _svarus(t):
    t = str(t or "").replace("**", "")
    t = re.sub(r"^\s*(?:[-*•–]|\d{1,2}[.)])\s*", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:MAKS_ILGIS]


def is_teksto(tekstas):
    """Įklijuotas tekstas -> taisyklės (po vieną eilutę; tuščios ir per trumpos praleidžiamos)."""
    eil = []
    for e in str(tekstas or "").replace("\r", "").split("\n"):
        t = _svarus(e)
        if len(t) >= 4 and t not in eil:
            eil.append(t)
    return eil[:MAKS_TAISYKLIU]


def is_ai_atsakymo(tekstas):
    """AI atsakymas (JSON, kartais su ```json ... ```) -> (pavadinimas, taisyklės). Nepavyko - (None, [])."""
    s = str(tekstas or "")
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None, []
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return None, []
    if not isinstance(d, dict):
        return None, []
    taisykles = []
    for t in d.get("taisykles") or []:
        t = _svarus(t)
        if len(t) >= 4 and t not in taisykles:
            taisykles.append(t)
    return _svarus(d.get("pavadinimas"))[:80], taisykles[:MAKS_TAISYKLIU]


def issaugoti(aplankas, programa, taisykles, pavadinimas="", saltinis="tekstas", kas="studentas"):
    d = {"pavadinimas": (pavadinimas or tr("Kurso reikalavimai", "Course requirements"))[:80], "saltinis": saltinis,
         "data": time.strftime("%Y-%m-%d"), "taisykles": [{"tekstas": t, "kas": kas} for t in taisykles[:MAKS_TAISYKLIU]]}
    with _UZRAKTAS:
        _rasyti(aplankas, programa, d)
    return d


def prideti(aplankas, programa, tekstas):
    t = _svarus(tekstas)
    if len(t) < 4:
        return None
    with _UZRAKTAS:
        d = gauti(aplankas, programa) or {"pavadinimas": tr("Kurso reikalavimai", "Course requirements"), "saltinis": "tekstas",
                                           "data": time.strftime("%Y-%m-%d"), "taisykles": []}
        if len(d["taisykles"]) >= MAKS_TAISYKLIU:
            return None
        d["taisykles"].append({"tekstas": t, "kas": "studentas"})
        _rasyti(aplankas, programa, d)
    return d


def trinti(aplankas, programa, nr):
    """nr - nuo 1. Grąžina reikalavimus arba None."""
    with _UZRAKTAS:
        d = gauti(aplankas, programa)
        if not d or not 1 <= nr <= len(d["taisykles"]):
            return None
        d["taisykles"].pop(nr - 1)
        _rasyti(aplankas, programa, d)
    return d


def istrinti(aplankas, programa):
    with _UZRAKTAS:
        try:
            os.remove(_kelias(aplankas, programa))
        except OSError:
            pass


def tekstas_ai(aplankas, programa):
    """Reikalavimai AI instrukcijai (tuščia, jei neįkelti)."""
    d = gauti(aplankas, programa)
    if not d or not d["taisykles"]:
        return ""
    return (f"KURSO REIKALAVIMAI ({programos.pavadinimas(programa)}, „{d['pavadinimas']}“) - studentas juos įkėlė iš dėstytojo lapo. "
            "Tikrindamas darbą pirmiausia remkis jais: kiekvienam pasakyk, ar įvykdytas, ar ne, ar to negali patikrinti. "
            "Jei jie prieštarauja bendroms taisyklėms - galioja dėstytojo:\n"
            + "\n".join(f"{n}. {t['tekstas']}" for n, t in enumerate(d["taisykles"], 1)))
