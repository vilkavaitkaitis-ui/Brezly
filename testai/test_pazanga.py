"""2.3: mokymosi kelias - temų pažanga, pokalbis tarp paleidimų ir užduoties planas (varnelių sąrašas)."""

import base64
import json
import os
import shutil
import sys
import tempfile
import unittest

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)

import ai_tiekejai as AI            # noqa: E402
import korepetitorius as K          # noqa: E402
import pazanga as PZ                # noqa: E402
import programos as PR              # noqa: E402
import vertimas                     # noqa: E402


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
    d, w, h = PR.paruosti(PR.imituota_nuotrauka("autocad"))
    return {"programa": "autocad", "pavadinimas": "AutoCAD", "lango_pavadinimas": "AutoCAD - [Drawing1.dwg]",
            "tipas": "image/jpeg", "duomenys": d, "plotis": w, "aukstis": h}


def sistemos(uzklausa):
    return uzklausa["kunas"]["systemInstruction"]["parts"][0]["text"]


class Zymes(unittest.TestCase):
    def test_tema_ismokta_atlikta(self):
        t, iv = PZ.istraukti("Puiku, viskas teisingai!\n[[ismokta sluoksniai]]\n[[atlikta 2, 3]]\nKita tema - matmenys.\n[[tema matmenys]]", "autocad")
        self.assertEqual(t, "Puiku, viskas teisingai!\nKita tema - matmenys.")
        self.assertEqual(iv["ismokta"], ["sluoksniai"])
        self.assertEqual(iv["tema"], "matmenys")
        self.assertEqual(iv["atlikta"], [2, 3])
        self.assertIsNone(iv["planas"])

    def test_nezinoma_tema_ir_pavadinimas(self):
        _, iv = PZ.istraukti("[[ismokta python]] [[ismokta Matmenys]] [[išmokta „Sluoksniai ir linijų tipai“]]", "autocad")
        self.assertEqual(iv["ismokta"], ["matmenys", "sluoksniai"])       # nežinoma - ignoruojama, pavadinimas tinka
        _, iv = PZ.istraukti("[[tema eskizai]]", "solidworks")
        self.assertEqual(iv["tema"], "eskizai")

    def test_planas_su_zyme(self):
        ats = ("Štai planas:\n[[planas | PD5 korpusas]]\n1. Atidaryk **A3** šabloną\n2. Nubraižyk `RECTANG` 120×80\n\n"
               "3. Sudėk matmenis\nPradėk nuo 1 žingsnio.")
        t, iv = PZ.istraukti(ats, "autocad")
        self.assertNotIn("[[", t)
        self.assertIn("1. Atidaryk **A3** šabloną", t)                     # sąrašas lieka pokalbyje
        self.assertEqual(iv["planas"]["pavadinimas"], "PD5 korpusas")
        self.assertEqual([p["tekstas"] for p in iv["planas"]["punktai"]],
                         ["Atidaryk A3 šabloną", "Nubraižyk RECTANG 120×80", "Sudėk matmenis"])
        self.assertFalse(any(p["atlikta"] for p in iv["planas"]["punktai"]))

    def test_planas_be_zymes_tik_su_uzduotimi(self):
        ats = "Užduotis aiški.\n1. Lapas A3\n2. Vaizdai\n3. Matmenys\n4. PDF"
        self.assertIsNone(PZ.istraukti(ats, "autocad")[1]["planas"])
        _, iv = PZ.istraukti(ats, "autocad", uzduotis_ikelta=True, uzduoties_vardas="PD5.pdf")
        self.assertEqual(iv["planas"]["pavadinimas"], "PD5.pdf")
        self.assertEqual(len(iv["planas"]["punktai"]), 4)
        _, iv = PZ.istraukti("1. Tik\n2. Du", "autocad", uzduotis_ikelta=True)
        self.assertIsNone(iv["planas"])                                   # per trumpas - ne planas

    def test_plano_riba(self):
        ats = "[[planas | Ilgas]]\n" + "\n".join(f"{i}. Žingsnis {i}" for i in range(1, 20))
        self.assertEqual(len(PZ.istraukti(ats, "autocad")[1]["planas"]["punktai"]), PZ.MAKS_PLANO)


