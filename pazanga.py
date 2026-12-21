"""
Monge mokymosi kelias (2.3): temų pažanga, pokalbis tarp paleidimų ir užduoties planas (varnelių sąrašas).

Duomenys - tik šiame kompiuteryje, Dokumentai\\Monge\\:
  pazanga.json                      {programa: {"temos": {id: {"ismokta", "kas", "data"}}, "dabartine": id}}
  pokalbiai\\<programa>.json         {"zinutes": [...], "uzduotis": {vardas, tipas, failas}, "planas": {...}}
  pokalbiai\\nuotraukos\\*.jpg        lango nuotraukos, kurias studentas siuntė su klausimu
  pokalbiai\\uzduotys\\<programa>.*   paskutinė įkelta užduotis (PDF ar nuotrauka)

AI atsakyme gali būti žymės (Monge jas išima iš teksto):
  [[tema ID]]               - dabar mokoma tema (iš jos „Tęsti“)
  [[ismokta ID]]            - studentas temą išmoko (teisingai atliko jos užduotis)
  [[planas | pavadinimas]]  - po jos einantys numeruoti žingsniai tampa varnelių sąrašu
  [[atlikta N]]             - plano N-tas žingsnis patikrintas ir atliktas (galima „1, 2“)
"""

import base64
import json
import os
import re
import threading
import time

import programos

MAKS_SAUGOMA = 60           # tiek paskutinių žinučių lieka pokalbyje (senų nuotraukų failai trinami)
MAKS_PLANO = 12             # daugiausia plano žingsnių
_UZRAKTAS = threading.RLock()
_POKALBIAI = {}             # (aplankas, programa) -> pokalbis atmintyje
_PLETINIAI = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}

_ZYME = re.compile(r"\[\[\s*(tema|ismokta|išmokta|planas|atlikta)\b([^\]]*)\]\]", re.I)
_NUMERIS = re.compile(r"^\s*(\d{1,2})[.)]\s+(.+?)\s*$")


# ------------------------------------------------------------------ failai
def _skaityti(kelias, numatyta):
    try:
        with open(kelias, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, type(numatyta)) else numatyta
    except (OSError, ValueError):
        return numatyta


