"""
Bendras Monge ir Monge Piloto pagrindas.

  * mažas vietinis HTTP serveris (tik 127.0.0.1) - sąsaja HTML lange, veiksmai per /api/...;
  * programos langas: Edge/Chrome/Brave... „--app“ režimu (be naršyklės juostų);
  * ryšys su AutoCAD per COM (branduolys.Braizytojas).

Uždarius langą puslapis praneša /api/uzdaryta (sendBeacon), ir programa po kelių sekundžių išsijungia pati.
Uždengtas ar sumažintas langas /api/ping siunčia retai (naršyklė sulėtina laikmačius iki ~1 k./min.), todėl
vien dėl tylos programa išsijungia tik po TYLOS_RIBA. Antras paleidimas atidaro langą į jau veikiančią programą.
"""

import contextlib
import csv
import io
import json
import os
import re
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
import hmac
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PROGRAMOS_APLANKAS = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
os.chdir(PROGRAMOS_APLANKAS)


def _supakuota():
    """Ar paleista iš MSIX paketo (Microsoft Store). Tada programos aplankas tik skaitomas,
    o atnaujina Store - savo atnaujinimų nedarome."""
    if os.environ.get("BREZLY_SUPAKUOTA"):      # testams
        return os.environ["BREZLY_SUPAKUOTA"] == "1"
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        ilgis = ctypes.c_uint32(0)
        return ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(ilgis), None) != 15700  # NO_PACKAGE
    except Exception:
        return False


SUPAKUOTA = _supakuota()

import branduolys as A          # noqa: E402
from vertimas import tr         # noqa: E402


class Rysys:
    """AutoCAD ryšio laikiklis: b - branduolys.Braizytojas arba None.
    Monge Pilotas jį pakeičia savo meniu.Darbas (tas pats laukas b + braižymo veiksmai)."""

    def __init__(self):
        self.b = None


BUSENA = {"darbas": Rysys(), "paskutinis_ping": time.time(), "buvo_ping": False, "veikia": True, "uzdaryta": 0.0,
          "su_langais": False}
# Atviri programos langai: lango id -> paskutinio /api/ping laikas. Langas, uždarytas be pranešimo (nulūžus naršyklei),
# pamirštamas po TYLOS_RIBA.
LANGAI = {}
_LANGU_UZRAKTAS = threading.Lock()
TYLOS_RIBA = 60 * 60          # s - be jokios užklausos tiek laiko: langas laikomas uždarytu (sulėtintas langas pinguoja kas ~1 min.)
SENA_TYLA = 12                # s - puslapiams be lango id ir /api/uzdaryta (pvz. Monge Pilotas): kaip anksčiau
UZDARYMO_LAUKTI = 4           # s - po /api/uzdaryta: jei per tiek neateina nauja užklausa (puslapio perkrovimas) - išsijungiam


class ComGija:
    """Visi AutoCAD (COM) darbai - vienoje atskiroje gijoje.

    COM objektai priklauso gijai, kurioje sukurti, todėl AutoCAD kalbinamas tik čia, po vieną darbą.
    Kitos užklausos (failai, progresas, langas) atsakomos savo gijose iškart - sąsaja nebeužstringa,
    kai AutoCAD užimtas (atidarytas dialogas, ilga komanda)."""

    def __init__(self):
        self.eile = queue.Queue()
        self.dabar = None                       # vykdomas darbas arba None
        self.gija = threading.Thread(target=self._ciklas, name="AutoCAD", daemon=True)
        self.gija.start()

    def _ciklas(self):
        if A.pythoncom is not None:
            A.pythoncom.CoInitialize()
        while True:
            darbas = self.eile.get()
            self.dabar = darbas
            try:
                darbas["rez"] = darbas["f"]()
            except BaseException as e:          # perduodama laukiančiai užklausai
                darbas["klaida"] = e
            finally:
                self.dabar = None
                darbas["ivykis"].set()

    def uzimta(self):
        return self.dabar is not None or not self.eile.empty()

    def vykdyti(self, f):
        """Įvykdo f() AutoCAD gijoje ir grąžina rezultatą (klaidą iškelia čia)."""
        if threading.current_thread() is self.gija:
            return f()
        darbas = {"f": f, "ivykis": threading.Event()}
        self.eile.put(darbas)
        darbas["ivykis"].wait()
        if "klaida" in darbas:
            raise darbas["klaida"]
        return darbas["rez"]


