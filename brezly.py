"""
Monge - AI korepetitorius inžinerinėms programoms: AutoCAD, SOLIDWORKS, Inventor, Revit, Fusion.

Tu dirbi programoje pats, o Monge paaiškina, duoda užduotis, mato programos langą (Ctrl+Alt+K)
ir tikrina tavo darbą: AutoCAD brėžinį, SOLIDWORKS ir Inventor modelį, kitur - pagal ekrano nuotrauką.

Paleidimas: BREZLY.bat arba nuoroda "Monge".
Progresas saugomas: Dokumentai\\Monge\\progresas.json
"""

import contextlib
import datetime
import hashlib
import hmac
import io
import json
import re
import os
import platform
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
import zipfile

PROGRAMOS_APLANKAS = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
os.chdir(PROGRAMOS_APLANKAS)

import serveris as P            # noqa: E402  (serveris, langas, ryšys su AutoCAD)
import pamokos                  # noqa: E402
import vertimas                 # noqa: E402
from vertimas import tr         # noqa: E402
import praktika                 # noqa: E402
import issukiai                 # noqa: E402
import ai_tiekejai              # noqa: E402
import brezinio_santrauka       # noqa: E402
import destytojo_akis           # noqa: E402
import korepetitorius           # noqa: E402
import mini_testas              # noqa: E402
import pazanga                  # noqa: E402
import planai                   # noqa: E402
import reikalavimai             # noqa: E402
import programos                # noqa: E402
import jungtys                  # noqa: E402



def _naujienos():
    """naujienos.json: versijų naujienos (naujausia pirma) - langui „Kas naujo“."""
    try:
        with open(os.path.join(PROGRAMOS_APLANKAS, "naujienos.json"), encoding="utf-8") as f:
            return json.load(f)["versijos"]
    except (OSError, ValueError, KeyError):
        return []


NAUJIENOS = _naujienos()


def _versija():
    """versija.txt įrašo GitHub surinkimas pagal žymą (pvz. v0.9 -> 0.9). Be jo - naujausia iš naujienos.json + beta."""
    try:
        with open(os.path.join(PROGRAMOS_APLANKAS, "versija.txt"), encoding="utf-8") as f:
            v = f.read().strip().lstrip("vV")
        if v and v[0].isdigit():
            return v if " " in v else v + " beta"
    except OSError:
        pass
    return (NAUJIENOS[0]["versija"] if NAUJIENOS else "0") + " beta"


VERSIJA_BREZLY = _versija()
# Bandomoji versija („Monge Bandymas“): failas bandymas.txt šalia programos (įdeda tik bandomasis surinkimas) arba
# MONGE_BANDYMAS=1. Atskiras pavadinimas, duomenų aplankas ir prievadas - tikras Monge ir jo pokalbiai nepaliečiami.
BANDYMAS = os.environ.get("MONGE_BANDYMAS") == "1" or os.path.exists(os.path.join(PROGRAMOS_APLANKAS, "bandymas.txt"))
PROGRAMOS_VARDAS = "Monge Bandymas" if BANDYMAS else "Monge"
LANGO_PAVADINIMAS = PROGRAMOS_VARDAS
PRIEVADAS = 8742 if BANDYMAS else 8732
# Atnaujinimų aprašas (JSON: {"versija","zip","setup","pastabos"}). Tuščias - tikrinimas išjungtas.
def _atnaujinimu_url():
    if P.SUPAKUOTA or BANDYMAS:     # Store versiją atnaujina parduotuvė; bandomoji neatnaujinama į tikrą Monge
        return ""
    if os.environ.get("BREZLY_ATNAUJINIMAI"):
        return os.environ["BREZLY_ATNAUJINIMAI"]
    try:        # failas šalia programos: viena eilutė su adresu (pvz. GitHub atnaujinimai.json)
        with open(os.path.join(PROGRAMOS_APLANKAS, "atnaujinimai_url.txt"), encoding="utf-8") as f:
            u = f.read().strip()
        return u if u.startswith("https://") else ""
    except OSError:
        return ""


ATNAUJINIMU_URL = _atnaujinimu_url()
WINDOWS = sys.platform == "win32"


# ================================================================== duomenų aplankas
def dokumentu_aplankas():
    """Tikrasis „Dokumentai“ aplankas (ir kai jis perkeltas į OneDrive)."""
    if os.environ.get("BREZLY_DUOMENYS"):
        return os.environ["BREZLY_DUOMENYS"]
    if WINDOWS:
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return os.path.join(buf.value, PROGRAMOS_VARDAS)
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents", PROGRAMOS_VARDAS)


DUOM = dokumentu_aplankas()


def _ai_is_monge():
    """Bandomoji versija pirmą kartą pasiima AI nustatymus (ai.json) iš tikro Monge, kad nereikėtų iš naujo įvesti rakto.
    Pokalbiai, pažanga ir planas - atskiri."""
    if not BANDYMAS or os.environ.get("BREZLY_DUOMENYS") or os.path.exists(os.path.join(DUOM, "ai.json")):
        return
    senas = os.path.join(os.path.dirname(DUOM), "Monge", "ai.json")
    try:
        if os.path.exists(senas):
            os.makedirs(DUOM, exist_ok=True)
            shutil.copy2(senas, os.path.join(DUOM, "ai.json"))
    except OSError:
        pass


def _perkelti_is_brezly():
    """Monge - buvęs Brėžly: pirmą kartą paleidus perkeliami AI nustatymai ir pokalbiai iš Dokumentai\\Brezly
    (kad nereikėtų iš naujo įvesti rakto). Senas aplankas neliečiamas."""
    if os.environ.get("BREZLY_DUOMENYS") or os.path.isdir(DUOM) or BANDYMAS:
        return
    senas = os.path.join(os.path.dirname(DUOM), "Brezly")
    if not os.path.isdir(senas):
        return
    try:
        os.makedirs(DUOM, exist_ok=True)
        import shutil
        for v in os.listdir(senas):
            if v.lower().endswith(".json"):
                shutil.copy2(os.path.join(senas, v), os.path.join(DUOM, v))
    except Exception:
        pass


_perkelti_is_brezly()
_ai_is_monge()
PROGRESAS = os.path.join(DUOM, "progresas.json")
ZURNALAS = os.path.join(DUOM, "brezly.log")
# Kur programa rašo savo failus (klaida.txt, kūrėjo nustatymai): šalia programos, o MSIX pakete
# (programos aplankas tik skaitomas) - Dokumentai\Monge
RASOMAS_APLANKAS = DUOM if P.SUPAKUOTA else PROGRAMOS_APLANKAS
KLAIDOS_FAILAS = os.path.join(RASOMAS_APLANKAS, "klaida.txt")


def _aplankas():
    os.makedirs(DUOM, exist_ok=True)
    return DUOM


def rasyti_zurnala(tekstas):
    try:
        _aplankas()
        if os.path.exists(ZURNALAS) and os.path.getsize(ZURNALAS) > 400_000:
            os.replace(ZURNALAS, ZURNALAS + ".1")
        with open(ZURNALAS, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {tekstas}\n")
    except Exception:
        pass


def irasyti_atomiskai(kelias, tekstas):
    tmp = kelias + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekstas)
    if os.path.exists(kelias):
        shutil.copyfile(kelias, kelias + ".bak")
    os.replace(tmp, kelias)


# ================================================================== progresas faile
def progresas(duom):
    """GET - grąžina išsaugotą progresą; POST {S, nustatymai} - išsaugo."""
    if duom.get("S") is None and duom.get("nustatymai") is None:
        for kelias in (PROGRESAS, PROGRESAS + ".bak"):
            try:
                with open(kelias, encoding="utf-8") as f:
                    d = json.load(f)
                return {"ok": True, "yra": True, "S": d.get("S"), "nustatymai": d.get("nustatymai", {}),
                        "kelias": PROGRESAS}
            except FileNotFoundError:
                continue
            except Exception:
                rasyti_zurnala("Sugadintas progreso failas: " + kelias)
                continue
        return {"ok": True, "yra": False, "kelias": PROGRESAS}
    _aplankas()
    senas = {}
    try:
        with open(PROGRESAS, encoding="utf-8") as f:
            senas = json.load(f)
    except Exception:
        pass
    naujas = {"versija": VERSIJA_BREZLY, "irasyta": datetime.datetime.now().isoformat(timespec="seconds"),
              "S": duom.get("S", senas.get("S")),
              "nustatymai": {**senas.get("nustatymai", {}), **(duom.get("nustatymai") or {})}}
    irasyti_atomiskai(PROGRESAS, json.dumps(naujas, ensure_ascii=False, indent=1))
    return {"ok": True}


def _progreso_santrauka(S):
    S = S or {}
    return {"vardas": S.get("vardas", ""), "xp": int(S.get("xp") or 0),
            "zingsniai": sum(len(v) if isinstance(v, (list, dict)) else 0 for v in (S.get("atlikta") or {}).values()),
            "praktika": len(S.get("praktika") or {}), "zenkleliai": len(S.get("zenkleliai") or [])}


def destytojo_ataskaita(duom):
    """{vardas, html} -> Dokumentai\\Monge\\ataskaitos\\Brezly_destytojui_<vardas>_<data>.html, atidaroma naršyklėje."""
    html = str(duom.get("html") or "")
    if not html.startswith("<!doctype html>") or len(html) > 2_000_000:
        return {"ok": False, "klaida": "Netinkama ataskaita."}
    ap = os.path.join(_aplankas(), "ataskaitos")
    os.makedirs(ap, exist_ok=True)
    vardas = re.sub(r"[^\w-]+", "_", str(duom.get("vardas") or "studentas"))[:40]
    kelias = os.path.join(ap, f"Brezly_destytojui_{vardas}_{datetime.datetime.now():%Y%m%d_%H%M}.html")
    with open(kelias, "w", encoding="utf-8") as f:
        f.write(html)
    if WINDOWS:
        try:
            os.startfile(kelias)
        except Exception:
            rasyti_zurnala("Ataskaitos atidarymas: " + traceback.format_exc())
    return {"ok": True, "kelias": kelias}


