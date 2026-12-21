"""AI korepetitorius (2.0): tiekėjai be tinklo, nustatymai, kontekstas, brėžinio santrauka ir „Dėstytojo akis“."""

import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)

import ai_tiekejai as AI            # noqa: E402
import brezinio_santrauka as BS     # noqa: E402
import destytojo_akis as AKIS       # noqa: E402
import korepetitorius as K          # noqa: E402
import vertimas                     # noqa: E402


class Tinklas:
    """Netikras tinklas: įsimena užklausas, grąžina iš eilės paruoštus atsakymus."""

    def __init__(self, *atsakymai):
        self.atsakymai = list(atsakymai)
        self.uzklausos = []

    def __call__(self, url, antrastes, kunas, laikas):
        self.uzklausos.append({"url": url, "antrastes": antrastes, "kunas": json.loads(kunas)})
        a = self.atsakymai.pop(0)
        if isinstance(a, Exception):
            raise a
        kodas, d = a
        return kodas, d if isinstance(d, str) else json.dumps(d)


def gemini_ats(tekstas):
    return 200, {"candidates": [{"content": {"parts": [{"text": "galvoju...", "thought": True}, {"text": tekstas}]}}]}


class MongeAI(unittest.TestCase):
    """2.2: Monge AI - per tarpininką, be rakto programoje."""

    def setUp(self):
        self.senas = AI.MONGE_AI_URL
        AI.MONGE_AI_URL = "https://monge-ai.pvz.workers.dev"

    def tearDown(self):
        AI.MONGE_AI_URL = self.senas
        AI.SIUSTI = None

    def test_siuncia_tarpininkui_be_rakto(self):
        AI.SIUSTI = t = Tinklas((200, {"choices": [{"message": {"content": "<think>x</think>Labas"}}]}))
        ats = AI.klausti("monge", "", "Sistema", [{"role": "user", "tekstas": "Kas čia?",
                                                 "priedai": [{"tipas": "image/jpeg", "duomenys": "QUJD"}]}])
        self.assertEqual(ats, "Labas")
        u = t.uzklausos[0]
        self.assertEqual(u["url"], "https://monge-ai.pvz.workers.dev/v1/chat")
        self.assertNotIn("Authorization", u["antrastes"])
        self.assertEqual(u["antrastes"]["X-Monge-Klientas"], "kompiuteris")
        self.assertEqual(u["kunas"]["model"], AI.TIEKEJAI["monge"]["modeliai"][0])
        self.assertEqual(u["kunas"]["messages"][1]["content"][1]["image_url"]["url"], "data:image/jpeg;base64,QUJD")

    def test_limitas_ir_pdf(self):
        AI.SIUSTI = Tinklas((429, {"error": {"message": "Per daug klausimų. Palauk minutę."}}))
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("monge", "", "S", [{"role": "user", "tekstas": "x"}])
        self.assertEqual(k.exception.kodas, "limitas")
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("monge", "", "S", [{"role": "user", "tekstas": "x", "priedai": [{"tipas": "application/pdf", "duomenys": "QQ"}]}])
        self.assertEqual(k.exception.kodas, "priedas")

    def test_neparuostas_adresas(self):
        AI.MONGE_AI_URL = "https://monge-ai.KURIAMA.workers.dev"
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("monge", "", "S", [{"role": "user", "tekstas": "x"}])
        self.assertEqual(k.exception.kodas, "tiekejas")

    def test_programoje_nera_rakto(self):
        for f in ("ai_tiekejai.py", "korepetitorius.py", "korepetitorius.js", os.path.join("telefonas", "app.js"),
                  os.path.join("debesis", "monge-ai", "worker.js")):
            t = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), f), encoding="utf-8").read()
            self.assertNotRegex(t, r"gsk_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|AQ\.Ab[0-9A-Za-z_-]{20,}", f)