class Pazanga(unittest.TestCase):
    def setUp(self):
        self.ap = tempfile.mkdtemp()
        PZ.pamirsti_atminti()

    def tearDown(self):
        shutil.rmtree(self.ap, ignore_errors=True)
        PZ.pamirsti_atminti()

    def test_rankinis_ir_testi(self):
        v = PZ.viesa(self.ap, "autocad")
        self.assertEqual((v["ismokta"], v["is_viso"], v["dabartine"]), (0, 10, None))
        PZ.dabartine(self.ap, "autocad", "linijos")
        PZ.pazymeti(self.ap, "autocad", "pradzia", True, "ai")
        v = PZ.viesa(self.ap, "autocad")
        self.assertEqual(v["dabartine"], "linijos")
        self.assertEqual(v["temos"][0], {"id": "pradzia", "pavadinimas": "Pirmi žingsniai", "ismokta": True, "kas": "ai"})
        PZ.pazymeti(self.ap, "autocad", "linijos", True)                  # dabartinė išmokta - siūloma kita neišmokta
        self.assertEqual(PZ.viesa(self.ap, "autocad")["dabartine"], "redagavimas")
        PZ.pazymeti(self.ap, "autocad", "pradzia", False)                 # studentas nuėmė varnelę
        self.assertEqual(PZ.viesa(self.ap, "autocad")["ismokta"], 1)
        self.assertFalse(PZ.pazymeti(self.ap, "autocad", "nera", True))
        self.assertEqual(PZ.viesa(self.ap, "solidworks")["ismokta"], 0)    # kitos programos pažanga atskira
        self.assertIn("išmokta 1 iš 10 temų - Linijos ir koordinatės", PZ.tekstas_ai(self.ap, "autocad"))

    def test_sugadintas_failas(self):
        with open(os.path.join(self.ap, "pazanga.json"), "w", encoding="utf-8") as f:
            f.write("[blogas")
        self.assertEqual(PZ.viesa(self.ap, "autocad")["ismokta"], 0)
        self.assertTrue(PZ.pazymeti(self.ap, "autocad", "3d", True))