COM = ComGija()
GREITU_UZRAKTAS = threading.Lock()   # greitos (be AutoCAD) užklausos - po vieną, kad nesusimaišytų failų įrašai


# ------------------------------------------------------------------ AutoCAD ryšys
def zurnalas():
    """Kontekstas, surenkantis print() tekstą į eilutę."""
    return contextlib.redirect_stdout(io.StringIO())


def braizytojas(paleisti=True, brezinys=True, greitai=False, bandymu=20):
    """Prisijungęs Braizytojas su aktyviu brėžiniu (brezinys=False - be jo: tuoj atidarysime ar sukursime).
    Jei AutoCAD buvo uždarytas - prisijungia iš naujo. greitai=True (automatinis tikrinimas): nelaukia
    užimto AutoCAD (iškart klaida) ir nieko nekuria - nei AutoCAD, nei brėžinio.
    bandymu - kiek kartų (kas 0,5 s) bandyti, kol užimtas AutoCAD atsilaisvins."""
    d = BUSENA["darbas"]
    if greitai:
        paleisti = brezinys = False
    if d.b is not None:
        try:                                    # ar AutoCAD vis dar gyvas
            A.kartoti(lambda: d.b.acad.Documents.Count, bandymu=1 if greitai else bandymu)
        except Exception as e:
            if A.atmesta(e):                    # gyvas, tik užimtas - prisijungimas iš naujo nepadėtų
                raise RuntimeError(tr("AutoCAD užimtas - užbaik komandą arba uždaryk atidarytą langą (Esc).",
                                      "AutoCAD is busy - finish the command or close the open dialog (Esc).")) from None
            d.b = None
    if d.b is None:
        d.b = A.Braizytojas(A.rasti_atidaryta() if greitai else A.prisijungti(paleisti, brezinys))
    elif brezinys:
        A.uztikrinti_brezini(d.b.acad)
    return d.b


# ------------------------------------------------------------------ kodėl neprisijungia
def dekoduoti(baitai):
    """Windows konsolės programų (tasklist) išvestis - OEM koduote (lietuviškame Windows - ne UTF-8)."""
    for koduote in ("oem", "mbcs"):
        try:
            return baitai.decode(koduote, "replace")
        except LookupError:
            continue
    return baitai.decode("utf-8", "replace")


_PROCESAI = {"laikas": 0.0, "pid": []}


def acad_procesai():
    """Veikiančių acad.exe PID (ne Windows - tuščias). tasklist lėtokas - 4 s atmintis."""
    if sys.platform != "win32":
        return []
    if time.time() - _PROCESAI["laikas"] < 4:
        return _PROCESAI["pid"]
    _PROCESAI.update(laikas=time.time(), pid=_acad_procesai())
    return _PROCESAI["pid"]


def _acad_procesai():
    try:
        isvestis = subprocess.run(["tasklist", "/fo", "csv", "/nh", "/fi", "imagename eq acad.exe"],
                                  capture_output=True, timeout=5, creationflags=0x08000000).stdout
    except Exception:
        return []
    return [int(e[1]) for e in csv.reader(io.StringIO(dekoduoti(isvestis)))
            if len(e) > 1 and e[0].lower() == "acad.exe" and e[1].isdigit()]


