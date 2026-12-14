"""2.1: kitos programos (SOLIDWORKS, Inventor, Revit, Fusion), „Mato ekraną“, AI žymės ir modelio skaitymas be Windows."""

import base64
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)

import ai_tiekejai as AI            # noqa: E402
import jungtys as J                 # noqa: E402
import korepetitorius as K          # noqa: E402
import programos as PR              # noqa: E402
import vertimas                     # noqa: E402

LT_RAIDES = re.compile(r"[ąčęėįšųūžĄČĘĖĮŠŲŪŽ]")


class Tinklas:
    def __init__(self, *atsakymai):
        self.atsakymai, self.uzklausos = list(atsakymai), []

    def __call__(self, url, antrastes, kunas, laikas):
        self.uzklausos.append({"url": url, "kunas": json.loads(kunas)})
        kodas, d = self.atsakymai.pop(0)
        return kodas, json.dumps(d)


def gemini(tekstas):
    return 200, {"candidates": [{"content": {"parts": [{"text": tekstas}]}}]}


def ekranas():
    d, w, h = PR.paruosti(PR.imituota_nuotrauka("solidworks"))
    return {"programa": "solidworks", "pavadinimas": "SOLIDWORKS", "lango_pavadinimas": "SOLIDWORKS - [Part1]",
            "tipas": "image/jpeg", "duomenys": d, "plotis": w, "aukstis": h}


class Registras(unittest.TestCase):
    def test_visos_programos_aprasytos(self):
        self.assertEqual(list(PR.PROGRAMOS), ["autocad", "solidworks", "inventor", "revit", "fusion"])
        for pid, p in PR.PROGRAMOS.items():
            self.assertGreaterEqual(len(p["temos"]), 7, pid)
            self.assertEqual(len({t[0] for t in p["temos"]}), len(p["temos"]), pid)       # id nesikartoja
            self.assertTrue(p["taisykles"] and p["pavyzdys"], pid)
            for exe in p["procesai"]:
                self.assertTrue(exe.endswith(".exe") and exe == exe.lower(), exe)
        self.assertEqual([p["id"] for p in PR.sarasas() if p["tikrinimas"]], ["autocad", "solidworks", "inventor"])

    def test_procesas_i_programa(self):
        self.assertEqual(PR.is_exe("SLDWORKS.exe"), "solidworks")
        self.assertEqual(PR.is_exe(r"C:\Program Files\Autodesk\Revit 2025\Revit.exe"), "revit")
        self.assertEqual(PR.is_exe("Fusion360.exe"), "fusion")
        self.assertEqual(PR.is_exe("Inventor.exe"), "inventor")
        self.assertEqual(PR.is_exe("acad.exe"), "autocad")
        self.assertEqual(PR.is_exe("notepad.exe"), PR.KITA)

    def test_korepetitoriaus_temos_ta_pacios(self):
        self.assertIs(K.TEMOS, PR.PROGRAMOS["autocad"]["temos"])


class Zymes(unittest.TestCase):
    def test_istraukimas(self):
        t, z = PR.istraukti_zymes("Pažymėk [[rodyk y=371 x=52 | Sketch1]]\nTada [[RODYK x=30, y=95|„Extruded Boss/Base“]].")
        self.assertEqual(z, [{"nr": 1, "y": 371, "x": 52, "pavadinimas": "Sketch1"},
                             {"nr": 2, "y": 95, "x": 30, "pavadinimas": "Extruded Boss/Base"}])
        self.assertEqual(t, "Pažymėk **①**\nTada **②**.")

    def test_ribos_netinkamos_ir_perteklius(self):
        t, z = PR.istraukti_zymes("[[rodyk y=5000 x=3]] [[rodyk be koordinačių]] [[rodyk y=1 x=1]] [[rodyk y=2 x=2]] [[rodyk y=3 x=3]]")
        self.assertEqual(len(z), 3)
        self.assertEqual((z[0]["y"], z[0]["x"]), (1000, 3))       # 5000 -> 1000
        self.assertNotIn("[[", t)

    def test_be_zymiu(self):
        self.assertEqual(PR.istraukti_zymes("Naudok Smart Dimension."), ("Naudok Smart Dimension.", []))

    def test_ekrano_taskai(self):
        tk = PR.ekrano_taskai((100, 50, 1100, 850), [{"nr": 1, "x": 500, "y": 250, "pavadinimas": "A"}])
        self.assertEqual(tk, [{"nr": 1, "x": 600, "y": 250, "pavadinimas": "A"}])

    def test_nuotrauka_sumazinama_jpeg(self):
        from PIL import Image
        d, w, h = PR.paruosti(Image.new("RGB", (3200, 1800), (200, 200, 200)))
        self.assertEqual((w, h), (1600, 900))
        self.assertTrue(base64.b64decode(d).startswith(b"\xff\xd8"))