class Pokalbis(unittest.TestCase):
    def setUp(self):
        self.ap = tempfile.mkdtemp()
        K.isvalyti()
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")

    def tearDown(self):
        shutil.rmtree(self.ap, ignore_errors=True)
        AI.SIUSTI = None
        K.isvalyti()
        vertimas.nustatyti("lt")

    def test_mokymosi_ciklas_ir_atkurimas(self):
        AI.SIUSTI = t = Tinklas(
            gemini("[[tema sluoksniai]]\nSluoksniai - tai...\n1) Sukurk sluoksnį KONTURAS.\nSpausk „Nubraižiau – patikrink“."),
            gemini("Teisingai! [[ismokta sluoksniai]]\nKita tema: Matmenys. Spauskit ten [[rodyk y=100 x=200 | Layers]]"))
        r1 = K.klausti(self.ap, "Išmokyk mane: Sluoksniai ir linijų tipai.", tema="sluoksniai")
        self.assertEqual(r1["pazanga"]["dabartine"], "sluoksniai")
        self.assertNotIn("[[", r1["atsakymas"])
        s1 = sistemos(t.uzklausos[0])
        self.assertIn("4. [sluoksniai] Sluoksniai ir linijų tipai", s1)                # temų ID AI
        self.assertIn("[[ismokta ID]]", s1)
        self.assertIn("išmokta 0 iš 10", s1)
        r2 = K.klausti(self.ap, "Nubraižiau – patikrink.", ekranas=ekranas())
        self.assertEqual(r2["ivykiai"]["ismokta"], [])                  # 2.4: pirma mini testas
        self.assertEqual(r2["ivykiai"]["testas"], [{"id": "sluoksniai", "pavadinimas": "Sluoksniai ir linijų tipai"}])
        self.assertFalse(r2["pazanga"]["temos"][3]["ismokta"])
        self.assertTrue(r2["pazanga"]["temos"][3]["testas"])
        self.assertEqual(r2["pazanga"]["dabartine"], "sluoksniai")
        self.assertEqual(len(r2["zymes"]), 1)
        # naujas paleidimas: atmintis tuščia, pokalbis atkuriamas iš disko
        K.isvalyti()
        s = PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "autocad"))
        self.assertEqual([z["role"] for z in s["zinutes"]], ["user", "assistant"] * 2)
        self.assertEqual(s["zinutes"][0]["tekstas"], "Išmokyk mane: Sluoksniai ir linijų tipai.")
        self.assertTrue(s["zinutes"][2]["ekranas"].startswith("data:image/jpeg;base64,/9j/"))
        self.assertEqual(s["zinutes"][3]["ekranas"], s["zinutes"][2]["ekranas"])
        self.assertEqual(s["zinutes"][3]["zymes"][0]["pavadinimas"], "Layers")
        self.assertEqual(s["zinutes"][2]["ekrPav"], "AutoCAD lango nuotrauka")
        nuotr = os.listdir(os.path.join(self.ap, "pokalbiai", "nuotraukos"))
        self.assertEqual(len(nuotr), 1)
        # AI istorija tęsiasi po paleidimo, be nuotraukų
        AI.SIUSTI = t3 = Tinklas(gemini("Taip."))
        K.klausti(self.ap, "O toliau?")
        k = t3.uzklausos[0]["kunas"]
        self.assertEqual(len(k["contents"]), 5)
        self.assertFalse(any("inlineData" in d for z in k["contents"] for d in z["parts"]))
        self.assertIn("(su ekrano nuotrauka) Nubraižiau – patikrink.", json.dumps(k, ensure_ascii=False))
        self.assertIn("išmokta 0 iš 10 temų", sistemos(t3.uzklausos[0]))
        self.assertIn("Laukia mini testo (studentas dar neatsakė į klausimus): Sluoksniai", sistemos(t3.uzklausos[0]))

    def test_uzduoties_planas_ir_atlikta(self):
        AI.SIUSTI = t = Tinklas(
            gemini("Gera užduotis.\n[[planas | PD5 korpusas]]\n1. Lapas A3\n2. Priekinis vaizdas\n3. Pjūvis A-A\n4. Matmenys"),
            gemini("Vaizdas teisingas. [[atlikta 2]]"))
        r = K.klausti(self.ap, "", priedas={"tipas": "application/pdf", "duomenys": "data:application/pdf;base64,QUJD", "vardas": "PD5.pdf"})
        self.assertTrue(r["ivykiai"]["planas"])
        self.assertEqual(r["planas"]["pavadinimas"], "PD5 korpusas")
        self.assertEqual(len(r["planas"]["punktai"]), 4)
        self.assertTrue(PZ.atlikta(self.ap, PZ.aktyvus(self.ap, "autocad"), 1, True))          # studentas pažymėjo pats
        K.isvalyti()                                                      # paleidimas iš naujo
        r2 = K.klausti(self.ap, "Nubraižiau – patikrink.")
        self.assertEqual(t.uzklausos[1]["kunas"]["contents"][-1]["parts"][0]["inlineData"]["data"], "QUJD")   # užduotis iš disko
        s = sistemos(t.uzklausos[1])
        self.assertIn("UŽDUOTIES PLANAS „PD5 korpusas“", s)
        self.assertIn("1. [x] Lapas A3", s)
        self.assertIn("2. [ ] Priekinis vaizdas", s)
        self.assertEqual([(p["atlikta"], p["kas"]) for p in r2["planas"]["punktai"]],
                         [(True, "studentas"), (True, "ai"), (False, ""), (False, "")])
        self.assertEqual(PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "autocad"))["uzduotis"], "PD5.pdf")
        # 2.4 „Naujas pokalbis“ - tuščias naujas pokalbis, senas lieka „Naujausiuose“, pažanga lieka
        senas = PZ.aktyvus(self.ap, "autocad")
        PZ.pazymeti(self.ap, "autocad", "pradzia", True)
        naujas = K.isvalyti(self.ap, "autocad")
        self.assertNotEqual(naujas, senas)
        s = PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "autocad"))
        self.assertEqual((s["zinutes"], s["planas"], s["uzduotis"]), ([], None, ""))
        self.assertEqual([p["id"] for p in PZ.sarasas(self.ap)], [senas])
        self.assertEqual(PZ.sarasas(self.ap)[0]["pavadinimas"], "PD5 korpusas")
        self.assertEqual(K.isvalyti(self.ap, "autocad"), naujas)          # tuščias pernaudojamas
        # ištrynus iš sąrašo - dingsta ir užduoties failas
        self.assertTrue(PZ.istrinti(self.ap, senas))
        self.assertEqual(PZ.sarasas(self.ap), [])
        self.assertEqual(os.listdir(os.path.join(self.ap, "pokalbiai", "uzduotys")), [])
        self.assertTrue(PZ.viesa(self.ap, "autocad")["temos"][0]["ismokta"])
        self.assertEqual(PZ.viesa(self.ap, "autocad")["ismokta"], 1)

    def test_programos_atskirai(self):
        AI.SIUSTI = Tinklas(gemini("AutoCAD atsakymas"), gemini("SW atsakymas"))
        K.klausti(self.ap, "Apie AutoCAD")
        K.klausti(self.ap, "Apie SOLIDWORKS", programa="solidworks")
        self.assertEqual(PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "autocad"))["zinutes"][1]["tekstas"], "AutoCAD atsakymas")
        self.assertEqual(PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "solidworks"))["zinutes"][1]["tekstas"], "SW atsakymas")

    def test_senos_nuotraukos_trinamos(self):
        AI.SIUSTI = Tinklas(*[gemini(f"Ats {i}") for i in range(PZ.MAKS_SAUGOMA // 2 + 2)])
        K.klausti(self.ap, "Su nuotrauka", ekranas=ekranas())
        aplankas = os.path.join(self.ap, "pokalbiai", "nuotraukos")
        self.assertEqual(len(os.listdir(aplankas)), 1)
        for i in range(PZ.MAKS_SAUGOMA // 2 + 1):
            K.klausti(self.ap, f"Klausimas {i}")
        self.assertEqual(len(PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "autocad"))["zinutes"]), PZ.MAKS_SAUGOMA)
        self.assertEqual(os.listdir(aplankas), [])

    def test_istrinti_viska(self):
        AI.SIUSTI = Tinklas(gemini("Ats [[ismokta pradzia]]"))
        K.klausti(self.ap, "Labas", ekranas=ekranas())
        PZ.istrinti_viska(self.ap)
        self.assertFalse(os.path.exists(os.path.join(self.ap, "pokalbiai")))
        self.assertEqual(PZ.viesa(self.ap, "autocad")["ismokta"], 0)
        self.assertEqual(PZ.sasajai(self.ap, PZ.aktyvus(self.ap, "autocad"))["zinutes"], [])

    def test_telefonui_be_zymiu(self):
        s = K.sistema("mokytis", telefonas=True, pazangos="STUDENTO PAŽANGA: x")
        self.assertNotIn("[[ismokta", s)
        self.assertNotIn("STUDENTO PAŽANGA", s)
        self.assertNotIn("[pradzia]", s)


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ap = tempfile.mkdtemp()
        os.environ["BREZLY_DUOMENYS"] = cls.ap
        import brezly
        cls.B = brezly
        cls.senas_duom = brezly.DUOM
        brezly.DUOM = cls.ap
        K.isvalyti()

    @classmethod
    def tearDownClass(cls):
        cls.B.DUOM = cls.senas_duom
        shutil.rmtree(cls.ap, ignore_errors=True)
        AI.SIUSTI = None
        K.isvalyti()

    def test_marsrutai(self):
        T = self.B.BrezlyTvarkykle
        for k in ("/api/kor_pokalbis", "/api/kor_pazanga"):
            self.assertIn(k, T.VEIKSMAI)
            self.assertIn(k, T.GREITI)                    # be AutoCAD - nelaukia eilės

    def test_pazanga_ir_pokalbis(self):
        B = self.B
        B.kor_nustatymai({"tiekejas": "gemini", "raktas": "r"})
        AI.SIUSTI = Tinklas(gemini("[[planas | Plokštelė]]\n1. A\n2. B\n3. C"))
        r = B.kor_klausti({"tekstas": "Planas?", "programa": "inventor", "tema": "eskizai"})
        self.assertTrue(r["ok"])
        self.assertEqual(r["pazanga"]["dabartine"], "eskizai")
        r = B.kor_pazanga({"programa": "inventor", "tema": "eskizai", "ismokta": True})
        self.assertFalse(r["ok"])                                  # 2.4: varnelę uždeda tik mini testas
        self.assertEqual(r["kodas"], "testas")
        AI.SIUSTI = Tinklas(gemini('{"klausimai": [' + ",".join(
            '{"k": "K%d", "v": ["a", "b", "c", "d"], "t": 1, "p": "nes"}' % i for i in range(3)) + "]}"))
        t = B.kor_testas({"programa": "inventor", "tema": "eskizai"})
        self.assertTrue(t["ok"])
        self.assertNotIn("t", t["klausimai"][0])                   # teisingas atsakymas sąsajai nesiunčiamas
        r = B.kor_testas_atsakyti({"id": t["id"], "atsakymai": [1, 1, 0]})
        self.assertTrue(r["islaikyta"])
        self.assertTrue(r["pazanga"]["temos"][1]["ismokta"])
        r = B.kor_pazanga({"programa": "inventor", "punktas": 3, "atlikta": True})
        self.assertTrue(r["planas"]["punktai"][2]["atlikta"])
        self.assertFalse(B.kor_pazanga({"programa": "inventor", "punktas": 9, "atlikta": True})["ok"])
        self.assertFalse(B.kor_pazanga({"programa": "inventor", "tema": "x"})["ok"])
        p = B.kor_pokalbis({"programa": "inventor"})
        self.assertEqual(len(p["zinutes"]), 2)
        self.assertEqual(p["pazanga"]["ismokta"], 1)
        self.assertIsNone(B.kor_pazanga({"programa": "inventor", "planas_istrinti": True})["planas"])
        B.kor_isvalyti({"programa": "inventor"})
        self.assertEqual(B.kor_pokalbis({"programa": "inventor"})["zinutes"], [])
        B.kor_isvalyti({"viskas": True})
        self.assertEqual(B.kor_pokalbis({"programa": "inventor"})["pazanga"]["ismokta"], 0)


if __name__ == "__main__":
    unittest.main()