def pakeltas(pid=None):
    """Ar procesas (None - pats Monge) paleistas „kaip administratorius“. None - nežinoma."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
        adv.OpenProcessToken.argtypes = (wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE))
        adv.GetTokenInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
                                            ctypes.POINTER(wintypes.DWORD))
        h = k32.GetCurrentProcess() if pid is None else k32.OpenProcess(0x1000, False, pid)   # QUERY_LIMITED_INFORMATION
        if not h:
            return None
        zetonas = wintypes.HANDLE()
        try:
            if not adv.OpenProcessToken(h, 0x0008, ctypes.byref(zetonas)):                    # TOKEN_QUERY
                # administratoriaus proceso žetono paprasta programa neperskaito (ERROR_ACCESS_DENIED)
                return True if pid is not None and ctypes.get_last_error() == 5 else None
            reiksme, ilgis = wintypes.DWORD(), wintypes.DWORD()
            ok = adv.GetTokenInformation(zetonas, 20, ctypes.byref(reiksme), 4, ctypes.byref(ilgis))  # TokenElevation
            return bool(reiksme.value) if ok else None
        finally:
            if zetonas:
                k32.CloseHandle(zetonas)
            if pid is not None:
                k32.CloseHandle(h)
    except Exception:
        return None


def priezastis(klaida):
    """Kodėl nepavyko prisijungti prie AutoCAD: (kodas, techninis tekstas). Kodai:
    pywin32, neatidarytas, uzimtas, teises_acad, teises_brezly, kraunasi, neregistruotas, kita."""
    if A.win32com is None:
        return "pywin32", A.IMPORTO_KLAIDA
    k = A.com_kodas(klaida)
    tekstas = f"{k & 0xFFFFFFFF:#010x} {klaida}" if k is not None else f"{klaida.__class__.__name__}: {klaida}"
    pid = acad_procesai()
    if not pid:
        return "neatidarytas", tekstas
    if A.atmesta(klaida):
        return "uzimtas", tekstas
    if k in (A.MK_E_UNAVAILABLE, A.E_ACCESSDENIED):
        mes = pakeltas()
        jie = [j for j in (pakeltas(p) for p in pid) if j is not None]
        if mes is not None and jie and all(j != mes for j in jie):
            return ("teises_brezly" if mes else "teises_acad"), tekstas
        return "kraunasi", tekstas
    if k in (A.CO_E_CLASSSTRING, A.REGDB_E_CLASSNOTREG):
        return "neregistruotas", tekstas
    return "kita", tekstas


def paaiskinimas(kodas):
    """Ką daryti - rodoma po būsena ir prisijungimo klaidoje."""
    return {
        "pywin32": tr("Trūksta Monge dalies, per kurią jungiamasi prie AutoCAD (pywin32). Įdiek Monge iš naujo.",
                      "A part of Monge that connects to AutoCAD (pywin32) is missing. Reinstall Monge.")
        if getattr(sys, "frozen", False) else
        tr("Trūksta pywin32 paketo. Paleisk IDIEGTI.bat arba: python -m pip install pywin32",
           "The pywin32 package is missing. Run IDIEGTI.bat or: python -m pip install pywin32"),
        "neatidarytas": tr("AutoCAD neatidarytas.", "AutoCAD is not open."),
        "uzimtas": tr("AutoCAD užimtas - užbaik komandą arba uždaryk atidarytą langą (Esc).",
                      "AutoCAD is busy - finish the command or close the open dialog (Esc)."),
        "teises_acad": tr("AutoCAD paleistas „kaip administratorius“, o Monge - ne, todėl Windows neleidžia jiems susikalbėti. "
                          "Išsaugok brėžinį, uždaryk AutoCAD ir atidaryk jį įprastai (ne „Run as administrator“).",
                          "AutoCAD is running as administrator and Monge is not, so Windows won't let them talk. "
                          "Save your drawing, close AutoCAD and open it normally (not „Run as administrator“)."),
        "teises_brezly": tr("Monge paleistas „kaip administratorius“, o AutoCAD - ne, todėl Windows neleidžia jiems susikalbėti. "
                            "Uždaryk Monge ir atidaryk jį įprastai.",
                            "Monge is running as administrator and AutoCAD is not, so Windows won't let them talk. "
                            "Close Monge and open it normally."),
        "kraunasi": tr("AutoCAD atidarytas, bet dar neatsiliepia. Palauk, kol jis visiškai užsikraus. "
                       "Jei per minutę neprisijungia - uždaryk AutoCAD ir atidaryk jį įprastai (ne „kaip administratorius“).",
                       "AutoCAD is open but not answering yet. Wait until it has fully loaded. "
                       "If it doesn't connect within a minute, close AutoCAD and open it normally (not as administrator)."),
        "neregistruotas": tr("Windows nežino, kaip pasiekti šį AutoCAD (gali būti AutoCAD LT arba nebaigtas diegimas). "
                             "Pabandyk AutoCAD diegimo programoje pasirinkti „Repair“.",
                             "Windows doesn't know how to reach this AutoCAD (it may be AutoCAD LT or an unfinished install). "
                             "Try „Repair“ in the AutoCAD installer."),
    }.get(kodas, tr("Nepavyko prisijungti prie AutoCAD.", "Couldn't connect to AutoCAD."))


def brezinio_busena(b):
    """{"brezinys": vardas} arba be_brezinio, kai AutoCAD rodo tik pradžios (Start) langą."""
    n = A.kartoti(lambda: b.acad.Documents.Count, bandymu=2)
    if not n:
        return {"brezinys": tr("nėra atidaryto brėžinio", "no drawing open"), "be_brezinio": True}
    try:
        vardas = A.kartoti(lambda: b.acad.ActiveDocument.Name, bandymu=2)
    except Exception as e:
        if A.atmesta(e):
            raise
        vardas = A.kartoti(lambda: b.acad.Documents.Item(n - 1).Name, bandymu=2)   # aktyvus pradžios skirtukas
    BUSENA["brezinys"] = vardas
    tema = acad_tema(b)
    if tema:
        BUSENA["tema_acad"] = tema
    return {"brezinys": vardas, "tema_acad": BUSENA.get("tema_acad")}


def acad_tema(b):
    """AutoCAD sąsajos tema iš COLORTHEME: 0 - tamsi, 1 - šviesi. None, jei nepavyko perskaityti."""
    try:
        v = A.kartoti(lambda: b.acad.ActiveDocument.GetVariable("COLORTHEME"), bandymu=1)
        return "light" if int(v) == 1 else "dark"
    except Exception:
        return None


def prisijungti(_):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        BUSENA["darbas"].b = None
        try:                # AutoCAD veikia, bet nepasiekiamas - antro AutoCAD nepaleidžiame
            b = braizytojas(paleisti=not acad_procesai())
            vardas = brezinio_busena(b)["brezinys"]
        except Exception as e:
            BUSENA["darbas"].b = None
            kodas, tekstas = priezastis(e)
            return {"ok": False, "priezastis": kodas, "klaida": f"{paaiskinimas(kodas)} ({tekstas})", "log": buf.getvalue()}
    return {"ok": True, "brezinys": vardas, "log": buf.getvalue()}


def busena(_):
    """Ar prisijungta prie jau veikiančio AutoCAD (pats AutoCAD nepaleidžiamas).
    Jei ne - priezastis (žr. priezastis()), paaiskinimas ir klaida (techninis kodas)."""
    d = BUSENA["darbas"]
    klaida = None
    for _ in range(2):                          # antras ratas - kai AutoCAD buvo perkrautas
        if d.b is None:
            try:
                with zurnalas():
                    d.b = A.Braizytojas(A.rasti_atidaryta())
            except Exception as e:
                klaida = e
                break
        try:
            return {"ok": True, "prisijungta": True, **brezinio_busena(d.b)}
        except Exception as e:
            if A.atmesta(e):                    # atidarytas dialogas ar ilga komanda - ryšys yra
                return {"ok": True, "prisijungta": True, "uzimtas": True, "brezinys": BUSENA.get("brezinys", ""),
                        "tema_acad": BUSENA.get("tema_acad")}
            d.b, klaida = None, e
    kodas, tekstas = priezastis(klaida)
    return {"ok": True, "prisijungta": False, "priezastis": kodas, "paaiskinimas": paaiskinimas(kodas), "klaida": tekstas}


def _lango_id(duom):
    i = (duom or {}).get("langas") if isinstance(duom, dict) else None
    return i if isinstance(i, str) and 0 < len(i) <= 40 else None


def ping(duom):
    """Langas gyvas. {langas: id} - įsimenamas atviras langas (kad žinotume, kada uždarytas paskutinis)."""
    i = _lango_id(duom)
    if i:
        with _LANGU_UZRAKTAS:
            LANGAI[i] = time.time()
            BUSENA["su_langais"] = True
            if len(LANGAI) > 50:
                LANGAI.pop(min(LANGAI, key=LANGAI.get))
    return {"ok": True}


def uzdaryta(duom):
    """Puslapis uždaromas ar perkraunamas (pagehide -> sendBeacon). Išsijungiama, jei per UZDARYMO_LAUKTI s
    neatsidaro naujas puslapis ir neliko kitų atvirų langų."""
    i = _lango_id(duom)
    with _LANGU_UZRAKTAS:
        if i:
            LANGAI.pop(i, None)
        BUSENA["uzdaryta"] = time.time()
    return {"ok": True}


def reikia_isjungti(dabar=None):
    """Ar programos langas uždarytas (puslapis siunčia lango id): po /api/uzdaryta - neliko atvirų langų ir UZDARYMO_LAUKTI s jokios užklausos;
    kitaip - TYLOS_RIBA s be jokios užklausos (langas nulūžo ar uždarytas be pranešimo)."""
    dabar = time.time() if dabar is None else dabar
    if not BUSENA["buvo_ping"]:
        return False
    tyla = dabar - BUSENA["paskutinis_ping"]
    if not BUSENA["su_langais"]:
        return tyla > SENA_TYLA
    with _LANGU_UZRAKTAS:
        for i in [i for i, t in LANGAI.items() if dabar - t > TYLOS_RIBA]:
            LANGAI.pop(i, None)
        atviri = bool(LANGAI)
        uzd = BUSENA["uzdaryta"]
    if uzd and not atviri and dabar - uzd >= UZDARYMO_LAUKTI and tyla >= UZDARYMO_LAUKTI:
        return True
    return tyla > TYLOS_RIBA


# ------------------------------------------------------------------ HTTP tvarkyklė
TIPAI = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8",
         ".ico": "image/x-icon", ".svg": "image/svg+xml", ".png": "image/png", ".pdf": "application/pdf",
         ".woff2": "font/woff2", ".woff": "font/woff", ".json": "application/json; charset=utf-8"}
# ------------------------------------------------------------------ apsauga („užkarda“ vietiniam serveriui)
# Serveris klausosi tik 127.0.0.1 - kiti tinklo įrenginiai neprisijungia. Bet naršyklėje atidaryta svetima
# svetainė galėtų siųsti užklausas į http://127.0.0.1:<prievadas>/api/... Todėl:
#   * Host turi būti 127.0.0.1:<prievadas> arba localhost:<prievadas> (apsauga nuo DNS rebinding);
#   * /api - tik POST, su sesijos raktu (antraštė X-Brezly-Raktas arba ?r=), kurį žino tik Monge puslapis;
#   * svetimas Origin - atmetamas; per didelė užklausa - atmetama;
#   * puslapio negalima įdėti į svetimą svetainę (frame-ancestors), failai neskaitomi iš kitų svetainių (CORP).
RAKTAS = secrets.token_urlsafe(32)          # kiekvieną paleidimą - naujas
MAKS_UZKLAUSA = 20 * 1024 * 1024
SAUGUMO_ANTRASTES = (("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"),
                     ("Content-Security-Policy", "frame-ancestors 'none'"), ("Referrer-Policy", "no-referrer"),
                     ("Cross-Origin-Resource-Policy", "same-origin"))
ATMESTA = {"kiek": 0, "paskutine": ""}     # diagnostikai: kiek svetimų užklausų atmesta

SRIFTAI = "sriftai"             # šriftų aplankas šalia programos (sriftai.css + .woff2)
STATINIAI = (SRIFTAI, "paveiksleliai")  # aplankai, kurių failai tiekiami kaip yra (tik tikrai esantys)


class Tvarkykle(BaseHTTPRequestHandler):
    """Bazinė tvarkyklė. Programa paveldi ir nurodo HTML, IKONA, FAILAI ir VEIKSMAI."""
    HTML = "index.html"
    IKONA = "ikona.ico"
    FAILAI = ()                 # papildomi statiniai failai šalia programos, pvz. ("brezly.css", "brezly.js")
    VEIKSMAI = {"/api/prisijungti": prisijungti, "/api/busena": busena, "/api/ping": ping, "/api/uzdaryta": uzdaryta}
    # Be AutoCAD: atsakomos iškart, ne AutoCAD eilėje. LYGIAGRETUS - net nelaukia kitų greitų (tinklas, ping).
    GREITI = frozenset({"/api/ping", "/api/uzdaryta"})
    LYGIAGRETUS = frozenset({"/api/ping", "/api/uzdaryta"})
    PAVADINIMAS = ""
    VERSIJA = ""
    KESAS = {}                  # paskutinė /api/busena - rodoma, kol AutoCAD gija užimta kitu darbu

    def log_message(self, *a):
        pass

    def _siusti(self, kodas, turinys, tipas="application/json; charset=utf-8"):
        if isinstance(turinys, (dict, list)):
            turinys = json.dumps(turinys, ensure_ascii=False).encode("utf-8")
        elif isinstance(turinys, str):
            turinys = turinys.encode("utf-8")
        self.send_response(kodas)
        self.send_header("Content-Type", tipas)
        self.send_header("Content-Length", str(len(turinys)))
        self.send_header("Cache-Control", "no-store")
        for k, v in SAUGUMO_ANTRASTES:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(turinys)

    def _failas(self, vardas):
        with open(os.path.join(PROGRAMOS_APLANKAS, vardas), "rb") as f:
            turinys = f.read()
        if vardas == self.HTML:                 # sesijos raktas - tik į mūsų puslapį
            turinys = turinys.replace(b"<head>", b'<head><meta name="brezly-raktas" content="' + RAKTAS.encode() + b'">', 1)
            pav = getattr(self, "PAVADINIMAS", "")
            if pav:                             # lango pavadinimas (bandomoji versija - „Monge Bandymas“)
                turinys = re.sub(rb"<title>[^<]*</title>", b"<title>" + pav.encode() + b"</title>", turinys, count=1)
        return self._siusti(200, turinys, TIPAI.get(os.path.splitext(vardas)[1].lower(), "application/octet-stream"))

    # --- apsauga
    def _prievadas(self):
        return self.server.server_address[1]

    def _savas_host(self):
        p = self._prievadas()
        return self.headers.get("Host", "") in (f"127.0.0.1:{p}", f"localhost:{p}")

    def _savas_origin(self):
        o = self.headers.get("Origin")
        p = self._prievadas()
        return o is None or o in (f"http://127.0.0.1:{p}", f"http://localhost:{p}")

    def _turi_rakta(self, q):
        r = self.headers.get("X-Brezly-Raktas") or q.get("r", "")
        return hmac.compare_digest(str(r).encode(), RAKTAS.encode())

    def _atmesti(self, kodas, kodel):
        ATMESTA["kiek"] += 1
        ATMESTA["paskutine"] = f"{self.command} {urlparse(self.path).path}: {kodel}"
        return self._siusti(kodas, {"ok": False, "klaida": kodel})

    def _ping(self):
        BUSENA["paskutinis_ping"] = time.time()
        BUSENA["buvo_ping"] = True

    def do_GET(self):
        if not self._savas_host():
            return self._atmesti(403, "Svetimas adresas")
        u = urlparse(self.path)
        if u.path == "/kas":                    # antras paleidimas tikrina, ar čia jau veikia ta pati programa
            return self._siusti(200, {"programa": self.PAVADINIMAS, "versija": self.VERSIJA})
        self._ping()
        if u.path in ("/", "/index.html"):
            return self._failas(self.HTML)
        if u.path in ("/ikona.ico", "/robotas.ico", "/favicon.ico"):
            return self._failas(self.IKONA)
        if u.path.lstrip("/") in self.FAILAI:
            return self._failas(u.path.lstrip("/"))
        for ap in STATINIAI:                        # tik failai, kurie tikrai yra aplanke (be ../)
            if u.path.startswith(f"/{ap}/"):
                dalys = u.path[len(ap) + 2:].split("/")
                kelias = os.path.join(PROGRAMOS_APLANKAS, ap, *dalys[:-1])
                if len(dalys) <= 2 and ".." not in dalys and os.path.isdir(kelias) and dalys[-1] in os.listdir(kelias):
                    return self._failas(os.path.join(ap, *dalys))
        if u.path in self.VEIKSMAI:
            return self._atmesti(405, "Tik POST")
        self._siusti(404, {"ok": False, "klaida": "Nėra"})

    def do_POST(self):
        u = urlparse(self.path)
        if not self._savas_host():
            return self._atmesti(403, "Svetimas adresas")
        if not self._savas_origin():
            return self._atmesti(403, "Svetima svetainė")
        if not self._turi_rakta({k: v[0] for k, v in parse_qs(u.query).items()}):
            return self._atmesti(403, "Nėra sesijos rakto")
        self._ping()
        if u.path not in self.VEIKSMAI:
            return self._siusti(404, {"ok": False, "klaida": "Nėra"})
        try:
            ilgis = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            ilgis = -1
        if not 0 <= ilgis <= MAKS_UZKLAUSA:
            return self._atmesti(413, "Per didelė užklausa")
        try:
            duom = json.loads(self.rfile.read(ilgis) or b"{}")
        except Exception:
            duom = {}
        q = {k: v[0] for k, v in parse_qs(u.query).items() if k != "r"}
        if q and isinstance(duom, dict):          # adreso parametrai (pvz. ?kalba=en) - kaip anksčiau per GET
            duom = {**q, **duom}
        self._atsakyti(u.path, duom)

    def nelaukti(self, kelias, duom):
        """Ką atsakyti iškart, kai AutoCAD gija užimta kitu darbu. None - stoti į eilę ir laukti."""
        if kelias == "/api/busena":
            return self.KESAS.get(kelias)
        return None

    def _vykdyti(self, kelias, duom):
        f = self.VEIKSMAI[kelias]
        if kelias in self.LYGIAGRETUS:
            return f(duom)
        if kelias in self.GREITI:
            with GREITU_UZRAKTAS:
                return f(duom)
        rez = self.nelaukti(kelias, duom) if COM.uzimta() else None
        if rez is None:
            rez = COM.vykdyti(lambda: f(duom))
            if kelias == "/api/busena":
                self.KESAS[kelias] = rez
        return rez

    def _atsakyti(self, kelias, duom):
        try:
            rez = self._vykdyti(kelias, duom)
        except Exception as e:
            rez = {"ok": False, "klaida": str(e) or e.__class__.__name__,
                   "log": traceback.format_exc(limit=2) if os.environ.get("BREZLY_DEBUG") else ""}
        self._ping()
        self._siusti(200, rez)


# ------------------------------------------------------------------ programos langas
def laisvas_prievadas(pageidaujamas=None):
    """Pastovus prievadas, kad naršyklė išsaugotų nustatymus ir progresą (localStorage priklauso nuo prievado).
    Jei užimtas - atsitiktinis."""
    for p in ([pageidaujamas] if pageidaujamas else []) + [0]:
        try:
            with socket.socket() as s:
                s.bind(("127.0.0.1", p))
                return s.getsockname()[1]
        except OSError:
            continue


LANGAS = {"budas": "", "narsykle": ""}     # kaip atidarytas langas: "app" (atskiras langas) / "narsykle"

# Chromium naršyklės palaiko --app (atskiras langas be adreso juostos). Firefox - ne.
_CHROMIUM = [("msedge.exe", "Microsoft Edge", [r"Microsoft\Edge\Application"]),
             ("chrome.exe", "Google Chrome", [r"Google\Chrome\Application"]),
             ("brave.exe", "Brave", [r"BraveSoftware\Brave-Browser\Application"]),
             ("vivaldi.exe", "Vivaldi", [r"Vivaldi\Application"]),
             ("browser.exe", "Yandex", [r"Yandex\YandexBrowser\Application"]),
             ("opera.exe", "Opera", [r"Programs\Opera", r"Programs\Opera GX"]),
             ("chromium.exe", "Chromium", [r"Chromium\Application"])]


def _registro_kelias(exe):
    """Windows registras: App Paths (ten Edge/Chrome užsiregistruoja net įdiegti ne standartinėje vietoje)."""
    try:
        import winreg
    except ImportError:
        return None
    for sakn in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for vaizd in (0, getattr(winreg, "KEY_WOW64_32KEY", 0)):
            try:
                with winreg.OpenKey(sakn, "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\" + exe, 0,
                                    winreg.KEY_READ | vaizd) as k:
                    v = winreg.QueryValue(k, None)
                    if v:
                        return v.strip('"')
            except OSError:
                continue
    return None


def _numatytoji_narsykle():
    """Numatytosios naršyklės .exe, jei ji Chromium tipo."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice") as k:
            progid = winreg.QueryValueEx(k, "ProgId")[0]
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + r"\shell\open\command") as k:
            kom = winreg.QueryValue(k, None)
        exe = kom.split('"')[1] if kom.startswith('"') else kom.split()[0]
        if os.path.basename(exe).lower() in {e for e, _, _ in _CHROMIUM}:
            return exe
    except Exception:
        pass
    return None