def _rasyti(kelias, d):
    os.makedirs(os.path.dirname(kelias), exist_ok=True)
    laikinas = kelias + ".tmp"
    with open(laikinas, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(laikinas, kelias)


def _pokalbiu_aplankas(aplankas):
    return os.path.join(aplankas, "pokalbiai")


def _temos(programa):
    return programos.PROGRAMOS[programa]["temos"]


def _tema_id(programa, zodis):
    """ID arba pavadinimas -> temos ID (nežinoma - None)."""
    z = str(zodis or "").strip().strip("\"'„“”|").strip().lower()
    for i, p, _ in _temos(programa):
        if z in (i, p.lower()):
            return i
    return None


# ------------------------------------------------------------------ pažanga
def _pazanga(aplankas):
    return _skaityti(os.path.join(aplankas, "pazanga.json"), {})


def _prog(d, programa):
    p = d.setdefault(programa, {})
    if not isinstance(p.get("temos"), dict):
        p["temos"] = {}
    return p


def pazymeti(aplankas, programa, tema, ismokta=True, kas="studentas"):
    """Tema pažymima išmokta arba ne. kas - „ai“ arba „studentas“."""
    tema = _tema_id(programa, tema)
    if not tema:
        return False
    with _UZRAKTAS:
        d = _pazanga(aplankas)
        _prog(d, programa)["temos"][tema] = {"ismokta": bool(ismokta), "kas": kas if kas in ("ai", "studentas", "testas") else "studentas",
                                             "data": time.strftime("%Y-%m-%d")}
        _rasyti(os.path.join(aplankas, "pazanga.json"), d)
    return True


def laukia_testo(aplankas, programa, tema, taip=True):
    """2.4: AI mano, kad tema išmokta - laukiama mini testo (tema dar nepažymima)."""
    tema = _tema_id(programa, tema)
    if not tema:
        return False
    with _UZRAKTAS:
        d = _pazanga(aplankas)
        T = _prog(d, programa)["temos"]
        if (T.get(tema) or {}).get("ismokta"):
            return False                    # jau išmokta - testo nereikia
        T[tema] = {**(T.get(tema) or {}), "ismokta": False, "testas": bool(taip)}
        _rasyti(os.path.join(aplankas, "pazanga.json"), d)
    return True


def dabartine(aplankas, programa, tema):
    tema = _tema_id(programa, tema)
    if not tema:
        return False
    with _UZRAKTAS:
        d = _pazanga(aplankas)
        _prog(d, programa)["dabartine"] = tema
        _rasyti(os.path.join(aplankas, "pazanga.json"), d)
    return True


def viesa(aplankas, programa):
    """Pažanga sąsajai: temos eilės tvarka su varnelėmis ir „Tęsti“ tema."""
    p = _pazanga(aplankas).get(programa) or {}
    T = p.get("temos") if isinstance(p.get("temos"), dict) else {}
    temos = [{"id": i, "pavadinimas": pav, "ismokta": bool((T.get(i) or {}).get("ismokta")), "kas": (T.get(i) or {}).get("kas", "")}
             | ({"testas": True} if (T.get(i) or {}).get("testas") and not (T.get(i) or {}).get("ismokta") else {})
             for i, pav, _ in _temos(programa)]
    dab = p.get("dabartine") if _tema_id(programa, p.get("dabartine")) else None
    if dab and next(t for t in temos if t["id"] == dab)["ismokta"]:   # dabartinė išmokta - siūlom kitą neišmoktą
        po = [t for t in temos[[t["id"] for t in temos].index(dab) + 1:] if not t["ismokta"]]
        dab = po[0]["id"] if po else None
    return {"temos": temos, "dabartine": dab, "ismokta": sum(t["ismokta"] for t in temos), "is_viso": len(temos)}


def tekstas_ai(aplankas, programa, planas=None):
    """Kas jau išmokta ir užduoties planas - AI instrukcijai."""
    v = viesa(aplankas, programa)
    ism = [t["pavadinimas"] for t in v["temos"] if t["ismokta"]]
    eil = [f"STUDENTO PAŽANGA ({programos.pavadinimas(programa)}): išmokta {v['ismokta']} iš {v['is_viso']} temų"
           + (f" - {', '.join(ism)}." if ism else ".")]
    if v["dabartine"]:
        eil.append("Dabar mokosi: " + next(t["pavadinimas"] for t in v["temos"] if t["id"] == v["dabartine"]) + ".")
    laukia = [t["pavadinimas"] for t in v["temos"] if t.get("testas")]
    if laukia:
        eil.append("Laukia mini testo (studentas dar neatsakė į klausimus): " + ", ".join(laukia) + ".")
    if planas and planas.get("punktai"):
        eil.append(f"UŽDUOTIES PLANAS „{planas.get('pavadinimas') or 'užduotis'}“ (varnelių sąrašas Monge šone):\n" + "\n".join(
            f"{n}. [{'x' if p.get('atlikta') else ' '}] {p['tekstas']}" for n, p in enumerate(planas["punktai"], 1)))
    return "\n".join(eil)


# ------------------------------------------------------------------ AI žymės
def _plano_punktai(eilutes):
    punktai = []
    for e in eilutes:
        m = _NUMERIS.match(e)
        if m:
            t = re.sub(r"\*\*|`", "", m.group(2)).strip()
            if t and len(punktai) < MAKS_PLANO:
                punktai.append({"tekstas": t[:200], "atlikta": False, "kas": ""})
        elif e.strip() and punktai:
            break
    return punktai


def istraukti(tekstas, programa, uzduotis_ikelta=False, uzduoties_vardas=""):
    """AI atsakymas -> (tekstas be žymių, įvykiai {tema, ismokta[], planas|None, atlikta[]}).
    uzduotis_ikelta - su šiuo klausimu įkelta užduotis: jei AI nepadėjo [[planas]], planu tampa pirmas numeruotas sąrašas (≥3)."""
    ivykiai = {"tema": None, "ismokta": [], "planas": None, "atlikta": []}
    eilutes = (tekstas or "").split("\n")
    svarios, plano_nuo, plano_pav = [], None, ""
    for e in eilutes:
        rado = list(_ZYME.finditer(e))
        for m in rado:
            rus, vidus = m.group(1).lower().replace("š", "s"), m.group(2).strip()
            if rus == "tema":
                ivykiai["tema"] = _tema_id(programa, vidus) or ivykiai["tema"]
            elif rus == "ismokta":
                t = _tema_id(programa, vidus)
                if t and t not in ivykiai["ismokta"]:
                    ivykiai["ismokta"].append(t)
            elif rus == "atlikta":
                ivykiai["atlikta"] += [int(x) for x in re.findall(r"\d{1,2}", vidus) if 0 < int(x) <= MAKS_PLANO]
            elif rus == "planas":
                plano_nuo, plano_pav = len(svarios), vidus.split("|", 1)[-1].strip().strip("\"'„“”")[:80]
        liko = _ZYME.sub("", e)
        if rado and not liko.strip():
            continue                        # eilutė buvo tik žymė
        svarios.append(liko.rstrip())
    if plano_nuo is not None:
        punktai = _plano_punktai(svarios[plano_nuo:])
        if punktai:
            ivykiai["planas"] = {"pavadinimas": plano_pav or uzduoties_vardas or "Užduotis", "punktai": punktai}
    elif uzduotis_ikelta:
        for i, e in enumerate(svarios):
            if _NUMERIS.match(e):
                punktai = _plano_punktai(svarios[i:])
                if len(punktai) >= 3:
                    ivykiai["planas"] = {"pavadinimas": uzduoties_vardas or "Užduotis", "punktai": punktai}
                break
    svarus = "\n".join(svarios)
    svarus = re.sub(r"[ \t]{2,}", " ", svarus)
    svarus = re.sub(r"\n{3,}", "\n\n", svarus).strip()
    ivykiai["atlikta"] = sorted(set(ivykiai["atlikta"]))
    return svarus, ivykiai


# ------------------------------------------------------------------ pokalbis
def _pok_kelias(aplankas, programa):
    return os.path.join(_pokalbiu_aplankas(aplankas), f"{programa}.json")


def pokalbis(aplankas, programa):
    """Programos pokalbis (iš disko, vėliau - iš atminties). Grąžina tą patį objektą - keisti tik su uzraktas()."""
    raktas = (os.path.abspath(aplankas), programa)
    with _UZRAKTAS:
        if raktas not in _POKALBIAI:
            d = _skaityti(_pok_kelias(aplankas, programa), {})
            zin = [z for z in d.get("zinutes") or [] if isinstance(z, dict) and z.get("role") in ("user", "assistant")]
            pl = d.get("planas") if isinstance(d.get("planas"), dict) and d["planas"].get("punktai") else None
            uz = d.get("uzduotis") if isinstance(d.get("uzduotis"), dict) else None
            _POKALBIAI[raktas] = {"zinutes": zin[-MAKS_SAUGOMA:], "planas": pl, "uzduotis": uz}
        return _POKALBIAI[raktas]


def uzraktas():
    return _UZRAKTAS


def pamirsti_atminti():
    """Tik atmintis (testams, programos paleidimas iš naujo) - diske lieka."""
    with _UZRAKTAS:
        _POKALBIAI.clear()


def _issaugoti_faila(aplankas, poaplankis, vardas, duomenys_b64):
    kelias = os.path.join(_pokalbiu_aplankas(aplankas), poaplankis, vardas)
    os.makedirs(os.path.dirname(kelias), exist_ok=True)
    with open(kelias, "wb") as f:
        f.write(base64.b64decode(duomenys_b64))
    return f"{poaplankis}/{vardas}"


def _skaityti_faila(aplankas, santykinis):
    if not santykinis or ".." in santykinis:
        return None
    try:
        with open(os.path.join(_pokalbiu_aplankas(aplankas), *santykinis.split("/")), "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return None


def issaugoti_nuotrauka(aplankas, programa, tipas, duomenys_b64):
    """Lango nuotrauka -> failas pokalbio aplanke; grąžina santykinį kelią."""
    vardas = f"{programa}_{time.strftime('%Y%m%d_%H%M%S')}_{int(time.time() * 1000) % 1000:03d}{_PLETINIAI.get(tipas, '.jpg')}"
    return _issaugoti_faila(aplankas, "nuotraukos", vardas, duomenys_b64)


def issaugoti_uzduoti(aplankas, programa, p):
    """Įkelta užduotis ({vardas, tipas, duomenys}) -> failas; pokalbyje lieka tik nuoroda."""
    santykinis = _issaugoti_faila(aplankas, "uzduotys", programa + _PLETINIAI.get(p["tipas"], ".bin"), p["duomenys"])
    return {"vardas": p.get("vardas") or "", "tipas": p["tipas"], "failas": santykinis}


def uzduoties_failas(aplankas, uz):
    """Išsaugota užduotis -> {vardas, tipas, duomenys} AI siuntimui arba None."""
    if not uz:
        return None
    if uz.get("duomenys"):
        return uz
    d = _skaityti_faila(aplankas, uz.get("failas"))
    return {"vardas": uz.get("vardas") or "", "tipas": uz.get("tipas") or "", "duomenys": d} if d else None


def rasyti(aplankas, programa):
    """Įrašo pokalbį į diską; senų žinučių nuotraukas ištrina."""
    with _UZRAKTAS:
        b = pokalbis(aplankas, programa)
        if len(b["zinutes"]) > MAKS_SAUGOMA:
            senos, b["zinutes"] = b["zinutes"][:-MAKS_SAUGOMA], b["zinutes"][-MAKS_SAUGOMA:]
            likusios = {z.get("ekranas") for z in b["zinutes"]}
            for z in senos:
                e = z.get("ekranas")
                if e and e not in likusios and ".." not in e:
                    try:
                        os.remove(os.path.join(_pokalbiu_aplankas(aplankas), *e.split("/")))
                    except OSError:
                        pass
        uz = dict(b["uzduotis"]) if b["uzduotis"] else None
        if uz:
            uz.pop("duomenys", None)
        _rasyti(_pok_kelias(aplankas, programa), {"zinutes": b["zinutes"], "planas": b["planas"], "uzduotis": uz})


def isvalyti(aplankas, programa):
    """„Naujas pokalbis“: žinutės, planas, užduotis ir jų failai. Pažanga lieka."""
    with _UZRAKTAS:
        b = pokalbis(aplankas, programa)
        failai = [z.get("ekranas") for z in b["zinutes"] if z.get("ekranas")] + ([b["uzduotis"].get("failas")] if b["uzduotis"] else [])
        b.update({"zinutes": [], "planas": None, "uzduotis": None})
        for e in failai:
            if e and ".." not in e:
                try:
                    os.remove(os.path.join(_pokalbiu_aplankas(aplankas), *e.split("/")))
                except OSError:
                    pass
        try:
            os.remove(_pok_kelias(aplankas, programa))
        except OSError:
            pass


def istrinti_viska(aplankas):
    """Nustatymai -> „Ištrinti pokalbius ir pažangą“."""
    import shutil
    with _UZRAKTAS:
        _POKALBIAI.clear()
        shutil.rmtree(_pokalbiu_aplankas(aplankas), ignore_errors=True)
        try:
            os.remove(os.path.join(aplankas, "pazanga.json"))
        except OSError:
            pass


def atlikta(aplankas, programa, nr, taip=True, kas="studentas"):
    """Plano žingsnis nr (nuo 1) pažymimas atliktu arba ne."""
    with _UZRAKTAS:
        b = pokalbis(aplankas, programa)
        pl = b["planas"]
        if not pl or not (0 < int(nr) <= len(pl["punktai"])):
            return False
        pl["punktai"][int(nr) - 1].update({"atlikta": bool(taip), "kas": kas if taip else ""})
        rasyti(aplankas, programa)
    return True


def istrinti_plana(aplankas, programa):
    with _UZRAKTAS:
        pokalbis(aplankas, programa)["planas"] = None
        rasyti(aplankas, programa)


def ai_istorija(aplankas, programa, kiek):
    """Paskutinės žinutės AI istorijai: tik tekstas, nuotraukos nesiunčiamos iš naujo."""
    with _UZRAKTAS:
        zin = pokalbis(aplankas, programa)["zinutes"][-kiek:]
    return [{"role": z["role"], "tekstas": z.get("ai") or z.get("tekstas") or ""} for z in zin]


def sasajai(aplankas, programa):
    """Pokalbis sąsajai atkurti: žinutės su nuotraukomis (data URL), planas, užduoties pavadinimas."""
    with _UZRAKTAS:
        b = pokalbis(aplankas, programa)
        zin, planas, uz = list(b["zinutes"]), b["planas"], b["uzduotis"]
    talpykla, isv = {}, []
    for z in zin:
        m = {"role": z["role"], "tekstas": z.get("tekstas") or ""}
        if z.get("priedas"):
            m["priedas"] = z["priedas"]
        if z.get("zymes"):
            m["zymes"] = z["zymes"]
        if z.get("ekranas"):
            if z["ekranas"] not in talpykla:
                d = _skaityti_faila(aplankas, z["ekranas"])
                talpykla[z["ekranas"]] = f"data:{z.get('ekrTipas') or 'image/jpeg'};base64,{d}" if d else None
            if talpykla[z["ekranas"]]:
                m["ekranas"] = talpykla[z["ekranas"]]
                m["ekrPav"] = z.get("ekrPav") or ""
        isv.append(m)
    return {"zinutes": isv, "planas": planas, "uzduotis": (uz or {}).get("vardas", "")}