class Tiekejai(unittest.TestCase):
    def tearDown(self):
        AI.SIUSTI = None
        vertimas.nustatyti("lt")

    def test_gemini_uzklausa_ir_atsakymas(self):
        AI.SIUSTI = t = Tinklas(gemini_ats("Naudok VIEWSECTION."))
        ats = AI.klausti("gemini", " raktas123 ", "sistema", [
            {"role": "user", "tekstas": "Kaip?", "priedai": [{"tipas": "application/pdf", "duomenys": "QUJD"}]}])
        self.assertEqual(ats, "Naudok VIEWSECTION.")           # „thought“ dalis nerodoma
        u = t.uzklausos[0]
        self.assertIn(AI.MODELIAI["gemini"][0] + ":generateContent", u["url"])
        self.assertEqual(u["antrastes"]["x-goog-api-key"], "raktas123")
        self.assertNotIn("raktas123", u["url"])                 # raktas ne adrese
        self.assertEqual(u["kunas"]["systemInstruction"]["parts"][0]["text"], "sistema")
        dalys = u["kunas"]["contents"][0]["parts"]
        self.assertEqual(dalys[0]["inlineData"], {"mimeType": "application/pdf", "data": "QUJD"})

    def test_be_modelio_bandomas_atsarginis(self):
        AI.SIUSTI = t = Tinklas((404, {"error": {"message": "model not found"}}), gemini_ats("Gerai"))
        self.assertEqual(AI.klausti("gemini", "r", "s", [{"role": "user", "tekstas": "?"}]), "Gerai")
        self.assertIn(AI.MODELIAI["gemini"][1], t.uzklausos[1]["url"])

    def test_klaidos_suprantamos(self):
        for atsakymas, kodas in (((429, "{}"), "limitas"), ((401, "{}"), "raktas"),
                                 ((400, '{"error":{"message":"API key not valid"}}'), "raktas"),
                                 ((503, "{}"), "tiekejas"), (urllib.error.URLError("no route"), "tinklas")):
            AI.SIUSTI = Tinklas(atsakymas)
            with self.assertRaises(AI.AIKlaida) as k:
                AI.klausti("gemini", "r", "s", [{"role": "user", "tekstas": "?"}])
            self.assertEqual(k.exception.kodas, kodas)
            self.assertTrue(k.exception.pranesimas)

    def test_klaidos_angliskai(self):
        vertimas.nustatyti("en")
        AI.SIUSTI = Tinklas((429, "{}"))
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("groq", "r", "s", [{"role": "user", "tekstas": "?"}])
        self.assertIn("limit", k.exception.pranesimas)

    def test_be_rakto(self):
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("gemini", "  ", "s", [{"role": "user", "tekstas": "?"}])
        self.assertEqual(k.exception.kodas, "raktas")

    def test_groq_nuotrauka_ir_mastymas(self):
        AI.SIUSTI = t = Tinklas((200, {"choices": [{"message": {"content": "<think>hmm</think>Atsakymas"}}]}))
        ats = AI.klausti("groq", "r", "s", [{"role": "user", "tekstas": "Kas čia?", "priedai": [{"tipas": "image/png", "duomenys": "QQ=="}]}])
        self.assertEqual(ats, "Atsakymas")
        u = t.uzklausos[0]
        self.assertEqual(u["antrastes"]["Authorization"], "Bearer r")
        self.assertEqual(u["kunas"]["messages"][0], {"role": "system", "content": "s"})
        self.assertEqual(u["kunas"]["messages"][1]["content"][1]["image_url"]["url"], "data:image/png;base64,QQ==")

    def test_groq_pdf_nepriima(self):
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("groq", "r", "s", [{"role": "user", "tekstas": "?", "priedai": [{"tipas": "application/pdf", "duomenys": "QQ=="}]}])
        self.assertEqual(k.exception.kodas, "priedas")

    def test_claude_pdf_dokumentas(self):
        AI.SIUSTI = t = Tinklas((200, {"content": [{"type": "text", "text": "Labas"}]}))
        AI.klausti("claude", "r", "s", [{"role": "user", "tekstas": "?", "priedai": [{"tipas": "application/pdf", "duomenys": "QQ=="}]}])
        u = t.uzklausos[0]
        self.assertEqual(u["antrastes"]["x-api-key"], "r")
        self.assertEqual(u["kunas"]["messages"][0]["content"][0]["type"], "document")
        self.assertEqual(u["kunas"]["system"], "s")

    def test_tuscias_atsakymas_klaida(self):
        AI.SIUSTI = Tinklas(gemini_ats("  "))
        with self.assertRaises(AI.AIKlaida) as k:
            AI.klausti("gemini", "r", "s", [{"role": "user", "tekstas": "?"}])
        self.assertEqual(k.exception.kodas, "turinys")

    def test_tik_standartine_biblioteka(self):
        with open(os.path.join(SAKNIS, "ai_tiekejai.py"), encoding="utf-8") as f:
            kodas = f.read()
        for paketas in ("import requests", "import anthropic", "import openai", "google.genai", "import groq"):
            self.assertNotIn(paketas, kodas)