def rasti_narsykles():
    """[(kelias, pavadinimas)] - Chromium naršyklės, tinkančios atskiram langui (pirma Edge, Chrome)."""
    rasta, mat = [], set()

    def prideti(k, pav):
        if k and os.path.isfile(k) and k.lower() not in mat:
            mat.add(k.lower())
            rasta.append((k, pav))
    aplankai = [os.environ.get(v, "") for v in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "LOCALAPPDATA")]
    for exe, pav, sub in _CHROMIUM:
        prideti(shutil.which(exe[:-4]), pav)
        prideti(_registro_kelias(exe), pav)
        for ap in aplankai:
            for s_ in sub:
                if ap:
                    prideti(os.path.join(ap, s_, exe), pav)
    nk = _numatytoji_narsykle()
    if nk:
        prideti(nk, os.path.basename(nk))
    return rasta


def darbo_sritis():
    """Pagrindinio ekrano darbo sritis be užduočių juostos: (x, y, plotis, aukštis) loginiais taškais."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            r = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0):   # SPI_GETWORKAREA
                return r.left, r.top, r.right - r.left, r.bottom - r.top
        except Exception:
            pass
    return 0, 0, 1920, 1040


def lango_dydis():
    """Pradinis lango dydis: ne didesnis nei ekranas (nešiojamiems kompiuteriams 1366×768, 125 % mastelis...)."""
    x, y, w, h = darbo_sritis()
    lw, lh = min(1280, int(w * 0.92)), min(860, int(h * 0.94))
    return lw, lh, x + (w - lw) // 2, y + (h - lh) // 2


def jau_veikia(tvarkykle, prievadas, laikas=1.5):
    """Ar prievade jau veikia ta pati programa (pavadinimas ir versija sutampa)."""
    import urllib.request
    atidarytojas = urllib.request.build_opener(urllib.request.ProxyHandler({}))     # be sistemos tarpinio serverio
    try:
        with atidarytojas.open(f"http://127.0.0.1:{prievadas}/kas", timeout=laikas) as r:
            d = json.loads(r.read().decode("utf-8"))
    except Exception:
        return False
    return bool(tvarkykle.PAVADINIMAS) and d.get("programa") == tvarkykle.PAVADINIMAS and d.get("versija") == tvarkykle.VERSIJA


def atidaryti_langa(url):
    """Atskiras programos langas (Edge/Chrome/Brave... --app). Jei nieko nerasta - įprasta naršyklė."""
    lw, lh, lx, ly = lango_dydis()
    for kelias, pav in rasti_narsykles():
        try:
            subprocess.Popen([kelias, f"--app={url}", f"--window-size={lw},{lh}", f"--window-position={lx},{ly}", "--no-first-run"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            LANGAS.update(budas="app", narsykle=pav)
            return
        except Exception:
            continue
    LANGAS.update(budas="narsykle", narsykle="numatytoji")
    webbrowser.open(url)


def main(tvarkykle, pageidaujamas):
    """Paleidžia serverį ir langą; grįžta, kai langas uždarytas (žr. reikia_isjungti) arba BUSENA["veikia"] = False.
    Jei pageidaujamame prievade jau veikia ta pati programa ir versija - tik atidaro jos langą ir grįžta."""
    if pageidaujamas and os.environ.pop("BREZLY_PERKRAUNAMA", None):    # perkrovimas: senas dar gali baigti darbą
        pabaiga = time.time() + 6
        while time.time() < pabaiga and jau_veikia(tvarkykle, pageidaujamas, laikas=0.5):
            time.sleep(0.25)
    if pageidaujamas and jau_veikia(tvarkykle, pageidaujamas):
        url = f"http://127.0.0.1:{pageidaujamas}/"
        if not os.environ.get("BREZLY_BE_LANGO"):
            atidaryti_langa(url)
        print(f"Jau veikia: {url} - atidarytas langas", flush=True)
        return
    prievadas = laisvas_prievadas(pageidaujamas)
    serveris = ThreadingHTTPServer(("127.0.0.1", prievadas), tvarkykle)     # kiekviena užklausa - savo gijoje
    serveris.daemon_threads = True
    serveris.timeout = 1.0
    url = f"http://127.0.0.1:{prievadas}/"
    if not os.environ.get("BREZLY_BE_LANGO"):
        threading.Timer(0.3, atidaryti_langa, args=(url,)).start()
    print(f"Veikia: {url}  (uždaryk langą, kad išjungtum)", flush=True)
    pradzia = time.time()
    while BUSENA["veikia"]:
        serveris.handle_request()
        if reikia_isjungti():
            break                                   # langas uždarytas
        if not BUSENA["buvo_ping"] and time.time() - pradzia > 120:
            break                                   # langas taip ir neatsidarė
    serveris.server_close()
