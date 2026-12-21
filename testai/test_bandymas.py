"""2.4 bandomoji: planai ir ribos, kurso reikalavimai, mini testas, atsarginis AI ir atskiras „Monge Bandymas“."""

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)

import ai_tiekejai as AI            # noqa: E402
import korepetitorius as K          # noqa: E402
import mini_testas as MT            # noqa: E402
import pazanga as PZ                # noqa: E402
import planai as PL                 # noqa: E402
import reikalavimai as R            # noqa: E402
import vertimas                     # noqa: E402


class Tinklas:
    def __init__(self, *atsakymai):
        self.atsakymai, self.uzklausos = list(atsakymai), []

    def __call__(self, url, antrastes, kunas, laikas):
        self.uzklausos.append({"url": url, "kunas": json.loads(kunas)})
        kodas, d = self.atsakymai.pop(0)
        return kodas, d if isinstance(d, str) else json.dumps(d)


def gemini(tekstas):
    return 200, {"candidates": [{"content": {"parts": [{"text": tekstas}]}}]}


def groq(tekstas):
    return 200, {"choices": [{"message": {"content": tekstas}}]}


class Diena:
    def __init__(self, d):
        self.d = d

    def __call__(self):
        return self.d


class Aplankas(unittest.TestCase):
    def setUp(self):
        self.ap = tempfile.mkdtemp()
        vertimas.nustatyti("lt")
        K.isvalyti()

    def tearDown(self):
        shutil.rmtree(self.ap, ignore_errors=True)
        AI.SIUSTI = None
        PL.SIANDIEN = None
        K.isvalyti()


class Planai(Aplankas):
    def test_nemokamo_ribos(self):
        PL.SIANDIEN = Diena(datetime.date(2026, 12, 21))          # pirmadienis
        for _ in range(3):
            self.assertIsNone(PL.galima(self.ap, patikra=True))
            PL.skaiciuoti(self.ap, patikra=True)
        self.assertIn("patikras", PL.galima(self.ap, patikra=True))
        self.assertIsNone(PL.galima(self.ap))                    # paprastas klausimas - dar galima
        for _ in range(7):
            PL.skaiciuoti(self.ap)
        self.assertIn("10 nemokamų klausimų", PL.galima(self.ap))
        v = PL.viesas(self.ap)
        self.assertEqual((v["planas"], v["liko"]["klausimai_dienai"], v["liko"]["patikros_savaitei"]), ("nemokamas", 0, 0))
        PL.SIANDIEN = Diena(datetime.date(2026, 12, 22))          # nauja diena, ta pati savaitė
        self.assertIsNone(PL.galima(self.ap))
        self.assertIsNotNone(PL.galima(self.ap, patikra=True))
        PL.SIANDIEN = Diena(datetime.date(2026, 12, 28))          # nauja savaitė
        self.assertIsNone(PL.galima(self.ap, patikra=True))

    def test_bandomasis_raktas_ir_galiojimas(self):
        PL.SIANDIEN = Diena(datetime.date(2026, 12, 21))
        raktas = PL.bandomasis_raktas("studentas", "ab12")
        self.assertRegex(raktas, r"^MONGE-MEN-AB12-[0-9A-F]{4}$")
        self.assertEqual(PL.tikrinti_rakta(raktas.lower()), "studentas")
        self.assertIsNone(PL.tikrinti_rakta(raktas[:-1] + ("0" if raktas[-1] != "0" else "1")))
        self.assertEqual(PL.aktyvuoti(self.ap, "MONGE-MEN-0000-0000")[0], False)
        for _ in range(10):
            PL.skaiciuoti(self.ap)
        ok, _ = PL.aktyvuoti(self.ap, raktas)
        self.assertTrue(ok)
        v = PL.viesas(self.ap)
        self.assertEqual((v["planas"], v["mokamas"], v["galioja_iki"]), ("studentas", True, "2027-01-20"))
        self.assertIsNone(PL.galima(self.ap))                    # be dienos ribos
        self.assertIsNone(PL.galima(self.ap, patikra=True))
        PL.SIANDIEN = Diena(datetime.date(2027, 1, 21))           # baigėsi -> nemokamas
        v = PL.viesas(self.ap)
        self.assertEqual((v["planas"], v["pasibaige"]), ("nemokamas", True))

    def test_saziningo_naudojimo_riba_ir_nunulinti(self):
        PL.SIANDIEN = Diena(datetime.date(2026, 12, 21))
        PL.aktyvuoti(self.ap, PL.bandomasis_raktas("semestras"))
        d = json.load(open(os.path.join(self.ap, "planas.json"), encoding="utf-8"))
        d["skaitikliai"]["klausimai_30d"] = 600
        json.dump(d, open(os.path.join(self.ap, "planas.json"), "w", encoding="utf-8"))
        self.assertIn("600", PL.galima(self.ap))
        PL.nunulinti(self.ap)
        self.assertIsNone(PL.galima(self.ap))
        PL.nemokamas(self.ap)
        self.assertEqual(PL.viesas(self.ap)["planas"], "nemokamas")