class Nustatymai(unittest.TestCase):
    def setUp(self):
        self.ap = tempfile.mkdtemp()
        K.isvalyti()

    def tearDown(self):
        shutil.rmtree(self.ap, ignore_errors=True)
        AI.SIUSTI = None
        K.isvalyti()

    def test_numatyta_monge_ai_be_rakto(self):
        """2.2: numatytasis - Monge AI, veikia iškart be jokio rakto; Gemini be rakto - rodomas vedlys."""
        v = K.viesi(K.nustatymai(self.ap))
        self.assertEqual(v["tiekejas"], "monge")
        self.assertTrue(v["turi_rakta"])
        self.assertTrue(v["be_rakto"])
        self.assertTrue(any(t["id"] == "groq" and t["nemokamas"] for t in v["tiekejai"]))
        K.issaugoti(self.ap, tiekejas="gemini")
        self.assertFalse(K.viesi(K.nustatymai(self.ap))["turi_rakta"])

    def test_raktas_nerodomas_ir_pamirstamas(self):
        K.issaugoti(self.ap, tiekejas="groq", raktas="gsk_labai_slaptas_1234")
        v = K.viesi(K.nustatymai(self.ap))
        self.assertTrue(v["turi_rakta"])
        self.assertEqual(v["rakto_pabaiga"], "1234")
        self.assertNotIn("slaptas", json.dumps(v))
        K.issaugoti(self.ap, raktas="")
        self.assertFalse(K.viesi(K.nustatymai(self.ap))["turi_rakta"])

    def test_sugadintas_failas(self):
        with open(os.path.join(self.ap, "ai.json"), "w", encoding="utf-8") as f:
            f.write("{blogas")
        self.assertEqual(K.nustatymai(self.ap)["tiekejas"], "monge")

    def test_klausimas_su_kontekstu_ir_istorija(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r", rezimas="pagalba")
        AI.SIUSTI = t = Tinklas(gemini_ats("Pirmas"), gemini_ats("Antras"))
        kont = {"santrauka": {"failas": "PD4.dwg", "turi_kelia": True, "issaugotas": True,
                              "model": {"objektai": 1, "tipai": {"AcDb3dSolid": 1}, "kunai": 1}, "lapai": []}}
        r = K.klausti(self.ap, "Kodėl nėra vaizdų?", kontekstas=kont)
        self.assertEqual(r["atsakymas"], "Pirmas")
        self.assertEqual(r["rezimas"], "pagalba")
        u = t.uzklausos[0]["kunas"]
        tekstas = u["contents"][-1]["parts"][-1]["text"]
        self.assertIn("PD4.dwg", tekstas)
        self.assertIn("lape nėra vaizdų", tekstas)              # „Dėstytojo akies“ pastaba kontekste
        self.assertIn("GREITA PAGALBA", u["systemInstruction"]["parts"][0]["text"])
        K.klausti(self.ap, "O dabar?")
        u2 = t.uzklausos[1]["kunas"]["contents"]
        self.assertEqual([c["role"] for c in u2], ["user", "model", "user"])
        self.assertEqual(u2[0]["parts"][-1]["text"], "Kodėl nėra vaizdų?")   # istorijoje - be ilgo konteksto

    def test_uzduotis_siunciama_ir_toliau(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")
        AI.SIUSTI = t = Tinklas(gemini_ats("Planas"), gemini_ats("Toliau"))
        K.klausti(self.ap, "", priedas={"tipas": "application/pdf", "duomenys": "data:application/pdf;base64,QUJD", "vardas": "PD5.pdf"})
        pirmas = t.uzklausos[0]["kunas"]["contents"][-1]["parts"]
        self.assertEqual(pirmas[0]["inlineData"]["data"], "QUJD")
        self.assertIn("žingsnius", pirmas[-1]["text"])
        K.klausti(self.ap, "Koks mastelis?")
        antras = t.uzklausos[1]["kunas"]["contents"][-1]["parts"]
        self.assertEqual(antras[0]["inlineData"]["data"], "QUJD")
        self.assertIn("PD5.pdf", antras[-1]["text"])

    def test_netinkamas_priedas(self):
        K.issaugoti(self.ap, raktas="r")
        with self.assertRaises(AI.AIKlaida) as k:
            K.klausti(self.ap, "?", priedas={"tipas": "application/zip", "duomenys": "QQ=="})
        self.assertEqual(k.exception.kodas, "priedas")

    def test_sistemos_instrukcija(self):
        s = K.sistema("mokytis")
        self.assertIn("lietuviškai", s)
        self.assertIn("Brėžinys iš 3D modelio", s)              # mokymosi kelias - AI planas, ne pamokos
        self.assertNotIn("pamoką", s)
        self.assertIn("Nubraižiau – patikrink", s)              # mokymosi ciklas: užduotis -> patikra
        self.assertIn("MOKYTIS", s)
        self.assertIn("English", K.sistema("pagalba", "en"))


# ------------------------------------------------------------------ netikras AutoCAD brėžinys
class Obj:
    def __init__(self, tipas, mn, mx, **kiti):
        self.ObjectName, self._mn, self._mx = tipas, mn, mx
        self.Layer = kiti.pop("Layer", "0")
        self.Linetype = kiti.pop("Linetype", "ByLayer")
        for k, v in kiti.items():
            setattr(self, k, v)

    def GetBoundingBox(self):
        z = lambda p: p[2] if len(p) > 2 else 0
        return (self._mn[0], self._mn[1], z(self._mn)), (self._mx[0], self._mx[1], z(self._mx))


class Talpa(list):
    Count = property(len)

    def Item(self, i):
        return self[i]


def rect(x0, y0, x1, y1, **k):
    return Obj("AcDbPolyline", (x0, y0), (x1, y1), Closed=True, Coordinates=(x0, y0, x1, y0, x1, y1, x0, y1), **k)


def linija(x0, y0, x1, y1, **k):
    return Obj("AcDbLine", (min(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1)), **k)


def tekstas(t, x, y, stilius="ISO", **k):
    return Obj("AcDbText", (x, y), (x + 10, y + 3), TextString=t, StyleName=stilius, Height=3.5, **k)


def lapas(vardas, objektai):
    L = type("L", (), {})()
    L.Name, L.ModelType, L.CanonicalMediaName, L.TabOrder = vardas, False, "A3", 1
    L.Block = Talpa([Obj("AcDbViewport", (0, 0), (420, 297))] + objektai)
    return L


def dokumentas(model=(), lapai=(), stiliai=(("ISO", "isocpeur.ttf"),), sluoksniai=("0",)):
    d = type("D", (), {})()
    d.Name, d.FullName, d.Saved = "PD.dwg", "C:/x/PD.dwg", True
    d.ModelSpace = Talpa(model)
    modelio = type("M", (), {"ModelType": True, "Name": "Model"})()
    d.Layouts = Talpa([modelio] + list(lapai))
    d.TextStyles = Talpa([type("S", (), {"Name": n, "fontFile": f})() for n, f in stiliai])
    d.Layers = Talpa([type("Ly", (), {"Name": n, "Linetype": "Continuous", "Lineweight": -3, "Color": 7,
                                      "LayerOn": True, "Plottable": True})() for n in sluoksniai])
    d.GetVariable = lambda v: 4
    return d


def a3_lapas(kaire=True, studentas=True):
    obj = [rect(0, 0, 420, 297), rect(20, 10, 410, 287), linija(230, 50, 410, 50), linija(310, 10, 310, 50)]
    if kaire:
        obj.append(linija(230, 10, 230, 50))
    if studentas:
        obj += [tekstas("Studentas", 262, 20), tekstas("Vadovas", 262, 30)]
    obj += [Obj("AcDbRotatedDimension", (60, 60), (130, 70), Measurement=77.0, TextOverride="", StyleName="ISO", Layer="MATMENYS")]
    return obj


class Santrauka(unittest.TestCase):
    def tearDown(self):
        vertimas.nustatyti("lt")

    def test_surinkti(self):
        doc = dokumentas(model=[Obj("AcDb3dSolid", (0, 0), (77, 50))],
                         lapai=[lapas("PD4", a3_lapas() + [Obj("AcDbViewBorder", (40, 100), (120, 160))])])
        s = BS.surinkti(doc)
        json.dumps(s)                                           # tinka JSON
        self.assertEqual(s["model"]["kunai"], 1)
        L = s["lapai"][0]
        self.assertEqual(L["vardas"], "PD4")
        self.assertEqual(L["vaizdai"], 1)
        self.assertEqual(L["turinys"], L["objektai"] - 1)       # be paties lapo Viewport
        rem = BS.remelis(L)
        self.assertEqual((rem["min"], rem["max"]), ([20, 10], [410, 287]))   # ne lapo kraštas 420 × 297
        self.assertEqual(BS.kampinis(L, rem), {"rastas": True, "kaire": True, "x": 230})
        self.assertNotIn("C:/x", json.dumps(s))                 # failo kelias nesiunčiamas

    def test_riba(self):
        doc = dokumentas(model=[linija(0, i, 10, i) for i in range(50)])
        s = BS.surinkti(doc, riba=10)
        self.assertTrue(s["sutrumpinta"])
        self.assertEqual(sum(s["model"]["tipai"].values()), 10)

    def test_remelis_is_linijju(self):
        e = {"horizontalios": [[5, 20, 205], [292, 20, 205]], "vertikalios": [[20, 5, 292], [205, 5, 292]]}
        self.assertEqual(BS.remelis(e)["plotis"], 185)


class DestytojoAkis(unittest.TestCase):
    def lygiai(self, doc):
        return [(p["lygis"], p["tekstas"]) for p in AKIS.patikrinti(BS.surinkti(doc))]

    def test_tuscias(self):
        self.assertEqual(self.lygiai(dokumentas())[0][0], "klaida")

    def test_trukstama_kaire_kampinio_linija(self):
        p = self.lygiai(dokumentas(lapai=[lapas("PD4", a3_lapas(kaire=False))]))
        self.assertTrue(any(l == "klaida" and "kairės linijos" in t for l, t in p), p)

    def test_geras_lapas(self):
        p = self.lygiai(dokumentas(lapai=[lapas("PD4", a3_lapas())], sluoksniai=("0", "MATMENYS")))
        self.assertFalse([x for x in p if x[0] == "klaida"], p)
        self.assertTrue(any(l == "gerai" and "A3" in t for l, t in p), p)

    def test_nera_remelio(self):
        p = self.lygiai(dokumentas(model=[linija(0, 0, 50, 0)] * 3))
        self.assertTrue(any("Neradau rėmelio" in t for _, t in p))

    def test_3d_be_vaizdu_ir_remelis_modelyje(self):
        p = self.lygiai(dokumentas(model=[Obj("AcDb3dSolid", (0, 0), (77, 50)), rect(20, 5, 415, 292)]))
        self.assertTrue(any("lape nėra vaizdų" in t for _, t in p))
        self.assertTrue(any("Model'e kartu su 3D" in t for _, t in p))

    def test_defpoints_sriftas_matmenys(self):
        obj = a3_lapas() + [linija(50, 100, 150, 100, Layer="Defpoints"), tekstas("Pastaba", 50, 200, stilius="Arial"),
                            Obj("AcDbRotatedDimension", (60, 60), (130, 70), Measurement=20.0, TextOverride="25", StyleName="ISO")]
        p = self.lygiai(dokumentas(lapai=[lapas("A3", obj)], stiliai=(("ISO", "isocpeur.ttf"), ("Arial", "arial.ttf"))))
        tekstai = " ".join(t for _, t in p)
        self.assertIn("Defpoints", tekstai)
        self.assertIn("Arial", tekstai)
        self.assertIn("perrašytas", tekstai)

    def test_apskritimai_be_asiu(self):
        obj = [Obj("AcDbCircle", (10, 10), (20, 20))] + [linija(0, i, 50, i) for i in range(20)]
        p = self.lygiai(dokumentas(model=obj))
        self.assertTrue(any("ašių" in t for _, t in p))
        obj.append(linija(15, 5, 15, 25, Linetype="CENTER"))
        p = self.lygiai(dokumentas(model=obj))
        self.assertFalse(any("ašių" in t for _, t in p))

    def test_pjuvio_uzrasas(self):
        p = self.lygiai(dokumentas(lapai=[lapas("PD7", a3_lapas() + [tekstas("A-A (1.00)", 60, 140)])]))
        self.assertTrue(any(l == "patarimas" and "A-A (1.00)" in t for l, t in p))

    def test_pastabos_angliskai(self):
        vertimas.nustatyti("en")
        try:
            for p in AKIS.patikrinti(BS.surinkti(dokumentas(lapai=[lapas("PD4", a3_lapas(kaire=False))]))):
                self.assertFalse(any(r in p["tekstas"] + p["kaip"] for r in "ąčęėįšųūž"), p)
        finally:
            vertimas.nustatyti("lt")

    def test_geometrija_uzduoties_patikrai(self):
        import math as M
        pl = Obj("AcDbPolyline", (0, 0), (80, 50), Closed=True, Length=251.4, Area=3914.2,
                 Coordinates=tuple(range(16)), Layer="Kontūras")
        pl.GetBulge = lambda i: 0.414 if i % 2 else 0.0
        model = [Obj("AcDbLine", (0, 0), (80, 0), StartPoint=(0, 0, 0), EndPoint=(80, 0, 0), Length=80.0),
                 Obj("AcDbCircle", (30, 15), (50, 35), Center=(40, 25, 0), Radius=10.0),
                 Obj("AcDbArc", (0, 0), (10, 10), Center=(0, 0, 0), Radius=10.0, StartAngle=0.0, EndAngle=M.pi / 2),
                 pl, tekstas("A-A", 0, 60),
                 Obj("AcDb3dSolid", (0, 0, 0), (80, 50, 20), Volume=80000.0)]
        s = BS.surinkti(dokumentas(model=model, lapai=[lapas("PD4", a3_lapas())]))
        self.assertEqual(len(s["model"]["geometrija"]), 5)          # tekstas - ne geometrija
        t = AKIS.santrauka_tekstu(s)
        self.assertIn("LINE (0,0)→(80,0) L=80", t)
        self.assertIn("CIRCLE c(40,25) R=10", t)
        self.assertIn("ARC c(0,0) R=10 0°→90°", t)
        self.assertIn("POLYLINE uždara, 8 virš., lankų 4, ilgis 251.4, plotas 3914.2, ribos 80×50 [Kontūras]", t)
        self.assertIn("3DSOLID tūris 80000, ribos 80×50×20", t)
        self.assertIn("visa geometrija telpa", t)
        lapo = t.split("Lapas „PD4“", 1)[1]
        self.assertNotIn("objektai:", lapo)                           # lape - be objektų sąrašo

    def test_santraukos_tekstas(self):
        t = AKIS.santrauka_tekstu(BS.surinkti(dokumentas(lapai=[lapas("PD4", a3_lapas())])))
        self.assertIn("Lapas „PD4“", t)
        self.assertIn("rėmelis 390", t)
        self.assertIn("77", t)


class Programa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ap = tempfile.mkdtemp()
        os.environ["BREZLY_DUOMENYS"] = cls.ap
        import brezly
        cls.B = brezly
        cls.senas_duom = brezly.DUOM    # brezly galėjo būti importuotas kito testo
        brezly.DUOM = cls.ap

    @classmethod
    def tearDownClass(cls):
        cls.B.DUOM = cls.senas_duom
        shutil.rmtree(cls.ap, ignore_errors=True)
        AI.SIUSTI = None

    def test_veiksmai_ir_gijos(self):
        T = self.B.BrezlyTvarkykle
        for k in ("/api/kor_nustatymai", "/api/kor_tikrinti_rakta", "/api/kor_kontekstas", "/api/akis", "/api/kor_klausti", "/api/kor_isvalyti"):
            self.assertIn(k, T.VEIKSMAI)
        self.assertIn("/api/kor_klausti", T.LYGIAGRETUS)          # AI - ne AutoCAD gijoje
        self.assertNotIn("/api/kor_klausti", T.GREITI)
        self.assertNotIn("/api/akis", T.LYGIAGRETUS | T.GREITI)   # AutoCAD - per eilę

    def test_nustatymai_be_rakto_atsakyme(self):
        B = self.B
        r = B.kor_nustatymai({"tiekejas": "gemini", "raktas": "AIzaSy_labai_slaptas_9999"})
        self.assertTrue(r["turi_rakta"])
        self.assertNotIn("slaptas", json.dumps(r))
        self.assertTrue(os.path.exists(os.path.join(self.ap, "ai.json")))

    def test_klausti_klaida_be_isimties(self):
        B = self.B
        B.kor_nustatymai({"tiekejas": "gemini", "raktas": "r"})
        AI.SIUSTI = t = Tinklas((429, "{}"), (429, "{}"))      # Gemini limitas -> bandomas ir Monge AI (2.4)
        r = B.kor_klausti({"tekstas": "?"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["kodas"], "limitas")
        self.assertEqual(len(t.uzklausos), 2)
        self.assertIn("Monge AI", r["klaida"])
        self.assertIn("kartoti", r["pasiulymai"])
        AI.SIUSTI = Tinklas(gemini_ats("Atsakymas"))
        r = B.kor_klausti({"tekstas": "?", "kontekstas": {"santrauka": None}})
        self.assertTrue(r["ok"])
        self.assertEqual(r["atsakymas"], "Atsakymas")

    def test_akis_imitacija(self):
        B = self.B
        B.KUREJAS["imitacija"] = "gerai"
        try:
            r = B.akis({})
        finally:
            B.KUREJAS["imitacija"] = None
        self.assertTrue(any("kairės linijos" in p["tekstas"] for p in r["pastabos"]))


if __name__ == "__main__":
    unittest.main()