def progresas_eksportuoti(_):
    """Progreso kopija perkėlimui: Dokumentai\\Monge\\perkelimas\\Brezly_progresas_<vardas>_<data>.json"""
    try:
        with open(PROGRESAS, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return {"ok": False, "klaida": tr("Progreso dar nėra - atlik bent vieną žingsnį.", "No progress yet - complete at least one step.")}
    ap = os.path.join(_aplankas(), "perkelimas")
    os.makedirs(ap, exist_ok=True)
    vardas = re.sub(r"[^\w-]+", "_", str((d.get("S") or {}).get("vardas") or "Brezly"))[:30]
    kelias = os.path.join(ap, f"Brezly_progresas_{vardas}_{datetime.datetime.now():%Y%m%d_%H%M}.json")
    d = {"brezly_progresas": 1, "eksportuota": datetime.datetime.now().isoformat(timespec="seconds"),
         "versija": VERSIJA_BREZLY, "S": d.get("S"), "nustatymai": d.get("nustatymai", {})}
    with open(kelias, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    if WINDOWS:
        try:
            subprocess.Popen(["explorer", "/select,", kelias])
        except Exception:
            pass
    return {"ok": True, "kelias": kelias, "santrauka": _progreso_santrauka(d["S"])}


def progresas_importuoti(duom):
    """{turinys: failo tekstas, patvirtinta: bool}. Be patvirtinimo - tik santrauka palyginimui.
    Prieš pakeičiant dabartinis progresas išsaugomas perkelimas\\pries_importa_<data>.json."""
    try:
        d = json.loads(duom.get("turinys") or "")
        S = d.get("S")
        if not isinstance(S, dict) or "xp" not in S:
            raise ValueError
    except (ValueError, AttributeError):
        return {"ok": False, "klaida": tr("Tai ne Monge progreso failas.", "This is not a Monge progress file.")}
    dabar = None
    try:
        with open(PROGRESAS, encoding="utf-8") as f:
            dabar = json.load(f)
    except (OSError, ValueError):
        pass
    if not duom.get("patvirtinta"):
        return {"ok": True, "failas": _progreso_santrauka(S), "dabar": _progreso_santrauka((dabar or {}).get("S")),
                "eksportuota": d.get("eksportuota", "")}
    if dabar:
        ap = os.path.join(_aplankas(), "perkelimas")
        os.makedirs(ap, exist_ok=True)
        with open(os.path.join(ap, f"pries_importa_{datetime.datetime.now():%Y%m%d_%H%M%S}.json"), "w", encoding="utf-8") as f:
            json.dump(dabar, f, ensure_ascii=False, indent=1)
    naujas = {"versija": VERSIJA_BREZLY, "irasyta": datetime.datetime.now().isoformat(timespec="seconds"),
              "S": S, "nustatymai": d.get("nustatymai") or (dabar or {}).get("nustatymai", {})}
    _aplankas()
    irasyti_atomiskai(PROGRESAS, json.dumps(naujas, ensure_ascii=False, indent=1))
    rasyti_zurnala(f"Progresas importuotas: {_progreso_santrauka(S)}")
    return {"ok": True}


# ================================================================== testavimo įrankiai (slaptažodis)
TESTAVIMO_FAILAS = os.path.join(RASOMAS_APLANKAS, "testavimas.json")
_TEST = {"zetonai": {}, "klaidos": 0, "uzrakinta_iki": 0.0}
ZETONO_GALIOJIMAS = 30 * 60      # s be veiklos - kūrėjo režimas užsirakina


def _zetonas_galioja(z, atnaujinti=True):
    t = _TEST["zetonai"].get(z or "")
    if t is None:
        return False
    if time.time() - t > ZETONO_GALIOJIMAS or _testavimo_nustatymai() is None:
        _TEST["zetonai"].pop(z, None)
        return False
    if atnaujinti:
        _TEST["zetonai"][z] = time.time()
    return True


def _testavimo_nustatymai():
    try:
        with open(TESTAVIMO_FAILAS, encoding="utf-8") as f:
            d = json.load(f)
        if d.get("maisa") and d.get("druska"):
            if d.get("kompiuteris") and d["kompiuteris"].lower() != platform.node().lower():
                return None             # kūrėjo režimas leidžiamas tik tam kompiuteriui
            return d
    except Exception:
        pass
    return None


def maisa(slaptazodis, druska, kartu=200_000):
    return hashlib.pbkdf2_hmac("sha256", slaptazodis.encode("utf-8"), bytes.fromhex(druska), kartu).hex()


def nustatyti_slaptazodi(slaptazodis, tik_siame=False):
    druska = secrets.token_hex(16)
    d = {"druska": druska, "kartu": 200_000, "maisa": maisa(slaptazodis, druska)}
    if tik_siame:
        d["kompiuteris"] = platform.node()
    with open(TESTAVIMO_FAILAS, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)


def testas_atrakinti(duom):
    nust = _testavimo_nustatymai()
    if not nust:
        return {"ok": False, "klaida": "Testavimo įrankiai šioje versijoje išjungti."}
    liko = _TEST["uzrakinta_iki"] - time.time()
    if liko > 0:
        return {"ok": False, "klaida": f"Per daug bandymų. Palauk {int(liko) + 1} s."}
    tikras = maisa(str(duom.get("slaptazodis", "")), nust["druska"], int(nust.get("kartu", 200_000)))
    if not hmac.compare_digest(tikras, nust["maisa"]):
        _TEST["klaidos"] += 1
        if _TEST["klaidos"] >= 5:
            _TEST["uzrakinta_iki"] = time.time() + 60
            _TEST["klaidos"] = 0
        time.sleep(0.4)
        return {"ok": False, "klaida": "Neteisingas slaptažodis."}
    _TEST["klaidos"] = 0
    zetonas = secrets.token_hex(16)
    _TEST["zetonai"][zetonas] = time.time()
    return {"ok": True, "zetonas": zetonas}


def testas_patikrinti(duom):
    return {"ok": True, "galioja": _zetonas_galioja(duom.get("zetonas"))}


def testas_uzrakinti(duom):
    _TEST["zetonai"].pop(duom.get("zetonas", ""), None)
    return {"ok": True}


# ================================================================== AutoCAD aplinka
def _registras(kelias):
    """Grąžina registro rakto poraktų sąrašą (HKLM ir HKCU)."""
    if not WINDOWS:
        return []
    import winreg
    rez = []
    for sakn in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            with winreg.OpenKey(sakn, kelias) as k:
                i = 0
                while True:
                    try:
                        rez.append(winreg.EnumKey(k, i)); i += 1
                    except OSError:
                        break
        except OSError:
            continue
    return rez


def _procesai():
    if not WINDOWS:
        return ""
    try:
        return P.dekoduoti(subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, timeout=5,
                                          creationflags=0x08000000).stdout).lower()
    except Exception:
        return ""


_APLINKA = {"laikas": 0, "duom": None}


def aplinka(_=None):
    """Kas įdiegta ir kas veikia: pilnas AutoCAD, AutoCAD LT."""
    if _APLINKA["duom"] and time.time() - _APLINKA["laikas"] < 30:
        return _APLINKA["duom"]
    pilnas = [v for v in _registras(r"SOFTWARE\Autodesk\AutoCAD") if v.startswith("R")]
    lt = [v for v in _registras(r"SOFTWARE\Autodesk\AutoCAD LT") if v.startswith("R")]
    pr = _procesai()
    d = {"ok": True, "windows": WINDOWS, "pilnas_idiegtas": bool(pilnas), "lt_idiegtas": bool(lt),
         "pilnas_veikia": '"acad.exe"' in pr, "lt_veikia": '"acadlt.exe"' in pr}
    _APLINKA.update(laikas=time.time(), duom=d)
    return d


_RYSIO_PRIEZASTIS = {"kodas": ""}
_LOKALE = {"b": None, "kalba": ""}


def busena(duom):
    if KUREJAS["imitacija"]:
        return {"ok": True, "prisijungta": True, "brezinys": "Imitacija.dwg", "laisvas": True, "imitacija": KUREJAS["imitacija"]}
    r = P.busena(duom)
    kodas = r.get("priezastis") or ""
    if kodas != _RYSIO_PRIEZASTIS["kodas"]:             # žurnale (ir klaidos ataskaitoje) - kodėl neprisijungia
        _RYSIO_PRIEZASTIS["kodas"] = kodas
        if kodas not in ("", "neatidarytas"):
            rasyti_zurnala(f"AutoCAD ryšys: {kodas} - {r.get('klaida', '')}")
    if r.get("prisijungta"):
        if r.get("uzimtas") or r.get("be_brezinio"):
            return r                # užimtam AutoCAD daugiau klausimų neužduodam
        try:
            b = P.BUSENA["darbas"].b
            if _LOKALE.get("b") is not b:           # AutoCAD kalba nesikeičia - klausiam kartą per prisijungimą
                _LOKALE.update(b=b, kalba=str(P.A.kartoti(lambda: b.doc.GetVariable("LOCALE"), bandymu=1)))
            r["kalba"] = _LOKALE["kalba"]
            r["laisvas"] = bool(P.A.kartoti(lambda: b.acad.GetAcadState().IsQuiescent, bandymu=1))
        except Exception:
            pass
        return r
    a = aplinka()
    r.update({k: a[k] for k in ("pilnas_idiegtas", "lt_idiegtas", "pilnas_veikia", "lt_veikia", "windows")})
    r["paleidziamas"] = _PALEIDIMAS["vyksta"]
    return r


_PALEIDIMAS = {"vyksta": False, "klaida": ""}


def paleisti_autocad(_):
    """Paleidžia AutoCAD atskiroje gijoje (užtrunka iki minutės), kad langas neužstrigtų."""
    if _PALEIDIMAS["vyksta"]:
        return {"ok": True, "vyksta": True}
    a = aplinka()
    if not a["pilnas_idiegtas"] and a["lt_idiegtas"]:
        return {"ok": False, "lt": True, "klaida": tr("Įdiegtas tik AutoCAD LT - jo programos valdyti negali.", "Only AutoCAD LT is installed - programs cannot control it.")}

    def darbas():
        _PALEIDIMAS.update(vyksta=True, klaida="")
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    P.A.prisijungti()
            finally:
                pythoncom.CoUninitialize()
        except Exception as e:
            _PALEIDIMAS["klaida"] = str(e)
            rasyti_zurnala("AutoCAD paleidimas: " + traceback.format_exc())
        finally:
            _PALEIDIMAS["vyksta"] = False
    threading.Thread(target=darbas, daemon=True).start()
    return {"ok": True, "vyksta": True}


# ================================================================== pamokos
def info(duom):
    kalba = vertimas.nustatyti((duom or {}).get("kalba") or "lt")
    return {"ok": True, "versija": VERSIJA_BREZLY, "kalba": kalba, "testavimas": _testavimo_nustatymai() is not None,
            "bandymas": BANDYMAS, "pavadinimas": PROGRAMOS_VARDAS,
            "funkcijos": funkcijos(),
            "langas": dict(P.LANGAS), "klavisai": KLAVISAI, "ekranas": P.darbo_sritis(),
            "atnaujinimai": bool(ATNAUJINIMU_URL), "duomenys": DUOM, "windows": WINDOWS,
            "praktika": praktika.sarasas(kalba), "issukiai": issukiai.sarasas(kalba),
            "naujienos": NAUJIENOS} | pamokos.viesai(kalba)


def _zingsnis(duom):
    pam = pamokos.pamoka(duom.get("pamoka"))
    nr = int(duom.get("zingsnis", 0))
    return pam["zingsniai"][nr]


# Automatinis tikrinimas kas 2 s: jei brėžinys nepasikeitė (tas pats „pirštų atspaudas“), viso brėžinio
# per AutoCAD neperskaitom - tik kas AUTO_PILNAS s (pakeitimai be naujų objektų, pvz. UNITS ar MOVE).
AUTO_PILNAS = 6.0
_AUTO = {"raktas": None, "pirstas": None, "laikas": 0.0, "rez": None}
LAUKIA = {"ok": True, "laukia": True}


def _brezinio_pirstas(b):
    """Pigus „ar kas pasikeitė“: keli COM kvietimai vietoj viso brėžinio. HANDSEED didėja su kiekvienu
    nauju objektu (linija, sluoksniu, stiliumi, lapu)."""
    doc = P.A.kartoti(lambda: b.acad.ActiveDocument, bandymu=1)
    return (doc.Name, doc.GetVariable("HANDSEED"), doc.ModelSpace.Count, doc.ActiveLayout.Name)


def tikrinti(duom):
    z = _zingsnis(duom)
    if KUREJAS["imitacija"]:
        return _imituotas_tikrinimas()
    if z["tikrinti"] is None:
        return {"ok": True, "teisingai": True, "pastabos": []}
    tyliai = bool(duom.get("tyliai"))
    raktas = (duom.get("pamoka"), duom.get("zingsnis"))
    if tyliai:                      # automatinis: niekada nelaukia užimto AutoCAD ir nieko nekuria
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                b = P.braizytojas(greitai=True)
            try:
                if not P.A.kartoti(lambda: b.acad.GetAcadState().IsQuiescent, bandymu=1):
                    return LAUKIA   # vyksta komanda - netrukdom
            except AttributeError:
                pass                # senas AutoCAD be GetAcadState
            pirstas = _brezinio_pirstas(b)
        except Exception:
            return LAUKIA           # AutoCAD užimtas arba nėra aktyvaus brėžinio
        _isiminti_pradzia((raktas[0], int(raktas[1] or 0)), str(pirstas[0]), pirstas[1])
        if (_AUTO["raktas"] == raktas and _AUTO["pirstas"] == pirstas and _AUTO["rez"] is not None
                and time.time() - _AUTO["laikas"] < AUTO_PILNAS):
            return {**_AUTO["rez"], "nepasikeite": True}
    else:                           # „Patikrinti“: užimto AutoCAD laukiam ~2 s, ne 10 s - tada paaiškinam
        with contextlib.redirect_stdout(io.StringIO()):
            b = P.braizytojas(bandymu=4)
    try:
        pastabos = z["tikrinti"](b)
    except Exception as e:
        if tyliai:
            return LAUKIA
        pastabos = [tr(f"Nepavyko perskaityti brėžinio: {e}. Ar AutoCAD'e nevykdoma kita komanda? Spausk Esc.", f"Couldn't read the drawing: {e}. Is another command running in AutoCAD? Press Esc.")]
    rez = {"ok": True, "teisingai": not pastabos, "pastabos": pastabos}
    if tyliai:
        _AUTO.update(raktas=raktas, pirstas=pirstas, laikas=time.time(), rez=rez)
    else:
        _AUTO["rez"] = None         # po rankinio tikrinimo automatinis vėl perskaito brėžinį
    return rez


def parodyti(duom):
    z = _zingsnis(duom)
    if KUREJAS["imitacija"]:
        return {"ok": True, "log": "(imitacija - AutoCAD nenaudojamas)"}
    if z["demo"] is None:
        return {"ok": False, "klaida": tr("Šiam žingsniui demonstracijos nėra - padaryk pagal aprašą.", "There is no demonstration for this step - follow the description.")}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        b = P.braizytojas()
        z["demo"](b)
        b.palaukti()
        try:
            P.A.kartoti(b.acad.ZoomExtents)
        except Exception:
            pass
    return {"ok": True, "log": buf.getvalue()}


# ------------------------------------------------------------------ „Kur klaida?“
# Žingsnio pradžioje įsimenam HANDSEED (kitą laisvą objekto numerį): viskas, kas nubraižyta šiame
# žingsnyje, turi didesnį numerį - nepavykus tikrinimui tai ir parodom AutoCAD'e.
_ZINGSNIO_PRADZIA = {}
AC_PAPER = 0                        # doc.ActiveSpace: 0 - lapas (Paper), 1 - Model


def _seed(b):
    return P.A.kartoti(lambda: b.acad.ActiveDocument.GetVariable("HANDSEED"), bandymu=2)


def _isiminti_pradzia(raktas, vardas, seed):
    """Pirmą kartą (ar kitame brėžinyje) - įsimenam; grįžus prie to paties žingsnio tame pačiame brėžinyje -
    paliekam seną, kad „Kur klaida?“ rodytų ir anksčiau nubraižytą."""
    if _ZINGSNIO_PRADZIA.get(raktas, (None,))[0] != vardas:
        _ZINGSNIO_PRADZIA[raktas] = (vardas, seed)


def zingsnio_pradzia(duom):
    """Atidarius žingsnį - įsimenam, nuo kurio objekto prasideda šio žingsnio braižymas."""
    if KUREJAS["imitacija"] or not P.BUSENA["darbas"].b:
        return {"ok": True}
    raktas = (duom.get("pamoka"), int(duom.get("zingsnis", 0)))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            b = P.braizytojas(greitai=True)
        _isiminti_pradzia(raktas, str(b.acad.ActiveDocument.Name), _seed(b))
    except Exception:
        pass                        # AutoCAD užimtas - įsiminsim per pirmą tikrinimą
    return {"ok": True}


def _naujesni(talpa, seed):
    """Objektai, kurių numeris (Handle) ne mažesnis už seed: [(obj, min, max)]."""
    riba, rez = int(seed, 16), []
    for i in range(P.A.kartoti(lambda: talpa.Count)):
        try:
            o = P.A.kartoti(lambda: talpa.Item(i))
            if int(o.Handle, 16) >= riba:
                mn, mx = o.GetBoundingBox()
                rez.append((o, tuple(mn), tuple(mx)))
        except Exception:
            continue
    return rez


def kur_klaida(duom):
    """Priartina ir paryškina AutoCAD'e tai, kas nubraižyta šiame žingsnyje (klaida greičiausiai ten)."""
    if KUREJAS["imitacija"]:
        return {"ok": True, "kiek": 0, "pranesimas": "(imitacija)"}
    raktas = (duom.get("pamoka"), int(duom.get("zingsnis", 0)))
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas(bandymu=4)
    doc = P.A.kartoti(lambda: b.acad.ActiveDocument)
    vardas, seed = _ZINGSNIO_PRADZIA.get(raktas, (None, None))
    if seed is None or vardas != str(doc.Name):
        return {"ok": True, "kiek": 0, "pranesimas": tr(
            "Nežinau, kada pradėjai šį žingsnį šiame brėžinyje. Atidaryk žingsnį iš naujo (← Pamoka → Tęsti) ir nubraižyk dar kartą.",
            "I don't know when you started this step in this drawing. Reopen the step (← Lesson → Continue) and draw it again.")}
    lape = P.A.kartoti(lambda: doc.ActiveSpace) == AC_PAPER
    cia = _naujesni(doc.PaperSpace if lape else doc.ModelSpace, seed)
    if not cia:
        kitur = _naujesni(doc.ModelSpace if lape else doc.PaperSpace, seed)
        if kitur:
            return {"ok": True, "kiek": 0, "pranesimas": tr(
                f"Šiame žingsnyje nubraižei {len(kitur)} objekt(-us), bet jie {'Model erdvėje' if lape else 'lape'} - ar ne ten braižei?",
                f"You drew {len(kitur)} object(s) in this step, but they are {'in Model space' if lape else 'on the sheet'} - wrong space?")}
        return {"ok": True, "kiek": 0, "pranesimas": tr(
            "Šiame žingsnyje AutoCAD'e dar nieko nenubraižei - pradėk nuo komandos, parodytos žingsnyje.",
            "You haven't drawn anything in AutoCAD in this step yet - start with the command shown in the step.")}
    x0, y0 = min(m[0] for _, m, _ in cia), min(m[1] for _, m, _ in cia)
    x1, y1 = max(m[0] for _, _, m in cia), max(m[1] for _, _, m in cia)
    pad = max(10.0, 0.15 * max(x1 - x0, y1 - y0))
    P.A.kartoti(lambda: b.acad.ZoomWindow(P.A.taskas(x0 - pad, y0 - pad), P.A.taskas(x1 + pad, y1 + pad)))
    for o, _, _ in cia:
        try:
            o.Highlight(True)
        except Exception:
            pass
    return {"ok": True, "kiek": len(cia)}


def mirkteleti(_):
    """Monge mirkteli užduočių juostoje (kai žingsnis atliktas, o langas už AutoCAD)."""
    if not WINDOWS:
        return {"ok": False}
    import win32gui
    h = _rasti_langa()
    if h:
        win32gui.FlashWindowEx(h, 2 | 12, 0, 0)     # FLASHW_TRAY | FLASHW_TIMERNOFG - kol langas neatsidurs priekyje
    return {"ok": bool(h)}


def naujas_brezinys(_):
    if KUREJAS["imitacija"]:
        return {"ok": True}
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas(brezinys=False)
        P.A.naujas_brezinys(b.acad, "acadiso.dwt")
        b.palaukti()
        b.kunas = None
    return {"ok": True}


# ================================================================== langas: kompaktiškas / įprastas
def _rasti_langa():
    import win32gui
    rasti = []

    def f(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetWindowText(h).startswith(LANGO_PAVADINIMAS):
            rasti.append(h)
    win32gui.EnumWindows(f, None)
    return rasti[0] if rasti else None


def _saugiai(f):
    try:
        f()
    except Exception:
        rasyti_zurnala("Spartieji klavišai: " + traceback.format_exc())


_ACAD_ISDESTYTAS = {"h": None, "buvo_max": False}


def _rasti_acad():
    """AutoCAD pagrindinis langas pagal pavadinimą („Autodesk AutoCAD 2025 - [Drawing1.dwg]“)."""
    import win32gui
    rasti = []

    def f(h, _):
        if win32gui.IsWindowVisible(h) and win32gui.GetParent(h) == 0:
            t = win32gui.GetWindowText(h)
            if t.startswith("Autodesk AutoCAD") or (t.startswith("AutoCAD") and " - [" in t):
                rasti.append(h)
    win32gui.EnumWindows(f, None)
    return rasti[0] if rasti else None


def _grazinti_acad():
    """Jei AutoCAD langą buvome sumažinę - grąžinam kaip buvo (išdidintą)."""
    import win32con
    import win32gui
    h = _ACAD_ISDESTYTAS["h"]
    if h and win32gui.IsWindow(h) and _ACAD_ISDESTYTAS["buvo_max"]:
        win32gui.ShowWindow(h, win32con.SW_MAXIMIZE)
    _ACAD_ISDESTYTAS.update(h=None, buvo_max=False)


def langas(duom):
    """{rezimas: 'kompaktiskas'|'mini'|'iprastas', acad: bool}
    kompaktiskas - Monge siauras dešinėje, AutoCAD užima likusią vietą kairėje (niekas neuždengta);
    mini - maža plaukiojanti kortelė apačioje dešinėje; iprastas - didelis langas pagal ekraną."""
    if not WINDOWS:
        return {"ok": False, "klaida": "Veikia tik Windows."}
    import win32api
    import win32con
    import win32gui
    h = _rasti_langa()
    if not h:
        return {"ok": False, "klaida": tr("Neradau Monge lango.", "Monge window not found.")}
    mon = win32api.GetMonitorInfo(win32api.MonitorFromWindow(h, win32con.MONITOR_DEFAULTTONEAREST))
    x0, y0, x1, y1 = mon["Work"]
    W, H = x1 - x0, y1 - y0
    if win32gui.IsIconic(h) or win32gui.GetWindowPlacement(h)[1] == win32con.SW_SHOWMAXIMIZED:
        win32gui.ShowWindow(h, win32con.SW_RESTORE)
    rez = duom.get("rezimas")
    acad_isdestytas = False
    if rez == "kompaktiskas":
        plotis = max(360, min(460, round(W * 0.3)))
        win32gui.SetWindowPos(h, win32con.HWND_TOPMOST, x1 - plotis, y0, plotis, H, win32con.SWP_SHOWWINDOW)
        if duom.get("acad", True):
            prog = duom.get("programa") if duom.get("programa") in programos.PROGRAMOS else "autocad"
            a = _rasti_acad() if prog == "autocad" else programos.lango_h(prog)
            if a:
                if _ACAD_ISDESTYTAS["h"] != a:
                    _ACAD_ISDESTYTAS.update(h=a, buvo_max=win32gui.GetWindowPlacement(a)[1] == win32con.SW_SHOWMAXIMIZED)
                if win32gui.IsIconic(a) or win32gui.GetWindowPlacement(a)[1] == win32con.SW_SHOWMAXIMIZED:
                    win32gui.ShowWindow(a, win32con.SW_RESTORE)
                win32gui.SetWindowPos(a, 0, x0, y0, W - plotis, H, win32con.SWP_NOZORDER | win32con.SWP_NOACTIVATE)
                acad_isdestytas = True
    elif rez == "mini":
        _grazinti_acad()
        w, hh = 360, max(250, min(330, H // 2))
        win32gui.SetWindowPos(h, win32con.HWND_TOPMOST, x1 - w - 12, y1 - hh - 12, w, hh, win32con.SWP_SHOWWINDOW)
    else:
        _grazinti_acad()
        w, hh = min(1280, int(W * 0.92)), min(860, int(H * 0.94))
        win32gui.SetWindowPos(h, win32con.HWND_NOTOPMOST, x0 + (W - w) // 2, y0 + (H - hh) // 2,
                              w, hh, win32con.SWP_SHOWWINDOW)
    return {"ok": True, "acad": acad_isdestytas}


# ================================================================== spartieji klavišai (veikia ir kai aktyvus AutoCAD)
IVYKIAI = {"n": 0, "sar": []}
KLAVISAI = {"veikia": [], "nepavyko": []}
_KLAVISU_SARASAS = [(1, "T", "tikrinti", "Ctrl+Alt+T"), (2, "M", "mini", "Ctrl+Alt+M"), (3, "B", "rodyti", "Ctrl+Alt+B"),
                    (4, "K", "ekranas", "Ctrl+Alt+K")]


def _ivykis(veiksmas, **duom):
    IVYKIAI["n"] += 1
    IVYKIAI["sar"] = (IVYKIAI["sar"] + [{**duom, "id": IVYKIAI["n"], "veiksmas": veiksmas}])[-20:]


def _rodyti_langa():
    try:
        import win32con
        import win32gui
        h = _rasti_langa()
        if h:
            if win32gui.IsIconic(h):
                win32gui.ShowWindow(h, win32con.SW_RESTORE)
            win32gui.SetForegroundWindow(h)
    except Exception:
        pass


def klavisu_gija():
    """RegisterHotKey + pranešimų ciklas atskiroje gijoje. Užimtas derinys - tiesiog praleidžiamas."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    for nr, raide, _, pav in _KLAVISU_SARASAS:
        if u.RegisterHotKey(None, nr, 0x0001 | 0x0002 | 0x4000, ord(raide)):     # Alt | Ctrl | NOREPEAT
            KLAVISAI["veikia"].append(pav)
        else:
            KLAVISAI["nepavyko"].append(pav)
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == 0x0312:                                                   # WM_HOTKEY
            veiksmas = {nr: v for nr, _, v, _ in _KLAVISU_SARASAS}.get(msg.wParam)
            if veiksmas == "rodyti":
                _rodyti_langa()
            elif veiksmas == "ekranas":
                _klaviso_ekranas()
            elif veiksmas:
                _ivykis(veiksmas)


def ivykiai(duom):
    nuo = int(duom.get("nuo", 0))
    return {"ok": True, "n": IVYKIAI["n"], "ivykiai": [e for e in IVYKIAI["sar"] if e["id"] > nuo]}


# ================================================================== pranešimas apie klaidą
def ataskaita(duom):
    """Sukuria ZIP su informacija apie klaidą Dokumentai\\Monge\\ataskaitos ir parodo jį."""
    ap = os.path.join(_aplankas(), "ataskaitos")
    os.makedirs(ap, exist_ok=True)
    kelias = os.path.join(ap, f"Brezly_ataskaita_{datetime.datetime.now():%Y%m%d_%H%M%S}.zip")
    sist = {"brezly": VERSIJA_BREZLY, "python": sys.version, "os": platform.platform(),
            "laikas": datetime.datetime.now().isoformat(timespec="seconds"), "aplinka": aplinka(),
            "atmestos_svetimos_uzklausos": dict(P.ATMESTA)}
    try:
        b = P.BUSENA["darbas"].b
        if b is not None:
            sist["autocad"] = str(P.A.kartoti(lambda: b.acad.Version, bandymu=2))
            sist["kalba"] = str(P.A.kartoti(lambda: b.doc.GetVariable("LOCALE"), bandymu=2))
    except Exception:
        pass
    with zipfile.ZipFile(kelias, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("aprasymas.txt", str(duom.get("aprasymas", "")).strip() or "(neaprašyta)")
        z.writestr("sistema.json", json.dumps(sist, ensure_ascii=False, indent=1))
        z.writestr("rodinys.json", json.dumps(duom.get("busena", {}), ensure_ascii=False, indent=1))
        for f in (ZURNALAS, ZURNALAS + ".1", PROGRESAS, KLAIDOS_FAILAS):
            if os.path.exists(f):
                z.write(f, os.path.basename(f))
    if WINDOWS:
        try:
            subprocess.Popen(["explorer", "/select,", kelias])
        except Exception:
            pass
    return {"ok": True, "kelias": kelias}


def js_klaida(duom):
    """Sąsajos (JavaScript) klaida -> brezly.log. Sąsaja siunčia ne daugiau kaip 20 skirtingų per paleidimą."""
    tekstas = " | ".join(str(duom.get(k, ""))[:1500] for k in ("zinute", "vieta", "rodinys", "deklas") if duom.get(k))
    rasyti_zurnala("Sąsajos klaida: " + tekstas.replace("\n", " ⏎ "))
    return {"ok": True}


def atidaryti_duomenis(_):
    _aplankas()
    if WINDOWS:
        os.startfile(DUOM)
    return {"ok": True, "kelias": DUOM}


# ================================================================== atnaujinimai
def _versija_sk(v):
    return tuple(int(x) for x in "".join(c if c.isdigit() or c == "." else " " for c in v).split()[0].split("."))


def _aprasas():
    """atnaujinimai.json iš GitHub Releases: {versija, setup, setup_sha256, zip, zip_sha256, pastabos}."""
    req = urllib.request.Request(ATNAUJINIMU_URL, headers={"User-Agent": "Brezly/" + VERSIJA_BREZLY, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read().decode("utf-8-sig"))


def _leistina_pradzia():
    """Iš kur leidžiama atsisiųsti atnaujinimą: tos pačios GitHub repozitorijos Releases (ar to paties aplanko)."""
    m = re.match(r"(https://github\.com/[^/]+/[^/]+/releases/)", ATNAUJINIMU_URL or "")
    return m.group(1) if m else (ATNAUJINIMU_URL or "").rsplit("/", 1)[0] + "/"


def _atsisiusti(url, kelias, sha256=""):
    """Atsisiunčia failą ir patikrina SHA-256 - sugadintas, pakeistas ar ne iš Monge Releases failas nediegiamas."""
    if not (isinstance(url, str) and url.startswith("https://") and url.startswith(_leistina_pradzia())):
        rasyti_zurnala(f"Atnaujinimas atmestas - svetimas adresas: {url!r}")
        raise ValueError(tr("Atnaujinimo adresas ne iš Monge - nediegiu. Atsisiųsk Monge iš oficialios svetainės.",
                            "The update address isn't Monge's - not installing. Download Monge from the official site."))
    if not re.fullmatch(r"[0-9a-fA-F]{64}", sha256 or ""):
        rasyti_zurnala("Atnaujinimas atmestas - nėra kontrolinės sumos")
        raise ValueError(tr("Atnaujinimas be kontrolinės sumos - nediegiu. Atsisiųsk Monge iš oficialios svetainės.",
                            "The update has no checksum - not installing. Download Monge from the official site."))
    req = urllib.request.Request(url, headers={"User-Agent": "Brezly/" + VERSIJA_BREZLY})
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=30) as r, open(kelias, "wb") as f:
        while True:
            b = r.read(1 << 16)
            if not b:
                break
            h.update(b); f.write(b)
    if h.hexdigest().lower() != sha256.lower():
        os.remove(kelias)
        raise ValueError(tr("Atsisiųstas failas sugadintas (nesutampa kontrolinė suma). Bandyk dar kartą vėliau.", "The downloaded file is damaged (checksum mismatch). Try again later."))


def atnaujinimai(_):
    if not ATNAUJINIMU_URL:
        return {"ok": True, "yra": False, "parduotuve": P.SUPAKUOTA}
    try:
        d = _aprasas()
    except Exception as e:
        return {"ok": False, "klaida": tr(f"Nepavyko patikrinti atnaujinimų ({e.__class__.__name__}). Ar yra internetas?", f"Couldn't check for updates ({e.__class__.__name__}). Are you online?")}
    yra = _versija_sk(d["versija"]) > _versija_sk(VERSIJA_BREZLY)
    return {"ok": True, "yra": yra, "versija": d["versija"], "pastabos": d.get("pastabos", ""), "dabartine": VERSIJA_BREZLY}


def atnaujinti(_):
    """Atsisiunčia ir įdiegia naują versiją. .exe versijai - diegimo programa tyliai, kitaip - ZIP failai."""
    if P.SUPAKUOTA:
        return {"ok": False, "klaida": tr("Šią versiją atnaujina Microsoft Store.", "This version is updated by Microsoft Store.")}
    d = _aprasas()
    if getattr(sys, "frozen", False):
        if not d.get("setup"):
            return {"ok": False, "klaida": tr("Naujoje versijoje nėra diegimo programos.", "The new version has no installer.")}
        kelias = os.path.join(tempfile.gettempdir(), "Brezly_Setup_naujas.exe")
        _atsisiusti(d["setup"], kelias, d.get("setup_sha256", ""))
        # /SILENT - rodoma tik eigos juosta; po diegimo Monge pasileidžia pats ([Run] skipifnotsilent)
        subprocess.Popen([kelias, "/SP-", "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"])
        P.BUSENA["veikia"] = False
        return {"ok": True, "budas": "setup"}
    if not d.get("zip"):
        return {"ok": False, "klaida": tr("Šiai versijai reikia įdiegti iš naujo - atsisiųsk Monge_Setup.exe.", "This version needs a fresh install - download Monge_Setup.exe.")}
    kelias = os.path.join(tempfile.gettempdir(), "brezly_atnaujinimas.zip")
    _atsisiusti(d["zip"], kelias, d.get("zip_sha256", ""))
    with zipfile.ZipFile(kelias) as z:
        for n in z.namelist():                     # plokšti failai + praktika/<failas>, sriftai/<failas>
            ap, _, vardas = n.partition("/")
            gilus = (ap in ("praktika", "sriftai", "paveiksleliai") and vardas and ".." not in n
                     and vardas.count("/") <= (1 if ap == "paveiksleliai" else 0))   # paveiksleliai/en/<failas>
            if (("/" in n and not gilus) or "\\" in n or n.startswith(".") or n in ("testavimas.json",)):
                continue
            if gilus:
                os.makedirs(os.path.dirname(os.path.join(PROGRAMOS_APLANKAS, n)), exist_ok=True)
            with z.open(n) as src, open(os.path.join(PROGRAMOS_APLANKAS, n + ".naujas"), "wb") as dst:
                shutil.copyfileobj(src, dst)
        for n in z.namelist():
            nauj = os.path.join(PROGRAMOS_APLANKAS, n + ".naujas")
            if os.path.exists(nauj):
                os.replace(nauj, os.path.join(PROGRAMOS_APLANKAS, n))
    os.remove(kelias)
    return {"ok": True, "budas": "zip", "perkrauti": True}


def perkrauti(_):
    """Paleidžia Monge iš naujo (po atnaujinimo)."""
    exe = sys.executable.replace("python.exe", "pythonw.exe")
    args = [exe] if getattr(sys, "frozen", False) else [exe, os.path.abspath(__file__)]
    env = dict(os.environ, BREZLY_BE_LANGO="1", BREZLY_PERKRAUNAMA="1")     # langas jau atidarytas - jis tik persikraus
    threading.Timer(1.5, lambda: subprocess.Popen(args, cwd=PROGRAMOS_APLANKAS, env=env)).start()
    P.BUSENA["veikia"] = False
    return {"ok": True}


# ================================================================== praktikos užduotys (0.8)
def praktika_atidaryti(duom):
    """kas: "ruosinys" (tuščias lapas braižymui) arba "pavyzdys" (atsakymas)."""
    uid = praktika._uzd(duom)
    kelias = praktika.paruosti(uid, duom.get("kas", "ruosinys"), DUOM)
    if KUREJAS["imitacija"]:
        return {"ok": True, "failas": os.path.basename(kelias)}
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas(brezinys=False)
        P.A.kartoti(lambda: b.acad.Documents.Open(kelias))
        b.kunas = None
        try:
            P.A.kartoti(b.acad.ZoomExtents)
        except Exception:
            pass
    return {"ok": True, "failas": os.path.basename(kelias)}


def praktika_pdf(duom):
    uid = praktika._uzd(duom)
    praktika.atidaryti_faila(praktika.failas(uid + ".pdf"))
    return {"ok": True}


def praktika_aplankas(_):
    praktika.atidaryti_faila(praktika.darbo_aplankas(DUOM))
    return {"ok": True}


def praktika_tikrinti(duom):
    uid = praktika._uzd(duom)
    if KUREJAS["imitacija"]:
        return _imituotas_tikrinimas()
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas()
    try:
        pastabos = praktika.tikrinti(uid, b, P.A.kartoti)
    except Exception as e:
        pastabos = [tr(f"Nepavyko perskaityti brėžinio: {e}. Ar AutoCAD'e nevykdoma kita komanda? Spausk Esc.", f"Couldn't read the drawing: {e}. Is another command running in AutoCAD? Press Esc.")]
    return {"ok": True, "teisingai": not pastabos, "pastabos": pastabos}


# ================================================================== brėžinio iššūkiai (1.5, bandomoji funkcija)
def issukis_pradeti(duom):
    """Naujas tuščias brėžinys ir komandų įrašymas peržiūrai."""
    uid = issukiai.issukis(duom.get("id"))["id"]
    if KUREJAS["imitacija"]:
        return {"ok": True, "imitacija": True}
    if duom.get("naujas", True):
        naujas_brezinys({})
    issukiai.IRASAS.pradeti(uid)
    rasyti_zurnala(f"Iššūkis pradėtas: {uid}")
    return {"ok": True}


def issukis_tikrinti(duom):
    uid = issukiai.issukis(duom.get("id"))["id"]
    sek = max(0.0, float(duom.get("sekundes") or 0))
    if KUREJAS["imitacija"]:
        if KUREJAS["imitacija"] != "gerai":
            return _imituotas_tikrinimas()
        faktai = {"tipai": {"AcDbLine": 4, "AcDbCircle": 2}, "tarpai": 1, "tarpas_maks": 0.18, "dubliai": 0, "apskritimai": {5.0: 2}}
        return {"ok": True, "teisingai": True, "pastabos": [],
                "perziura": issukiai.perziura(uid, issukiai.pavyzdinis_irasas(uid), faktai, sek)}
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas()
    try:
        pastabos, faktai = issukiai.tikrinti(uid, b, P.A.kartoti)
    except Exception as e:
        pastabos, faktai = [tr(f"Nepavyko perskaityti brėžinio: {e}. Ar AutoCAD'e nevykdoma kita komanda? Spausk Esc.", f"Couldn't read the drawing: {e}. Is another command running in AutoCAD? Press Esc.")], {}
    rez = {"ok": True, "teisingai": not pastabos, "pastabos": pastabos}
    if not pastabos:
        irasas = issukiai.IRASAS.sustabdyti() if issukiai.IRASAS.uid == uid else {"ivykiai": [], "budas": "nera"}
        if irasas.get("klaida"):
            rasyti_zurnala(f"Iššūkio komandų įrašymas ({irasas.get('budas')}): {irasas['klaida']}")
        rez["perziura"] = issukiai.perziura(uid, irasas, faktai, sek)
    return rez


def issukis_baigti(_):
    issukiai.IRASAS.sustabdyti()
    return {"ok": True}


# Kontrolinio testo užduotys AutoCAD'e (1.6). „matmenys“ - tame pačiame brėžinyje, kuriame nubraižyta plokštelė.
KT_UZDUOTYS = {
    "plokstele": {"issukis": "plokstele"},
    "matmenys": {"issukis": "plokstele", "matmenys": [("linijinis", 80), ("linijinis", 50), ("skersmuo", 10)]},
    "uzapvalinta": {"issukis": "uzapvalinta"},
}


def _kt_uzduotis(duom):
    uid = duom.get("id")
    if uid not in KT_UZDUOTYS:
        raise ValueError(tr("Nežinoma užduotis", "Unknown task"))
    return uid, KT_UZDUOTYS[uid]


def kt_uzduotis_pradeti(duom):
    uid, _ = _kt_uzduotis(duom)
    if KUREJAS["imitacija"]:
        return {"ok": True, "imitacija": True}
    if uid != "matmenys":
        naujas_brezinys({})
    rasyti_zurnala(f"Kontrolinio testo užduotis: {uid}")
    return {"ok": True}


def kt_uzduotis_tikrinti(duom):
    uid, u = _kt_uzduotis(duom)
    if KUREJAS["imitacija"]:
        return _imituotas_tikrinimas()
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas()
    try:
        pastabos, _ = issukiai.tikrinti(u["issukis"], b, P.A.kartoti)
        if "matmenys" in u:
            pastabos = ([tr("Šiame brėžinyje neradau plokštelės - pirma atlik užduotį „Plokštelė“ (matmenys dedami ant jos).",
                            "No plate found in this drawing - do the „Plate“ task first (the dimensions go on it).")]
                        if pastabos else issukiai.tikrinti_matmenis(b, u["matmenys"], P.A.kartoti))
    except Exception as e:
        pastabos = [tr(f"Nepavyko perskaityti brėžinio: {e}. Ar AutoCAD'e nevykdoma kita komanda? Spausk Esc.",
                       f"Couldn't read the drawing: {e}. Is another command running in AutoCAD? Press Esc.")]
    return {"ok": True, "teisingai": not pastabos, "pastabos": pastabos}


# ================================================================== kūrėjo įrankiai (tik su slaptažodžiu)
KUREJAS = {"imitacija": None}       # None | "gerai" | "blogai" - tikrinimas be AutoCAD
FUNKCIJU_FAILAS = os.path.join(RASOMAS_APLANKAS, "funkcijos.json")
FUNKCIJOS = ("praktika", "spinta", "lygiai", "kartoti", "profilis")


def funkcijos():
    d = {k: True for k in FUNKCIJOS}
    try:
        with open(FUNKCIJU_FAILAS, encoding="utf-8") as f:
            d.update({k: bool(v) for k, v in json.load(f).items() if k in FUNKCIJOS})
    except Exception:
        pass
    return d


def _imituotas_tikrinimas():
    if KUREJAS["imitacija"] == "gerai":
        return {"ok": True, "teisingai": True, "pastabos": []}
    return {"ok": True, "teisingai": False, "pastabos": [tr("(Imitacija) Taip atrodo klaidos pranešimas: trūksta apskritimo ø40.", "(Simulation) This is what an error message looks like: circle ø40 is missing."),
                                                         tr("Patarimas: CIRCLE prašo spindulio, ne skersmens.", "Tip: CIRCLE asks for the radius, not the diameter.")]}


def _kurejui(f):
    """Leidžia kviesti tik su galiojančiu kūrėjo žetonu."""
    def apvalkas(duom):
        if not _zetonas_galioja(duom.get("zetonas")):
            return {"ok": False, "klaida": "Kūrėjo režimas užrakintas - atrakink iš naujo.", "uzrakinta": True}
        return f(duom)
    apvalkas.__name__ = f.__name__
    return apvalkas


def k_busena(duom):
    nust = _testavimo_nustatymai() or {}
    return {"ok": True, "imitacija": KUREJAS["imitacija"], "funkcijos": funkcijos(),
            "kompiuteris": platform.node(), "susietas": nust.get("kompiuteris", ""),
            "python": sys.version.split()[0], "aplankas": PROGRAMOS_APLANKAS, "duomenys": DUOM,
            "galiojimas_min": ZETONO_GALIOJIMAS // 60}


def k_imitacija(duom):
    v = duom.get("rezimas")
    KUREJAS["imitacija"] = v if v in ("gerai", "blogai") else None
    return {"ok": True, "imitacija": KUREJAS["imitacija"]}


def k_funkcijos(duom):
    d = funkcijos()
    d.update({k: bool(v) for k, v in (duom.get("funkcijos") or {}).items() if k in FUNKCIJOS})
    if all(d.values()):
        if os.path.exists(FUNKCIJU_FAILAS):
            os.remove(FUNKCIJU_FAILAS)          # viskas įjungta - failo nereikia
    else:
        irasyti_atomiskai(FUNKCIJU_FAILAS, json.dumps(d, indent=1))
    return {"ok": True, "funkcijos": d}


def k_zurnalas(_):
    eil = []
    for f in (ZURNALAS + ".1", ZURNALAS):
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                eil += fh.read().splitlines()
        except OSError:
            pass
    klaida = ""
    try:
        with open(KLAIDOS_FAILAS, encoding="utf-8", errors="replace") as fh:
            klaida = fh.read()[-4000:]
    except OSError:
        pass
    return {"ok": True, "eilutes": eil[-300:], "klaida": klaida, "kelias": ZURNALAS}


def k_acad(duom):
    """Ką mato tikrinimas: AutoCAD informacija ir brėžinio turinys."""
    if KUREJAS["imitacija"]:
        return {"ok": False, "klaida": "Įjungta imitacija - išjunk ją, kad matytum tikrą AutoCAD."}
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas()
    k = P.A.kartoti
    r = {"ok": True}
    for raktas, f in (("versija", lambda: b.acad.Version), ("failas", lambda: b.acad.ActiveDocument.FullName),
                      ("kalba", lambda: b.doc.GetVariable("LOCALE")), ("vienetai", lambda: b.doc.GetVariable("INSUNITS")),
                      ("sluoksnis", lambda: b.doc.ActiveLayer.Name)):
        try:
            r[raktas] = str(k(f, bandymu=2))
        except Exception as e:
            r[raktas] = f"? ({e.__class__.__name__})"
    a = praktika.analizuoti(b, k)
    r.update(tipai=a["tipai"], skersmenys=sorted(round(x * 2, 3) for x in a["spinduliai"]),
             turiai=[round(v, 1) for v in a["turiai"]])
    try:
        r["kunai"] = [{"min": [round(x, 2) for x in q["min"]], "max": [round(x, 2) for x in q["max"]],
                       "turis": round(q["turis"] or 0, 1), "sluoksnis": q["sluoksnis"]} for q in pamokos.kunai(b)][:30]
    except Exception:
        r["kunai"] = []
    try:
        sl = b.doc.Layers
        r["sluoksniai"] = [k(lambda i=i: sl.Item(i).Name) for i in range(k(lambda: sl.Count))]
    except Exception:
        r["sluoksniai"] = []
    if duom.get("pamoka") is not None and duom.get("zingsnis") is not None:
        try:
            z = _zingsnis(duom)
            r["pamokos_pastabos"] = z["tikrinti"](b) if z["tikrinti"] else ["(šis žingsnis netikrinamas)"]
        except Exception as e:
            r["pamokos_pastabos"] = [f"Klaida: {e}"]
    if duom.get("praktika") in praktika.UZDUOTYS:
        r["praktikos_pastabos"] = praktika.tikrinti(duom["praktika"], b, k)
    return r


def k_slaptazodis(duom):
    nust = _testavimo_nustatymai()
    if not nust or not hmac.compare_digest(maisa(str(duom.get("senas", "")), nust["druska"], int(nust.get("kartu", 200_000))), nust["maisa"]):
        time.sleep(0.4)
        return {"ok": False, "klaida": "Senas slaptažodis neteisingas."}
    naujas = str(duom.get("naujas", ""))
    if len(naujas) < 8:
        return {"ok": False, "klaida": "Naujas slaptažodis per trumpas - bent 8 simboliai."}
    nustatyti_slaptazodi(naujas, bool(duom.get("tik_siame")))
    return {"ok": True, "kompiuteris": platform.node() if duom.get("tik_siame") else ""}


def k_nuotrauka(_):
    """Monge lango ekrano nuotrauka -> Dokumentai\\Monge\\Nuotraukos\\*.png"""
    if not WINDOWS:
        return {"ok": False, "klaida": "Veikia tik Windows."}
    import ctypes
    import win32gui
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
    h = _rasti_langa()
    if not h:
        return {"ok": False, "klaida": tr("Neradau Monge lango.", "Monge window not found.")}
    x0, y0, x1, y1 = win32gui.GetWindowRect(h)
    ap = os.path.join(_aplankas(), "Nuotraukos")
    os.makedirs(ap, exist_ok=True)
    kelias = os.path.join(ap, f"Brezly_{datetime.datetime.now():%Y%m%d_%H%M%S}.png")
    try:
        from PIL import ImageGrab
        ImageGrab.grab(bbox=(x0, y0, x1, y1), all_screens=True).save(kelias)
    except ImportError:
        ps = ("Add-Type -AssemblyName System.Drawing;"
              "Add-Type -Namespace W -Name U -MemberDefinition '[DllImport(\"user32.dll\")] public static extern bool SetProcessDPIAware();';"
              "[W.U]::SetProcessDPIAware() | Out-Null;"
              f"$b=New-Object Drawing.Bitmap {x1 - x0},{y1 - y0};$g=[Drawing.Graphics]::FromImage($b);"
              f"$g.CopyFromScreen({x0},{y0},0,0,$b.Size);$b.Save('{kelias}',[Drawing.Imaging.ImageFormat]::Png)")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], timeout=20,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if not os.path.exists(kelias):
        return {"ok": False, "klaida": "Nepavyko padaryti nuotraukos."}
    try:
        subprocess.Popen(["explorer", "/select,", kelias])
    except Exception:
        pass
    return {"ok": True, "kelias": kelias}


# ================================================================== AI korepetitorius (2.0)
# AI užklausa vyksta lygiagrečiai (ne AutoCAD gijoje): brėžinio santrauką sąsaja pirma gauna per /api/kor_kontekstas,
# tada siunčia ją kartu su klausimu į /api/kor_klausti. Raktas - tik Dokumentai\Monge\ai.json, į žurnalą nepatenka.
def _imituota_santrauka():
    """Kūrėjo imitacijos režimui (be AutoCAD): A3 lapas be kairės kampinio įrašo linijos."""
    lapas = {"vardas": "PD4", "popierius": "ISO_full_bleed_A3_(420.00_x_297.00_MM)", "objektai": 42, "turinys": 41,
             "tipai": {"AcDbLine": 20, "AcDbText": 14, "AcDbRotatedDimension": 6, "AcDbViewBorder": 3, "AcDbViewport": 1},
             "sluoksniai": {"REMELIS": 8, "TEKSTAS": 14, "MATMENYS": 6}, "kunai": 0, "vaizdai": 3, "apskritimai": 0,
             "asiu_linijos": 0, "staciakampiai": [{"min": [0, 0], "max": [420, 297]}, {"min": [20, 10], "max": [410, 287]}],
             "vertikalios": [[310, 10, 50]], "horizontalios": [], "blokai": [],
             "tekstai": [{"tekstas": t, "stilius": "ISO", "aukstis": 3.5, "vieta": [v, 15]} for t, v in
                         (("Studentas", 265), ("Vadovas", 265), ("Mastelis", 395), ("A-A (1.00)", 120))],
             "matmenys": [{"reiksme": v, "perrasyta": "", "sluoksnis": "MATMENYS"} for v in (77, 50, 55, 20, 18, 60)]}
    return {"failas": "IG_PD4_Trimatis_modelis.dwg", "issaugotas": True, "turi_kelia": True, "vienetai": 4,
            "model": {"objektai": 1, "tipai": {"AcDb3dSolid": 1}, "sluoksniai": {"0": 1}, "kunai": 1, "vaizdai": 0,
                      "apskritimai": 0, "asiu_linijos": 0, "tekstai": [], "matmenys": [], "staciakampiai": [],
                      "vertikalios": [], "horizontalios": [], "blokai": []},
            "lapai": [lapas], "sluoksniai": [{"vardas": v, "linijos_tipas": "Continuous"} for v in ("0", "REMELIS", "TEKSTAS", "MATMENYS")],
            "tekstu_stiliai": [{"vardas": "ISO", "sriftas": "isocpeur.ttf"}], "sutrumpinta": False}


def _santrauka():
    """Atidaryto brėžinio santrauka arba None (AutoCAD neprijungtas / brėžinio nėra)."""
    if KUREJAS["imitacija"]:
        return _imituota_santrauka()
    with contextlib.redirect_stdout(io.StringIO()):
        b = P.braizytojas(paleisti=False, brezinys=False, bandymu=4)
    if not P.A.kartoti(lambda: b.acad.Documents.Count, bandymu=2):
        return None
    doc = P.A.kartoti(lambda: b.acad.ActiveDocument, bandymu=4)
    return brezinio_santrauka.surinkti(doc)


def kor_nustatymai(duom):
    duom = duom or {}
    pakeitimai = {k: duom[k] for k in ("tiekejas", "raktas", "modelis", "rezimas", "programa") if k in duom}
    n = korepetitorius.issaugoti(DUOM, **pakeitimai) if pakeitimai else korepetitorius.nustatymai(DUOM)
    return {"ok": True, **korepetitorius.viesi(n)}


def kor_tikrinti_rakta(duom):
    vertimas.nustatyti((duom or {}).get("kalba") or vertimas.kalba())
    n = korepetitorius.nustatymai(DUOM)
    e = ai_tiekejai.patikrinti_rakta(n["tiekejas"], n["raktai"].get(n["tiekejas"], ""))
    return {"ok": e is None, "klaida": e.pranesimas if e else "", "kodas": e.kodas if e else ""}


def kor_kontekstas(duom):
    vertimas.nustatyti((duom or {}).get("kalba") or vertimas.kalba())
    try:
        s = _santrauka()
    except Exception as e:
        return {"ok": True, "prisijungta": False, "santrauka": None, "pastabos": [], "klaida": str(e)[:200]}
    if s is None:
        return {"ok": True, "prisijungta": True, "santrauka": None, "pastabos": []}
    return {"ok": True, "prisijungta": True, "santrauka": s, "pastabos": destytojo_akis.patikrinti(s)}


def akis(duom):
    """„Dėstytojo akis“: tik taisyklės, be AI ir be interneto."""
    r = kor_kontekstas(duom)
    if r.get("santrauka") is None:
        r["pastabos"] = [{"lygis": "klaida", "tekstas": tr("Nematau brėžinio.", "I can't see a drawing."),
                          "kaip": tr("Atidaryk AutoCAD ir savo darbo failą, tada spausk „Patikrink“.",
                                     "Open AutoCAD and your assignment file, then press „Check“.")}]
    return r


def kor_klausti(duom):
    duom = duom or {}
    kalba = vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    kont = duom.get("kontekstas")
    if kont is not None and not isinstance(kont, dict):
        kont = None
    ekr = None
    if duom.get("ekranas_id"):
        ekr = _ekranas_pagal_id(duom["ekranas_id"])
        if not ekr:
            return {"ok": False, "kodas": "priedas", "klaida": tr("Ekrano nuotrauka nebeprieinama - nufotografuok dar kartą.",
                                                                  "The screenshot is no longer available - take it again.")}
    n = korepetitorius.nustatymai(DUOM)
    patikra = bool(duom.get("patikra")) or (duom.get("rezimas") or n["rezimas"]) == "atsiskaitymas"
    riba = planai.galima(DUOM, patikra)
    if riba:
        return {"ok": False, "kodas": "riba", "klaida": riba, "pasiulymai": ["planai"], "monge_planas": planai.viesas(DUOM)}
    try:
        rez = korepetitorius.klausti(DUOM, duom.get("tekstas", ""), rezimas=duom.get("rezimas"), kontekstas=kont,
                                     priedas=duom.get("priedas"), kalba=kalba, programa=duom.get("programa"), ekranas=ekr,
                                     tema=duom.get("tema"), pokalbio_id=duom.get("pokalbis"))
    except ai_tiekejai.AIKlaida as e:
        if e.techninis:
            rasyti_zurnala(f"AI ({e.kodas}): {e.techninis[:300]}")
        return {"ok": False, "kodas": e.kodas, "klaida": e.pranesimas, "pasiulymai": korepetitorius.pasiulymai(e.kodas, n)}
    planai.skaiciuoti(DUOM, patikra)
    return {"ok": True, **rez, "monge_planas": planai.viesas(DUOM)}


def _kor_programa(duom):
    p = (duom or {}).get("programa")
    return p if p in programos.PROGRAMOS else korepetitorius.nustatymai(DUOM)["programa"]


def kor_isvalyti(duom):
    """„Naujas pokalbis“ (programai, senas lieka „Naujausiuose“); {istrinti: id} - vienas pokalbis;
    {viskas: true} - visi pokalbiai ir pažanga (Nustatymai)."""
    duom = duom or {}
    if duom.get("viskas"):
        pazanga.istrinti_viska(DUOM)
        return {"ok": True, "pokalbiai": []}
    if duom.get("istrinti"):
        if not pazanga.istrinti(DUOM, str(duom["istrinti"])):
            return {"ok": False, "klaida": tr("Tokio pokalbio nėra.", "No such chat.")}
        return {"ok": True, "pokalbiai": pazanga.sarasas(DUOM)}
    pid = korepetitorius.isvalyti(DUOM, _kor_programa(duom), duom.get("tema"))
    return {"ok": True, "id": pid, "pokalbiai": pazanga.sarasas(DUOM)}


def kor_pokalbis(duom):
    """Pokalbis sąsajai atkurti: {programa} - aktyvus programos pokalbis; {id} - pokalbis iš „Naujausių“ (tampa aktyviu);
    {programa, tema} - naujausias pokalbis apie temą (nėra - naujas)."""
    duom = duom or {}
    prog = _kor_programa(duom)
    if duom.get("id"):
        prog = pazanga.atidaryti(DUOM, str(duom["id"])) or prog
        if prog != korepetitorius.nustatymai(DUOM)["programa"]:
            korepetitorius.issaugoti(DUOM, programa=prog)
    elif duom.get("tema"):
        pid = pazanga.su_tema(DUOM, prog, duom["tema"])
        if pid:
            pazanga.nustatyti_aktyvu(DUOM, prog, pid)
        else:
            pazanga.naujas(DUOM, prog, duom["tema"])
    pid = pazanga.aktyvus(DUOM, prog)
    return {"ok": True, "programa": prog, **pazanga.sasajai(DUOM, pid), "pazanga": pazanga.viesa(DUOM, prog)}


def kor_pokalbiai(duom):
    """„Naujausi“: visų programų pokalbiai, naujausi pirmi."""
    return {"ok": True, "pokalbiai": pazanga.sarasas(DUOM)}


def kor_pazanga(duom):
    """Studentas pats: {tema, ismokta} - varnelė temai; {punktas, atlikta} - plano žingsnis; {planas_istrinti} - planas.
    2.4: uždėti varnelę temai galima tik išlaikius mini testą (/api/kor_testas) - nuimti galima visada."""
    duom = duom or {}
    prog = _kor_programa(duom)
    if duom.get("tema") and duom.get("ismokta") and korepetitorius.TESTAS_PRIES_ISMOKTA:
        return {"ok": False, "kodas": "testas", "klaida": tr("Pirma atsakyk į 3 klausimus.", "Answer 3 questions first."),
                "programa": prog, "pazanga": pazanga.viesa(DUOM, prog), "planas": pazanga.sasajai(DUOM, pazanga.aktyvus(DUOM, prog))["planas"]}
    if duom.get("tema"):
        if not pazanga.pazymeti(DUOM, prog, duom["tema"], bool(duom.get("ismokta")), "studentas"):
            return {"ok": False, "klaida": tr("Nežinoma tema.", "Unknown topic.")}
    elif duom.get("punktas") is not None:
        try:
            nr = int(duom["punktas"])
        except (TypeError, ValueError):
            nr = 0
        if not pazanga.atlikta(DUOM, pazanga.aktyvus(DUOM, prog), nr, bool(duom.get("atlikta")), "studentas"):
            return {"ok": False, "klaida": tr("Tokio plano žingsnio nėra.", "There is no such plan step.")}
    elif duom.get("planas_istrinti"):
        pazanga.istrinti_plana(DUOM, pazanga.aktyvus(DUOM, prog))
    return {"ok": True, "programa": prog, "pazanga": pazanga.viesa(DUOM, prog), "planas": pazanga.sasajai(DUOM, pazanga.aktyvus(DUOM, prog))["planas"]}


# ================================================================== planai, kurso reikalavimai, mini testas (2.4 bandomoji)
def kor_planas(duom):
    """{} - planas ir ribos; {raktas} - atrakinti; {isbandyti: planas} - bandomasis raktas (tik bandomojoje versijoje);
    {nemokamas: true} - grįžti į nemokamą; {nunulinti: true} - skaitikliai iš naujo (tik bandomojoje)."""
    duom = duom or {}
    vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    pranesimas = ""
    if duom.get("raktas"):
        ok, pranesimas = planai.aktyvuoti(DUOM, str(duom["raktas"])[:60])
        if not ok:
            return {"ok": False, "klaida": pranesimas, "monge_planas": planai.viesas(DUOM)}
    elif duom.get("isbandyti"):
        if not BANDYMAS or duom["isbandyti"] not in planai.MOKAMI:
            return {"ok": False, "klaida": tr("Šio plano išbandyti negalima.", "This plan can't be tried.")}
        _, pranesimas = planai.aktyvuoti(DUOM, planai.bandomasis_raktas(duom["isbandyti"]))
    elif duom.get("nemokamas"):
        planai.nemokamas(DUOM)
    elif duom.get("nunulinti") and BANDYMAS:
        planai.nunulinti(DUOM)
    return {"ok": True, "pranesimas": pranesimas, "bandymas": BANDYMAS, "monge_planas": planai.viesas(DUOM)}


def kor_reikalavimai(duom):
    """Kurso reikalavimai programai: {} - gauti; {priedas} - nuskaityti lapą su AI; {tekstas} - įklijuotas tekstas;
    {prideti} - viena taisyklė; {trinti: nr}; {istrinti: true}."""
    duom = duom or {}
    kalba = vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    prog = _kor_programa(duom)
    if duom.get("priedas"):
        try:
            korepetitorius.istraukti_reikalavimus(DUOM, prog, duom["priedas"], kalba)
        except ai_tiekejai.AIKlaida as e:
            if e.techninis:
                rasyti_zurnala(f"AI reikalavimai ({e.kodas}): {e.techninis[:300]}")
            return {"ok": False, "kodas": e.kodas, "klaida": e.pranesimas, "reikalavimai": reikalavimai.gauti(DUOM, prog)}
    elif duom.get("tekstas") is not None:
        taisykles = reikalavimai.is_teksto(duom["tekstas"])
        if not taisykles:
            return {"ok": False, "klaida": tr("Įklijuok bent vieną reikalavimą (po vieną eilutėje).",
                                              "Paste at least one requirement (one per line)."), "reikalavimai": reikalavimai.gauti(DUOM, prog)}
        reikalavimai.issaugoti(DUOM, prog, taisykles, str(duom.get("pavadinimas") or ""), "tekstas", "studentas")
    elif duom.get("prideti") is not None:
        if not reikalavimai.prideti(DUOM, prog, duom["prideti"]):
            return {"ok": False, "klaida": tr("Reikalavimas per trumpas arba jų jau per daug.", "The requirement is too short or there are too many."),
                    "reikalavimai": reikalavimai.gauti(DUOM, prog)}
    elif duom.get("trinti") is not None:
        try:
            nr = int(duom["trinti"])
        except (TypeError, ValueError):
            nr = 0
        reikalavimai.trinti(DUOM, prog, nr)
    elif duom.get("istrinti"):
        reikalavimai.istrinti(DUOM, prog)
    return {"ok": True, "programa": prog, "reikalavimai": reikalavimai.gauti(DUOM, prog)}


def kor_testas(duom):
    """Mini testas temai {programa, tema} -> klausimai (be teisingų atsakymų)."""
    duom = duom or {}
    kalba = vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    prog = _kor_programa(duom)
    try:
        t = korepetitorius.sudaryti_testa(DUOM, prog, str(duom.get("tema") or ""), kalba)
    except ai_tiekejai.AIKlaida as e:
        if e.techninis:
            rasyti_zurnala(f"AI testas ({e.kodas}): {e.techninis[:300]}")
        return {"ok": False, "kodas": e.kodas, "klaida": e.pranesimas}
    return {"ok": True, **t}


def kor_testas_atsakyti(duom):
    """{id, atsakymai: [variantų numeriai]} -> rezultatai; išlaikius - tema pažymima išmokta."""
    duom = duom or {}
    vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    r = mini_testas.atsakyti(duom.get("id"), duom.get("atsakymai") or [])
    if not r:
        return {"ok": False, "klaida": tr("Testas nebegalioja - pradėk iš naujo.", "The quiz has expired - start again.")}
    if r["islaikyta"]:
        pazanga.pazymeti(DUOM, r["programa"], r["tema"], True, "testas")
    return {"ok": True, **r, "pazanga": pazanga.viesa(DUOM, r["programa"])}


# ================================================================== kitos programos ir „Mato ekraną“ (2.1)
# Ekrano nuotraukos laikomos atmintyje (paskutinės kelios), kol studentas jas siunčia su klausimu; išsiųstos lieka tik
# jo išsaugotame pokalbyje (Dokumentai\Monge\pokalbiai, pazanga.py). Į žurnalą nepatenka.
EKRANAI = {"n": 0, "sar": {}}
_EKRANU_UZRAKTAS = threading.Lock()
MAKS_EKRANU = 6


def _isiminti_ekrana(e):
    with _EKRANU_UZRAKTAS:
        EKRANAI["n"] += 1
        e = {**e, "id": EKRANAI["n"]}
        EKRANAI["sar"][e["id"]] = e
        for k in sorted(EKRANAI["sar"])[:-MAKS_EKRANU]:
            EKRANAI["sar"].pop(k, None)
    return e


def _ekranas_pagal_id(i):
    try:
        i = int(i)
    except (TypeError, ValueError):
        return None
    with _EKRANU_UZRAKTAS:
        return EKRANAI["sar"].get(i)


def _viesas_ekranas(e):
    return {k: v for k, v in e.items() if k != "h"}


def _pasirinkta_programa():
    return korepetitorius.nustatymai(DUOM)["programa"]


def programos_sarasas(_=None):
    """Kurios programos atidarytos (taškas prie pavadinimo) ir kuri viršuje."""
    if KUREJAS["imitacija"]:
        veikia, virsuje = {"autocad", "solidworks"}, "solidworks"
    elif WINDOWS:
        veikia, virsuje = programos.veikiancios()
    else:
        veikia, virsuje = set(), None
    return {"ok": True, "programos": programos.sarasas(veikia), "virsuje": virsuje}


def _imituotas_ekranas(prog):
    d, w, h = programos.paruosti(programos.imituota_nuotrauka(prog))
    return {"programa": prog, "pavadinimas": programos.pavadinimas(prog), "lango_pavadinimas": f"{programos.pavadinimas(prog)} - [Part1]",
            "h": None, "ribos": [0, 0, w, h], "tipas": "image/jpeg", "duomenys": d, "plotis": w, "aukstis": h}


def ekranas(duom):
    """Programos lango nuotrauka (mygtukas „Ekranas“ sąsajoje)."""
    duom = duom or {}
    vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    prog = duom.get("programa") if duom.get("programa") in programos.PROGRAMOS else _pasirinkta_programa()
    if KUREJAS["imitacija"]:
        e = _imituotas_ekranas(prog)
    elif not WINDOWS:
        return {"ok": False, "klaida": tr("Veikia tik Windows.", "Windows only.")}
    else:
        try:
            e = programos.nufotografuoti(programa=prog, monge_h=_rasti_langa())
        except programos.Klaida as k:
            return {"ok": False, "klaida": str(k)}
        except ImportError:
            rasyti_zurnala("Ekranas: " + traceback.format_exc())
            return {"ok": False, "klaida": tr("Trūksta nuotraukų modulio - atnaujink Monge.", "The screenshot module is missing - update Monge.")}
    return {"ok": True, **_viesas_ekranas(_isiminti_ekrana(e))}


def _klaviso_ekranas():
    """Ctrl+Alt+K: nufotografuoja langą, kuriame studentas dirba, ir parodo Monge su ta nuotrauka."""
    try:
        langas_ = programos.aktyvus_langas()
        e = programos.nufotografuoti(langas=langas_, programa=None if langas_ else _pasirinkta_programa(), monge_h=_rasti_langa())
        _ivykis("ekranas", ekranas=_isiminti_ekrana(e)["id"])
    except programos.Klaida as k:
        _ivykis("ekranas_klaida", klaida=str(k))
    except Exception:
        rasyti_zurnala("Ctrl+Alt+K: " + traceback.format_exc())
        _ivykis("ekranas_klaida", klaida=tr("Nepavyko nufotografuoti lango.", "Couldn't capture the window."))
    _rodyti_langa()


def ekranas_gauti(duom):
    e = _ekranas_pagal_id((duom or {}).get("id"))
    if not e:
        return {"ok": False, "klaida": tr("Nuotrauka nebeprieinama.", "The screenshot is no longer available.")}
    return {"ok": True, **_viesas_ekranas(e)}


def ekranas_rodyti(duom):
    """AI žymės ekrane - žiedai ties mygtukais programos lange."""
    duom = duom or {}
    vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    e = _ekranas_pagal_id(duom.get("id"))
    zymes = []
    for i, z in enumerate((duom.get("zymes") or [])[:programos.MAKS_ZYMIU]):
        try:
            zymes.append({"nr": int(z.get("nr") or i + 1), "x": max(0, min(1000, int(z["x"]))), "y": max(0, min(1000, int(z["y"]))),
                          "pavadinimas": str(z.get("pavadinimas") or "")[:60]})
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    if not e or not zymes:
        return {"ok": False, "klaida": tr("Nėra ką parodyti.", "Nothing to show.")}
    if not WINDOWS or not e.get("h"):
        return {"ok": False, "klaida": tr("Žymės ekrane rodomos tik Windows.", "On-screen marks work on Windows only.")}
    try:
        taskai = programos.rodyti_zymes(e["h"], e["ribos"], zymes)
    except programos.Klaida as k:
        return {"ok": False, "klaida": str(k)}
    return {"ok": True, "taskai": len(taskai)}


def jungtis(duom):
    """SOLIDWORKS ar Inventor modelio santrauka ir „Dėstytojo akis“ (savo gijoje, ne AutoCAD eilėje)."""
    duom = duom or {}
    vertimas.nustatyti(duom.get("kalba") or vertimas.kalba())
    prog = duom.get("programa") if duom.get("programa") in programos.PROGRAMOS else _pasirinkta_programa()
    rez = {"ok": True, "programa": prog, "prisijungta": False, "santrauka": None, "pastabos": []}
    if prog not in jungtys.SKAITOMOS:
        return {**rez, "neskaito": True}
    if KUREJAS["imitacija"]:
        s = jungtys.imituota(prog)
    else:
        try:
            s = jungtys.santrauka(prog)
        except jungtys.Klaida as k:
            return {**rez, "klaida": str(k)}
        except Exception:
            rasyti_zurnala(f"Jungtis {prog}: " + traceback.format_exc())
            return {**rez, "klaida": tr("Nepavyko perskaityti modelio.", "Couldn't read the model.")}
    if s is None:
        return {**rez, "prisijungta": True}
    return {**rez, "prisijungta": True, "santrauka": s, "pastabos": jungtys.patikrinti(s)}


# ================================================================== serveris
def _su_zurnalu(f):
    def apvalkas(duom):
        try:
            return f(duom)
        except Exception:
            rasyti_zurnala(f"{f.__name__}: {traceback.format_exc()}")
            raise
    apvalkas.__name__ = f.__name__
    return apvalkas


class BrezlyTvarkykle(P.Tvarkykle):
    HTML = "brezly.html"
    PAVADINIMAS = PROGRAMOS_VARDAS
    VERSIJA = VERSIJA_BREZLY
    IKONA = "brezly.ico"
    FAILAI = ("brezly.css", "brezly.js", "sasaja_en.json", "mokymas.js", "zinynas.json", "korepetitorius.js")
    # Be AutoCAD - atsakoma iškart, net kai AutoCAD užimtas (kitos užklausos eina per AutoCAD eilę)
    GREITI = frozenset({
        "/api/info", "/api/ping", "/api/uzdaryta", "/api/progresas", "/api/testas", "/api/testas_galioja", "/api/testas_uzrakinti",
        "/api/ivykiai", "/api/ataskaita", "/api/duomenys", "/api/js_klaida", "/api/progresas_eksportuoti",
        "/api/progresas_importuoti", "/api/destytojo_ataskaita", "/api/atnaujinimai", "/api/aplinka",
        "/api/langas", "/api/praktika_aplankas", "/api/paleisti_autocad", "/api/mirkteleti", "/api/issukis_baigti",
        "/api/kor_nustatymai", "/api/kor_isvalyti", "/api/programos", "/api/ekranas_gauti", "/api/ekranas_rodyti",
        "/api/kor_pokalbis", "/api/kor_pazanga", "/api/kor_planas", "/api/kor_testas_atsakyti", "/api/kor_pokalbiai"})
    # AI užklausos ilgos (iki ~1 min.) ir be AutoCAD - savo gijose, kad nieko neužlaikytų
    LYGIAGRETUS = frozenset({"/api/ping", "/api/uzdaryta", "/api/ivykiai", "/api/atnaujinimai", "/api/js_klaida",
                             "/api/kor_klausti", "/api/kor_tikrinti_rakta", "/api/ekranas", "/api/jungtis",
                             "/api/kor_reikalavimai", "/api/kor_testas"})

    def nelaukti(self, kelias, duom):
        if kelias == "/api/tikrinti" and duom.get("tyliai"):
            return LAUKIA               # automatinis tikrinimas neužsistovi eilėje
        if kelias == "/api/zingsnio_pradzia":
            return {"ok": True}         # įsiminsim per pirmą tikrinimą
        if kelias in ("/api/kor_kontekstas", "/api/akis"):     # AI pokalbis nelaukia užimto AutoCAD
            return {"ok": True, "prisijungta": True, "uzimtas": True, "santrauka": None, "pastabos": [
                {"lygis": "klaida", "tekstas": tr("AutoCAD užimtas - užbaik komandą (Esc) ir bandyk dar kartą.",
                                                  "AutoCAD is busy - finish the command (Esc) and try again."), "kaip": ""}]}
        return super().nelaukti(kelias, duom)

    def do_GET(self):
        if self.path.startswith("/praktika/") and self._savas_host():     # praktikos brėžinių peržiūra (SVG/PDF)
            kelias = praktika.failas(self.path.split("?")[0][len("/praktika/"):])
            if not kelias:
                return self._siusti(404, b"{}")
            tipas = {".svg": "image/svg+xml", ".pdf": "application/pdf"}.get(os.path.splitext(kelias)[1].lower(), "application/octet-stream")
            with open(kelias, "rb") as f:
                return self._siusti(200, f.read(), tipas)
        return super().do_GET()

    VEIKSMAI = {k: _su_zurnalu(f) for k, f in {
        "/api/info": info, "/api/tikrinti": tikrinti, "/api/parodyti": parodyti,
        "/api/naujas": naujas_brezinys, "/api/busena": busena, "/api/aplinka": aplinka,
        "/api/prisijungti": P.prisijungti, "/api/paleisti_autocad": paleisti_autocad, "/api/ping": P.ping, "/api/uzdaryta": P.uzdaryta,
        "/api/progresas": progresas, "/api/testas": testas_atrakinti, "/api/testas_galioja": testas_patikrinti,
        "/api/langas": langas, "/api/ivykiai": ivykiai, "/api/ataskaita": ataskaita, "/api/duomenys": atidaryti_duomenis,
        "/api/js_klaida": js_klaida, "/api/progresas_eksportuoti": progresas_eksportuoti,
        "/api/progresas_importuoti": progresas_importuoti, "/api/destytojo_ataskaita": destytojo_ataskaita,
        "/api/atnaujinimai": atnaujinimai, "/api/atnaujinti": atnaujinti, "/api/perkrauti": perkrauti,
        "/api/zingsnio_pradzia": zingsnio_pradzia, "/api/kur_klaida": kur_klaida, "/api/mirkteleti": mirkteleti,
        "/api/praktika_atidaryti": praktika_atidaryti, "/api/praktika_pdf": praktika_pdf,
        "/api/praktika_aplankas": praktika_aplankas, "/api/praktika_tikrinti": praktika_tikrinti,
        "/api/testas_uzrakinti": testas_uzrakinti, "/api/issukis_pradeti": issukis_pradeti,
        "/api/issukis_tikrinti": issukis_tikrinti, "/api/issukis_baigti": issukis_baigti,
        "/api/kt_uzduotis_pradeti": kt_uzduotis_pradeti, "/api/kt_uzduotis_tikrinti": kt_uzduotis_tikrinti,
        "/api/kor_nustatymai": kor_nustatymai, "/api/kor_tikrinti_rakta": kor_tikrinti_rakta,
        "/api/kor_kontekstas": kor_kontekstas, "/api/akis": akis, "/api/kor_klausti": kor_klausti,
        "/api/kor_isvalyti": kor_isvalyti, "/api/kor_pokalbis": kor_pokalbis, "/api/kor_pazanga": kor_pazanga,
        "/api/kor_pokalbiai": kor_pokalbiai,
        "/api/kor_planas": kor_planas, "/api/kor_reikalavimai": kor_reikalavimai, "/api/kor_testas": kor_testas,
        "/api/kor_testas_atsakyti": kor_testas_atsakyti,
        "/api/programos": programos_sarasas, "/api/ekranas": ekranas,
        "/api/ekranas_gauti": ekranas_gauti, "/api/ekranas_rodyti": ekranas_rodyti, "/api/jungtis": jungtis,
        **{f"/api/k_{f.__name__[2:]}": _kurejui(f) for f in (k_busena, k_imitacija, k_funkcijos, k_zurnalas,
                                                           k_acad, k_slaptazodis, k_nuotrauka)},
    }.items()}


if __name__ == "__main__":
    if os.environ.get("BREZLY_PATIKRA"):         # surinkimo patikra: ar .exe viduje veikia ryšio su AutoCAD dalis
        kur = os.environ["BREZLY_PATIKRA"]          # "1" - šalia programos, kitaip - failo kelias (MSIX patikrai)
        try:
            from PIL import Image, ImageGrab     # noqa: F401  „Mato ekraną“ (2.1)
            pil = ""
        except Exception as e:
            pil = str(e)[:200] or "nėra"
        with open(os.path.join(PROGRAMOS_APLANKAS, "patikra.txt") if kur == "1" else kur, "w", encoding="utf-8") as f:
            f.write("pywin32: " + ("gerai" if P.A.win32com else "KLAIDA - " + P.A.IMPORTO_KLAIDA)
                    + "\npillow: " + ("gerai" if not pil else "KLAIDA - " + pil)
                    + "\nsupakuota: " + ("taip" if P.SUPAKUOTA else "ne") + f"\nversija: {VERSIJA_BREZLY}\n")
        sys.exit(0 if P.A.win32com and not pil else 3)
    if WINDOWS:
        threading.Thread(target=lambda: _saugiai(klavisu_gija), daemon=True).start()
    try:
        P.main(BrezlyTvarkykle, PRIEVADAS)
    except Exception:
        rasyti_zurnala("Paleidimas: " + traceback.format_exc())
        os.makedirs(RASOMAS_APLANKAS, exist_ok=True)
        with open(KLAIDOS_FAILAS, "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        raise