class Korepetitorius(unittest.TestCase):
    def setUp(self):
        self.ap = tempfile.mkdtemp()
        K.isvalyti()

    def tearDown(self):
        shutil.rmtree(self.ap, ignore_errors=True)
        AI.SIUSTI = None
        K.isvalyti()
        vertimas.nustatyti("lt")

    def test_programa_issaugoma(self):
        n = K.nustatymai(self.ap)
        self.assertEqual((n["programa"], n["programa_pasirinkta"]), ("autocad", False))
        K.issaugoti(self.ap, programa="inventor")
        n = K.nustatymai(self.ap)
        self.assertEqual((n["programa"], n["programa_pasirinkta"]), ("inventor", True))
        K.issaugoti(self.ap, programa="matlab")                    # nežinoma - nepakeičia
        self.assertEqual(K.nustatymai(self.ap)["programa"], "inventor")
        v = K.viesi(K.nustatymai(self.ap))
        self.assertEqual(v["temos"][1]["pavadinimas"], "Eskizai")
        self.assertEqual(len(v["programos"]), 5)

    def test_sistemos_instrukcija_pagal_programa(self):
        s = K.sistema("mokytis", programa="solidworks")
        self.assertIn("Dabar studentas mokosi SOLIDWORKS", s)
        self.assertIn("Padariau – patikrink", s)
        self.assertIn("Smart Dimension", s)
        self.assertIn("[[rodyk", s)
        self.assertNotIn("Nubraižiau – patikrink", s)
        r = K.sistema("mokytis", programa="revit")
        self.assertIn("Monge neskaito", r)
        self.assertIn("ekrano nuotrauk", r)
        a = K.sistema("mokytis")
        self.assertIn("Nubraižiau – patikrink", a)
        self.assertIn("Brėžinys iš 3D modelio", a)

    def test_klausimas_su_ekranu_ir_zymes(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r", programa="solidworks")
        AI.SIUSTI = t = Tinklas(gemini("Pažymėk eskizą [[rodyk y=371 x=52 | Sketch1]] ir spausk Extruded Boss/Base."))
        rez = K.klausti(self.ap, "", ekranas=ekranas())
        self.assertEqual(rez["zymes"], [{"nr": 1, "y": 371, "x": 52, "pavadinimas": "Sketch1"}])
        self.assertNotIn("[[", rez["atsakymas"])
        self.assertEqual(rez["programa"], "solidworks")
        k = t.uzklausos[0]["kunas"]
        dalys = k["contents"][-1]["parts"]
        self.assertEqual(dalys[0]["inlineData"]["mimeType"], "image/jpeg")       # Gemini: paveikslėlis prieš tekstą
        self.assertIn("SOLIDWORKS lango ekrano nuotrauka", dalys[-1]["text"])
        self.assertIn("Pažiūrėk į mano ekraną", dalys[-1]["text"])            # be teksto - numatytas klausimas
        self.assertIn("mokosi SOLIDWORKS", k["systemInstruction"]["parts"][0]["text"])
        # į istoriją nuotrauka nepatenka; kitas klausimas - be jos
        AI.SIUSTI = t2 = Tinklas(gemini("Gerai."))
        rez2 = K.klausti(self.ap, "O toliau?")
        self.assertEqual(rez2["zymes"], [])
        self.assertFalse(any("inlineData" in d for z in t2.uzklausos[0]["kunas"]["contents"] for d in z["parts"]))
        self.assertIn("(su ekrano nuotrauka)", json.dumps(t2.uzklausos[0]["kunas"], ensure_ascii=False))

    def test_modelio_kontekstas(self):
        s = J.imituota("solidworks")
        tekstas = K.konteksto_tekstas({"programa": "solidworks", "santrauka": s})
        self.assertIn("MODELIS SOLIDWORKS", tekstas)
        self.assertIn("Sketch2 - ne iki galo apibrėžtas", tekstas)
        self.assertIn("Nepriskirta medžiaga", tekstas)
        self.assertIn("ekrano nuotrauka", K.konteksto_tekstas({"programa": "fusion", "santrauka": None}))
        self.assertIn("Inventor neprijungtas", K.konteksto_tekstas({"programa": "inventor", "santrauka": None}))
        self.assertIn("AutoCAD neprijungtas", K.konteksto_tekstas({"santrauka": None}))


# ------------------------------------------------------------------ netikri COM objektai
class Obj:
    def __init__(self, **kv):
        for k, v in kv.items():
            setattr(self, k, v)


class Kol(Obj):
    """COM kolekcija: Count ir Item(1..n)."""

    def __init__(self, *el):
        super().__init__(Count=len(el))
        self._el = el

    def Item(self, i):
        return self._el[i - 1]


def sw_elem(vardas, tipas, klaida=0, isjungtas=False, eskizo_busena=None):
    f = Obj(Name=vardas, GetTypeName2=lambda: tipas, GetErrorCode=lambda: klaida, IsSuppressed=lambda: isjungtas)
    if eskizo_busena is not None:
        f.GetSpecificFeature2 = lambda: Obj(GetConstrainedStatus=lambda: eskizo_busena)
    return f


def sw_grandine(*el):
    for a, b in zip(el, el[1:]):
        a.GetNextFeature = (lambda b=b: b)
    el[-1].GetNextFeature = lambda: None
    return el[0]


class Jungtys(unittest.TestCase):
    def tearDown(self):
        vertimas.nustatyti("lt")

    def test_solidworks_dalis(self):
        pirmas = sw_grandine(sw_elem("Comments", "CommentsFolder"), sw_elem("Origin", "OriginProfileFeature"),
                             sw_elem("Front Plane", "RefPlane"), sw_elem("Sketch1", "ProfileFeature", eskizo_busena=3),
                             sw_elem("Boss-Extrude1", "Extrusion"), sw_elem("Sketch2", "ProfileFeature", eskizo_busena=2),
                             sw_elem("Fillet1", "Fillet", klaida=1), sw_elem("Cut-Extrude1", "Cut", isjungtas=True))
        doc = Obj(GetTitle=lambda: "Plokstele.SLDPRT", GetPathName=lambda: r"C:\d\Plokstele.SLDPRT", GetType=lambda: 1,
                  GetUnits=lambda: (0, 2, 8, 2, False), FirstFeature=lambda: pirmas,
                  MaterialIdName="SOLIDWORKS Materials|AISI 1020|3",
                  Extension=Obj(CreateMassProperty=lambda: Obj(Mass=0.30457, Volume=3.883e-5)))
        s = J.solidworks(Obj(ActiveDoc=doc))
        self.assertEqual((s["tipas"], s["vienetai"], s["medziaga"], s["mase_kg"], s["turis_cm3"]), ("dalis", "mm", "AISI 1020", 0.3046, 38.83))
        self.assertEqual(s["eskizai"], [{"vardas": "Sketch1", "busena": "pilnai"}, {"vardas": "Sketch2", "busena": "neapibreztas"}])
        self.assertEqual([e["vardas"] for e in s["elementai"]], ["Boss-Extrude1", "Fillet1", "Cut-Extrude1"])
        P = J.patikrinti(s)
        self.assertEqual(P[0]["lygis"], "klaida")
        self.assertIn("Fillet1", P[0]["tekstas"])
        self.assertTrue(any("Sketch2" in p["tekstas"] and p["lygis"] == "ispejimas" for p in P))
        self.assertTrue(any("Cut-Extrude1" in p["tekstas"] and p["lygis"] == "patarimas" for p in P))
        self.assertFalse(any("medžiaga" in p["tekstas"] for p in P))
        self.assertIn("Fillet1 [KLAIDA]", J.tekstu(s))

    def test_solidworks_be_failo_ir_brezinys(self):
        self.assertIsNone(J.solidworks(Obj(ActiveDoc=None)))
        lapas = Obj(GetProperties2=lambda: (12, 12, 1.0, 1.0, False, 0.42, 0.297, True), GetTemplateName=lambda: "")
        doc = Obj(GetTitle=lambda: "Plokstele - Sheet1", GetPathName=lambda: "", GetType=lambda: 3,
                  GetSheetNames=lambda: ("Sheet1",), Sheet=lambda v: lapas,
                  GetViews=lambda: ((Obj(Name="Sheet1"), Obj(GetDimensionCount4=lambda: 0), Obj(GetDimensionCount4=lambda: 0)),))
        s = J.solidworks(Obj(ActiveDoc=doc))
        self.assertEqual(s["lapai"], [{"vardas": "Sheet1", "formatas": "A3", "pirmo_kampo": False, "vaizdai": 2, "matmenys": 0,
                                       "kampinis": False, "mastelis": "1:1"}])
        tekstai = " ".join(p["tekstas"] for p in J.patikrinti(s))
        for frag in ("trečio kampo", "nėra kampinio įrašo", "nėra matmenų", "neišsaugotas"):
            self.assertIn(frag, tekstai)
        self.assertIn("TREČIO kampo projekcija", J.tekstu(s))

    def test_inventor_dalis_ir_surinkimas(self):
        cd = Obj(Sketches=Kol(Obj(Name="Sketch1", ConstraintStatus=51713), Obj(Name="Sketch2", ConstraintStatus=51715)),
                 Features=Kol(Obj(Name="Extrusion1", HealthStatus=11778, Suppressed=False),
                              Obj(Name="Fillet1", HealthStatus=11783, Suppressed=False)),
                 Parameters=Obj(UserParameters=Kol(Obj(Name="ilgis", Expression="80 mm"))),
                 MassProperties=Obj(Mass=0.31, Volume=38.8))
        doc = Obj(DisplayName="Plokstele.ipt", FullFileName=r"C:\d\Plokstele.ipt", DocumentType=12290,
                  ComponentDefinition=cd, ActiveMaterial=Obj(DisplayName="Steel"))
        s = J.inventor(Obj(ActiveDocument=doc))
        self.assertEqual(s["eskizai"][1]["busena"], "perapibreztas")
        self.assertTrue(s["elementai"][1]["klaida"])
        self.assertEqual((s["medziaga"], s["turis_cm3"], s["parametrai"][0]["israiska"]), ("Steel", 38.8, "80 mm"))
        klaidos = [p["tekstas"] for p in J.patikrinti(s) if p["lygis"] == "klaida"]
        self.assertEqual(len(klaidos), 2)
        sur = Obj(DisplayName="Mazgas.iam", FullFileName=r"C:\d\Mazgas.iam", DocumentType=12291,
                  ComponentDefinition=Obj(Occurrences=Kol(1, 2, 3), Constraints=Kol(), Joints=Kol()))
        s2 = J.inventor(Obj(ActiveDocument=sur))
        self.assertEqual((s2["detales"], s2["rysiai"]), (3, 0))
        self.assertTrue(any("nesurištos" in p["tekstas"] for p in J.patikrinti(s2)))

    def test_inventor_brezinys(self):
        lap = Obj(Name="Sheet:1", Width=42.0, Height=29.7, DrawingViews=Kol(1, 2), DrawingDimensions=Kol(), TitleBlock=None)
        doc = Obj(DisplayName="Plokstele.idw", FullFileName=r"C:\d\Plokstele.idw", DocumentType=12292,
                  Sheets=Kol(lap), StylesManager=Obj(ActiveStandardStyle=Obj(Name="Default Standard (ANSI)")))
        s = J.inventor(Obj(ActiveDocument=doc))
        self.assertEqual(s["lapai"][0]["formatas"], "A3")
        tekstai = " ".join(p["tekstas"] for p in J.patikrinti(s))
        self.assertIn("ne ISO", tekstai)
        self.assertIn("nėra kampinio įrašo", tekstai)

    def test_geras_darbas(self):
        s = J._tuscia("solidworks")
        s.update(issaugotas=True, tipas="dalis", vienetai="mm", medziaga="AISI 1020",
                 eskizai=[{"vardas": "Sketch1", "busena": "pilnai"}],
                 elementai=[{"vardas": "Boss-Extrude1", "tipas": "Extrusion", "klaida": False, "isjungtas": False}])
        self.assertEqual([p["lygis"] for p in J.patikrinti(s)], ["gerai"])

    def test_metodai_ir_savybes(self):
        class Dispatch:
            _oleobj_ = object()

            def __call__(self):
                raise AssertionError("COM objektas neturi būti kviečiamas")
        d = Dispatch()
        self.assertIs(J._met(Obj(ActiveDoc=d), "ActiveDoc"), d)
        self.assertEqual(J._met(Obj(GetTitle="jau reikšmė"), "GetTitle"), "jau reikšmė")
        self.assertEqual(J._met(Obj(), "Nera", numatyta=7), 7)
        self.assertEqual(J._met(Obj(Blogas=lambda: 1 / 0), "Blogas", numatyta="x"), "x")

    def test_formatai(self):
        self.assertEqual(J.formatas(297, 210), "A4")
        self.assertEqual(J.formatas(420, 297), "A3")
        self.assertEqual(J.formatas(500, 300), "500×300 mm")

    def test_pastabos_angliskai(self):
        vertimas.nustatyti("en")
        s = J.imituota("inventor")
        s.update(issaugotas=False, tipas="brezinys", standartas="ANSI",
                 lapai=[{"vardas": "S1", "formatas": "A3", "pirmo_kampo": False, "vaizdai": 0, "matmenys": 0, "kampinis": False, "mastelis": ""}])
        for p in J.patikrinti(s):
            self.assertFalse(LT_RAIDES.search(p["tekstas"] + p["kaip"]), p)

    def test_be_windows_aiski_klaida(self):
        with self.assertRaises(J.Klaida):
            J.santrauka("revit")


class Serveris(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ap = tempfile.mkdtemp()
        os.environ["BREZLY_DUOMENYS"] = cls.ap
        import brezly
        cls.B = brezly
        cls.senas_duom = brezly.DUOM
        brezly.DUOM = cls.ap

    @classmethod
    def tearDownClass(cls):
        cls.B.DUOM = cls.senas_duom
        cls.B.KUREJAS["imitacija"] = None
        shutil.rmtree(cls.ap, ignore_errors=True)
        AI.SIUSTI = None

    def tearDown(self):
        self.B.KUREJAS["imitacija"] = None
        AI.SIUSTI = None

    def test_veiksmai_ir_gijos(self):
        T = self.B.BrezlyTvarkykle
        for k in ("/api/programos", "/api/ekranas", "/api/ekranas_gauti", "/api/ekranas_rodyti", "/api/jungtis"):
            self.assertIn(k, T.VEIKSMAI)
        self.assertTrue({"/api/ekranas", "/api/jungtis"} <= T.LYGIAGRETUS)        # ne AutoCAD eilėje
        self.assertTrue({"/api/programos", "/api/ekranas_gauti", "/api/ekranas_rodyti"} <= T.GREITI)
        self.assertEqual([v[1:3] for v in self.B._KLAVISU_SARASAS if v[2] == "ekranas"], [("K", "ekranas")])

    def test_ekranas_ir_klausimas(self):
        B = self.B
        B.kor_nustatymai({"tiekejas": "gemini", "raktas": "r", "programa": "solidworks"})
        B.KUREJAS["imitacija"] = "gerai"
        e = B.ekranas({"programa": "solidworks"})
        self.assertTrue(e["ok"])
        self.assertNotIn("h", e)
        self.assertEqual(B.ekranas_gauti({"id": e["id"]})["duomenys"], e["duomenys"])
        AI.SIUSTI = Tinklas(gemini("Spausk čia [[rodyk y=95 x=30 | Extruded Boss/Base]]."))
        r = B.kor_klausti({"tekstas": "Ką spausti?", "programa": "solidworks", "ekranas_id": e["id"],
                           "kontekstas": {"programa": "solidworks", "santrauka": None}})
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["zymes"][0]["pavadinimas"], "Extruded Boss/Base")
        r = B.kor_klausti({"tekstas": "?", "ekranas_id": 99999})
        self.assertEqual((r["ok"], r["kodas"]), (False, "priedas"))
        self.assertFalse(B.ekranas_rodyti({"id": e["id"], "zymes": r and [{"x": 1, "y": 1}]})["ok"])     # be lango rankenos
        for _ in range(B.MAKS_EKRANU + 2):
            B.ekranas({})
        self.assertLessEqual(len(B.EKRANAI["sar"]), B.MAKS_EKRANU)

    def test_jungtis(self):
        B = self.B
        self.assertTrue(B.jungtis({"programa": "revit"})["neskaito"])
        B.KUREJAS["imitacija"] = "gerai"
        r = B.jungtis({"programa": "inventor"})
        self.assertTrue(r["prisijungta"])
        self.assertTrue(any("Sketch2" in p["tekstas"] for p in r["pastabos"]))
        self.assertEqual(B.programos_sarasas()["virsuje"], "solidworks")

    def test_ne_windows(self):
        B = self.B
        if B.WINDOWS:
            self.skipTest("Windows")
        self.assertFalse(B.ekranas({"programa": "fusion"})["ok"])
        self.assertTrue(B.jungtis({"programa": "solidworks"})["klaida"])


if __name__ == "__main__":
    unittest.main()