class Reikalavimai(Aplankas):
    def test_is_teksto_ir_ai(self):
        self.assertEqual(R.is_teksto("1. A3 formatas\n- Rėmelis 20 mm iš kairės\n\n• ok\n**Šriftas ISOCPEUR 3,5**"),
                         ["A3 formatas", "Rėmelis 20 mm iš kairės", "Šriftas ISOCPEUR 3,5"])
        pav, t = R.is_ai_atsakymo('```json\n{"pavadinimas": "PD5 reikalavimai", "taisykles": ["A3 lapas", "A3 lapas", "x", "Mastelis 1:2"]}\n```')
        self.assertEqual((pav, t), ("PD5 reikalavimai", ["A3 lapas", "Mastelis 1:2"]))
        self.assertEqual(R.is_ai_atsakymo("nėra json"), (None, []))

    def test_saugojimas_ir_instrukcija(self):
        R.issaugoti(self.ap, "autocad", ["A3 lapas", "Šriftas 3,5 mm"], "PD5")
        R.prideti(self.ap, "autocad", "Sluoksnis MATMENYS")
        R.trinti(self.ap, "autocad", 1)
        d = R.gauti(self.ap, "autocad")
        self.assertEqual([t["tekstas"] for t in d["taisykles"]], ["Šriftas 3,5 mm", "Sluoksnis MATMENYS"])
        self.assertIsNone(R.gauti(self.ap, "solidworks"))       # kiekvienai programai atskirai
        AI.SIUSTI = t = Tinklas(gemini("Gerai."))
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")
        K.klausti(self.ap, "Patikrink")
        s = t.uzklausos[0]["kunas"]["systemInstruction"]["parts"][0]["text"]
        self.assertIn("KURSO REIKALAVIMAI (AutoCAD, „PD5“)", s)
        self.assertIn("2. Sluoksnis MATMENYS", s)
        R.istrinti(self.ap, "autocad")
        self.assertEqual(R.tekstas_ai(self.ap, "autocad"), "")

    def test_lapo_nuskaitymas_su_ai(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")
        AI.SIUSTI = t = Tinklas(gemini('{"pavadinimas": "IG reikalavimai", "taisykles": ["A3 formatas", "Rėmelis 20 mm iš kairės"]}'))
        d = K.istraukti_reikalavimus(self.ap, "autocad", {"tipas": "application/pdf", "duomenys": "QUJD", "vardas": "reik.pdf"})
        self.assertEqual(d["saltinis"], "pdf")
        self.assertEqual(len(d["taisykles"]), 2)
        self.assertIn("inlineData", json.dumps(t.uzklausos[0]["kunas"]))

    def test_pdf_su_monge_ai_aiski_klaida(self):
        K.issaugoti(self.ap, tiekejas="monge")
        with self.assertRaises(AI.AIKlaida) as k:
            K.istraukti_reikalavimus(self.ap, "autocad", {"tipas": "application/pdf", "duomenys": "QUJD", "vardas": "r.pdf"})
        self.assertEqual(k.exception.kodas, "priedas")
        self.assertIn("nuotrauką", k.exception.pranesimas)


class MiniTestas(Aplankas):
    def test_autocad_is_pamoku_be_interneto(self):
        AI.SIUSTI = Tinklas()                                   # jokio tinklo
        t = K.sudaryti_testa(self.ap, "autocad", "matmenys")
        self.assertEqual(len(t["klausimai"]), 3)
        self.assertTrue(all("t" not in q for q in t["klausimai"]))
        en = MT.is_pamoku("autocad", "pradzia", "en", seklos=1)
        self.assertNotRegex(json.dumps(en, ensure_ascii=False), r"[ąčęėįšųūž]")

    def test_vertinimas(self):
        t = MT.pradeti("solidworks", "eskizai", [{"k": f"K{i}", "v": ["a", "b"], "t": 1, "p": ""} for i in range(3)])
        r = MT.atsakyti(t["id"], [1, 0, 1])
        self.assertEqual((r["teisingi"], r["islaikyta"], r["klaidos"]), (2, True, ["K1"]))
        self.assertIsNone(MT.atsakyti(t["id"], [1, 1, 1]))      # vienkartinis
        t = MT.pradeti("solidworks", "eskizai", [{"k": f"K{i}", "v": ["a", "b"], "t": 1, "p": ""} for i in range(3)])
        self.assertFalse(MT.atsakyti(t["id"], [0, 0, 1])["islaikyta"])

    def test_ai_sudaro_kitoms_programoms(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")
        AI.SIUSTI = Tinklas(gemini('{"klausimai": [{"k": "Kur eskizas?", "v": ["a", "b", "c", "d"], "t": 2, "p": "nes"},'
                                   '{"k": "blogas", "v": ["a"], "t": 0}, {"k": "Q2", "v": ["a", "b", "c", "d"], "t": 0}]}'))
        t = K.sudaryti_testa(self.ap, "solidworks", "eskizai")
        self.assertEqual([q["k"] for q in t["klausimai"]], ["Kur eskizas?", "Q2"])
        self.assertEqual(t["reikia"], 2)

    def test_ai_zyme_laukia_testo(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")
        AI.SIUSTI = Tinklas(gemini("Puiku! [[ismokta pradzia]]"))
        r = K.klausti(self.ap, "Nubraižiau – patikrink.")
        self.assertEqual(r["ivykiai"]["testas"][0]["id"], "pradzia")
        self.assertFalse(PZ.viesa(self.ap, "autocad")["temos"][0]["ismokta"])
        PZ.pazymeti(self.ap, "autocad", "pradzia", True, "testas")
        v = PZ.viesa(self.ap, "autocad")["temos"][0]
        self.assertEqual((v["ismokta"], v["kas"], v.get("testas")), (True, "testas", None))


class AtsarginisAI(Aplankas):
    def test_monge_limitas_atsako_gemini(self):
        n = K.issaugoti(self.ap, tiekejas="gemini", raktas="mano")
        K.issaugoti(self.ap, tiekejas="monge")
        AI.SIUSTI = t = Tinklas((429, "{}"), gemini("Atsakė Gemini"))
        r = K.klausti(self.ap, "Kas yra OFFSET?")
        self.assertEqual(r["atsakymas"], "Atsakė Gemini")
        self.assertEqual(r["atsarginis"]["tiekejas"], "Google Gemini")
        self.assertIn("generativelanguage", t.uzklausos[1]["url"])
        self.assertTrue(n)

    def test_raktas_neteisingas_nebando_kito(self):
        K.issaugoti(self.ap, tiekejas="groq", raktas="blogas")
        AI.SIUSTI = t = Tinklas((401, "{}"))
        with self.assertRaises(AI.AIKlaida) as k:
            K.klausti(self.ap, "?")
        self.assertEqual((k.exception.kodas, len(t.uzklausos)), ("raktas", 1))
        self.assertEqual(K.pasiulymai("raktas", K.nustatymai(self.ap)), ["nustatymai"])

    def test_pdf_nesiunciamas_tiekejui_kuris_jo_neskaito(self):
        K.issaugoti(self.ap, tiekejas="groq", raktas="g")
        K.issaugoti(self.ap, tiekejas="gemini", raktas="m")
        n = K.nustatymai(self.ap)
        zin = [{"role": "user", "tekstas": "x", "priedai": [{"tipas": "application/pdf", "duomenys": "QQ"}]}]
        self.assertEqual(K._atsarginiai(n, zin), [])             # Monge AI ir Groq PDF neskaito
        self.assertEqual(K._atsarginiai({**n, "tiekejas": "monge"}, zin), ["gemini"])

    def test_pasiulymai(self):
        n = K.nustatymai(self.ap)
        self.assertEqual(K.pasiulymai("limitas", n), ["kartoti", "raktas"])
        self.assertEqual(K.pasiulymai("tinklas", n), ["kartoti"])


class Api(unittest.TestCase):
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
        shutil.rmtree(cls.ap, ignore_errors=True)
        AI.SIUSTI = None
        K.isvalyti()

    def test_marsrutai(self):
        T = self.B.BrezlyTvarkykle
        for k in ("/api/kor_planas", "/api/kor_reikalavimai", "/api/kor_testas", "/api/kor_testas_atsakyti"):
            self.assertIn(k, T.VEIKSMAI)
        self.assertIn("/api/kor_reikalavimai", T.LYGIAGRETUS)    # AI - ne AutoCAD eilėje
        self.assertIn("/api/kor_testas", T.LYGIAGRETUS)

    def test_riba_ir_skaiciavimas(self):
        B = self.B
        B.kor_nustatymai({"tiekejas": "gemini", "raktas": "r"})
        PL.nemokamas(self.ap)
        PL.nunulinti(self.ap)
        AI.SIUSTI = Tinklas((500, "{}"), (500, "{}"))
        self.assertFalse(B.kor_klausti({"tekstas": "?"})["ok"])
        self.assertEqual(PL.viesas(self.ap)["naudota"]["klausimai_dienos"], 0)   # nepavykęs neskaičiuojamas
        for _ in range(3):
            AI.SIUSTI = Tinklas(gemini("Gerai"))
            r = B.kor_klausti({"tekstas": "Patikrink", "patikra": True})
            self.assertTrue(r["ok"])
        self.assertEqual(r["monge_planas"]["liko"]["patikros_savaitei"], 0)
        r = B.kor_klausti({"tekstas": "Patikrink", "patikra": True})
        self.assertEqual((r["ok"], r["kodas"], r["pasiulymai"]), (False, "riba", ["planai"]))
        r = B.kor_klausti({"tekstas": "Patikrink", "rezimas": "atsiskaitymas"})   # atsiskaitymas - irgi patikra
        self.assertEqual(r["kodas"], "riba")

    def test_planas_api(self):
        B = self.B
        self.assertFalse(B.kor_planas({"raktas": "MONGE-MEN-1111-2222"})["ok"])
        r = B.kor_planas({"raktas": PL.bandomasis_raktas("savaite")})
        self.assertEqual(r["monge_planas"]["planas"], "savaite")
        if not B.BANDYMAS:
            self.assertFalse(B.kor_planas({"isbandyti": "studentas"})["ok"])   # tik bandomojoje versijoje
        B.kor_planas({"nemokamas": True})
        self.assertEqual(B.kor_planas({})["monge_planas"]["planas"], "nemokamas")

    def test_reikalavimai_api(self):
        B = self.B
        r = B.kor_reikalavimai({"programa": "inventor", "tekstas": "A3 lapas\nMastelis 1:1"})
        self.assertEqual(len(r["reikalavimai"]["taisykles"]), 2)
        self.assertFalse(B.kor_reikalavimai({"programa": "inventor", "tekstas": "  "})["ok"])
        r = B.kor_reikalavimai({"programa": "inventor", "trinti": 1})
        self.assertEqual(r["reikalavimai"]["taisykles"][0]["tekstas"], "Mastelis 1:1")
        self.assertIsNone(B.kor_reikalavimai({"programa": "inventor", "istrinti": True})["reikalavimai"])

    def test_naujausi_api(self):
        B = self.B
        B.kor_nustatymai({"tiekejas": "gemini", "raktas": "r", "programa": "autocad"})
        PL.nunulinti(self.ap)
        AI.SIUSTI = Tinklas(gemini("A"), gemini("B"))
        r1 = B.kor_klausti({"tekstas": "Pirmas", "programa": "inventor"})
        n = B.kor_isvalyti({"programa": "inventor"})
        self.assertNotEqual(n["id"], r1["pokalbis"])
        B.kor_klausti({"tekstas": "Antras", "programa": "inventor", "pokalbis": n["id"]})
        L = B.kor_pokalbiai({})["pokalbiai"]
        self.assertEqual({p["pavadinimas"] for p in L} >= {"Pirmas", "Antras"}, True)
        r = B.kor_pokalbis({"id": r1["pokalbis"]})
        self.assertEqual((r["id"], r["programa"], r["zinutes"][0]["tekstas"]), (r1["pokalbis"], "inventor", "Pirmas"))
        self.assertEqual(B.kor_nustatymai({})["programa"], "inventor")       # atidarius - persijungia programa
        r = B.kor_pokalbis({"programa": "inventor", "tema": "eskizai"})
        self.assertEqual((r["tema"], r["zinutes"]), ("eskizai", []))
        self.assertFalse(B.kor_isvalyti({"istrinti": "nera-tokio"})["ok"])
        r = B.kor_isvalyti({"istrinti": r1["pokalbis"]})
        self.assertNotIn(r1["pokalbis"], [p["id"] for p in r["pokalbiai"]])
        self.assertIn("/api/kor_pokalbiai", self.B.BrezlyTvarkykle.VEIKSMAI)

    def test_testas_api(self):
        B = self.B
        t = B.kor_testas({"programa": "autocad", "tema": "lapas"})
        self.assertTrue(t["ok"])
        self.assertFalse(B.kor_testas_atsakyti({"id": "nera", "atsakymai": []})["ok"])
        r = B.kor_testas_atsakyti({"id": t["id"], "atsakymai": [0, 0, 0]})
        self.assertTrue(r["ok"])
        self.assertEqual(r["pazanga"]["temos"][5]["ismokta"], r["islaikyta"])


class Naujausi(Aplankas):
    def test_keli_pokalbiai_ir_sarasas(self):
        K.issaugoti(self.ap, tiekejas="gemini", raktas="r")
        AI.SIUSTI = Tinklas(gemini("Apie sluoksnius."), gemini("Apie eskizus."), gemini("Apie matmenis."))
        K.klausti(self.ap, "Išmokyk mane: Sluoksniai ir linijų tipai.", tema="sluoksniai")
        a = PZ.aktyvus(self.ap, "autocad")
        K.klausti(self.ap, "Kaip pradėti eskizą?", programa="solidworks")
        b = PZ.aktyvus(self.ap, "solidworks")
        naujas = K.isvalyti(self.ap, "autocad", "matmenys")
        K.klausti(self.ap, "Išmokyk mane: Matmenys.", tema="matmenys")
        L = PZ.sarasas(self.ap)
        self.assertEqual([p["id"] for p in L], [naujas, b, a] if L[0]["atnaujinta"] != L[-1]["atnaujinta"] else [p["id"] for p in L])
        self.assertEqual({p["id"]: (p["programa"], p["tema"]) for p in L},
                         {a: ("autocad", "sluoksniai"), b: ("solidworks", None), naujas: ("autocad", "matmenys")})
        self.assertEqual(next(p for p in L if p["id"] == b)["pavadinimas"], "Kaip pradėti eskizą?")
        self.assertEqual(PZ.su_tema(self.ap, "autocad", "sluoksniai"), a)
        self.assertEqual(PZ.atidaryti(self.ap, a), "autocad")
        self.assertEqual(PZ.aktyvus(self.ap, "autocad"), a)
        self.assertIsNone(PZ.atidaryti(self.ap, "../blogas"))
        K.isvalyti()                                                  # po paleidimo iš naujo - iš disko
        self.assertEqual(len(PZ.sarasas(self.ap)), 3)
        self.assertEqual(PZ.aktyvus(self.ap, "autocad"), a)

    def test_senas_23_pokalbis_tampa_sarasu(self):
        os.makedirs(os.path.join(self.ap, "pokalbiai"))
        json.dump({"zinutes": [{"role": "user", "tekstas": "Senas klausimas"}, {"role": "assistant", "tekstas": "Atsakymas"}]},
                  open(os.path.join(self.ap, "pokalbiai", "autocad.json"), "w", encoding="utf-8"))
        self.assertEqual(PZ.aktyvus(self.ap, "autocad"), "autocad")
        L = PZ.sarasas(self.ap)
        self.assertEqual((L[0]["id"], L[0]["pavadinimas"], L[0]["programa"]), ("autocad", "Senas klausimas", "autocad"))


class Bandymas(unittest.TestCase):
    def test_atskiras_pavadinimas_aplankas_prievadas(self):
        kodas = ("import brezly as B, json;"
                 "print(json.dumps([B.BANDYMAS, B.PROGRAMOS_VARDAS, B.PRIEVADAS, B.ATNAUJINIMU_URL, B.BrezlyTvarkykle.PAVADINIMAS]))")
        ap = tempfile.mkdtemp()
        try:
            env = {**os.environ, "MONGE_BANDYMAS": "1", "BREZLY_DUOMENYS": ap, "PYTHONUTF8": "1",
                   "BREZLY_ATNAUJINIMAI": "https://example.invalid/a.json"}
            r = subprocess.run([sys.executable, "-c", kodas], cwd=SAKNIS, env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(json.loads(r.stdout.strip().splitlines()[-1]), [True, "Monge Bandymas", 8742, "", "Monge Bandymas"])
        finally:
            shutil.rmtree(ap, ignore_errors=True)

    def test_lango_pavadinimas_html(self):
        import serveris
        html = open(os.path.join(SAKNIS, "brezly.html"), "rb").read()
        self.assertIn(b"<title>Monge</title>", html)

        class Netikras(serveris.Tvarkykle):
            HTML = "brezly.html"
            PAVADINIMAS = "Monge Bandymas"

            def __init__(self):
                pass

            def _siusti(self, kodas, turinys, tipas=None):
                self.atsakymas = turinys

        n = Netikras()
        n._failas("brezly.html")
        self.assertIn(b"<title>Monge Bandymas</title>", n.atsakymas)

    def test_diegimas_ir_surinkimas(self):
        iss = open(os.path.join(SAKNIS, "diegimas", "monge.iss"), encoding="utf-8-sig").read()
        self.assertIn("#ifdef Bandymas", iss)
        self.assertIn("Monge_Bandymas_Setup", iss)
        import importlib.util
        spec = importlib.util.spec_from_file_location("surinkti", os.path.join(SAKNIS, "irankiai", "surinkti.py"))
        s = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(s)
        self.assertIn("bandymas.txt", s.NEBUTINI)
        for m in ("planai.py", "reikalavimai.py", "mini_testas.py"):
            self.assertIn(m, s.MODULIAI)


if __name__ == "__main__":
    unittest.main()
