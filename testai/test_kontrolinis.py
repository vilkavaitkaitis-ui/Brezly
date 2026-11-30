"""Kontrolinis testas (1.6): naršyklėje per Playwright. Be Playwright - praleidžiama."""
import os
import sys
import tempfile
import time
import unittest

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)
sys.path.insert(0, os.path.join(SAKNIS, "irankiai"))
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

S0 = {"xp": 0, "atlikta": {}, "praktika": {}, "zenkleliai": [], "dabartinis": {}, "eq": None, "matyti": None,
      "nauji": [], "dienos": [], "vardas": "Robis", "savininkas": "Testas"}


@unittest.skipUnless(sync_playwright, "nėra Playwright")
class Kontrolinis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import ekranai as E
        import brezly
        import serveris as P
        cls.E, cls.P = E, P
        cls.senas = (P.busena, brezly.aplinka, os.environ.get("BREZLY_DUOMENYS"))      # ekranai.serveris juos pakeičia
        cls.srv, cls.brezly = E.serveris(tempfile.mkdtemp(prefix="brezly_kt_"))
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/"
        cls.pw = sync_playwright().start()
        cls.nar = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.nar.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.P.busena, cls.brezly.aplinka, duom = cls.senas
        if duom is None:
            os.environ.pop("BREZLY_DUOMENYS", None)
        else:
            os.environ["BREZLY_DUOMENYS"] = duom

    def setUp(self):
        self.klaidos = []
        self.brezly.progresas({"S": S0, "nustatymai": {"kalba": "lt", "tema": "light", "vedlys": "1", "gidas": "0",
                                                      "cadet_turas": "1", "matyta_versija": self.brezly.NAUJIENOS[0]["versija"]}})
        self.pg = self.nar.new_page(viewport={"width": 1280, "height": 900})
        self.pg.add_init_script(self.E.FIKSUOTI)
        self.pg.on("pageerror", lambda e: self.klaidos.append(str(e)))
        self.pg.goto(self.url)
        self.pg.wait_for_function("!!(INFO&&INFO.versija)", timeout=30000)
        self.pg.evaluate("document.querySelector('#uzsklanda')?.remove(); Kontrolinis.rodyti(); Kontrolinis.pradeti()")

    def tearDown(self):
        self.pg.close()
        self.assertEqual(self.klaidos, [])

    def atsakyti(self, kaip):
        """kaip(pamokos_nr, klausimo_nr) -> True (teisingai) / False (neteisingai) / None (nežinau)."""
        pg = self.pg
        while pg.evaluate("!!Kontrolinis.b"):
            i, j, t, n = pg.evaluate("(()=>{const b=Kontrolinis.b,e=b.eile[b.i],q=pamokaPagalId(e.pid).testas[e.kl[b.j]];"
                                     "return [b.i,b.j,q.t,q.v.length]})()")
            a = kaip(i, j)
            if a is None:
                pg.click(".kt-nezinau")
            else:
                pg.locator(".kart-var button:not(.kt-nezinau)").nth(t if a else (t + 1) % n).click()
            if pg.locator("#ktToliau").count():
                pg.click("#ktToliau")
            else:
                time.sleep(0.7)
        return pg.evaluate("S.kontrolinis")

    def test_pradedantysis_sustoja_po_3_pamoku(self):
        k = self.atsakyti(lambda i, j: None)
        self.assertTrue(k["sustojo"])
        self.assertEqual(set(k["rez"].values()), {"mokysiesi"})
        self.assertEqual(self.pg.evaluate("pirmaNebaigta().id"), "failas")

    def test_patyres_moka_viska(self):
        k = self.atsakyti(lambda i, j: True)
        self.assertFalse(k["sustojo"])
        self.assertEqual(set(k["rez"].values()), {"moki"})
        self.assertIn("visas pamokas", self.pg.locator(".kt-ivadas").inner_text())

    def test_misrus_pradeda_nuo_spragos(self):
        k = self.atsakyti(lambda i, j: True if i < 4 or i > 5 else (j == 0 if i == 4 else None))
        r = list(k["rez"].values())
        self.assertEqual(r[:7], ["moki"] * 4 + ["pakartok", "mokysiesi", "moki"])
        self.assertEqual(self.pg.evaluate("pirmaNebaigta().id"), "redagavimas")
        self.pg.evaluate("PAM=pamokaPagalId('failas'); rodytiPradzia('failas')")
        self.assertIn("05", self.pg.locator("#apKita").inner_text(), "„Kita:“ praleidžia „moki“ pamokas")
        self.assertEqual(self.pg.locator("#pamokuSarasas .kt-zyme").count(), 14)

    def test_uzduotys_autocad(self):
        """2 dalis: siūlomos užduotys, neįveikta/praleista -> „pakartok“, įveikta -> „moki“ (AutoCAD - imitacija)."""
        pg, K = self.pg, self.brezly.KUREJAS
        k = self.atsakyti(lambda i, j: True if i < 4 or i > 5 else (j == 0 if i == 4 else None))
        self.assertEqual(k["uzd"], {"plokstele": None, "matmenys": None, "uzapvalinta": None})
        self.assertEqual(pg.locator(".kt-uzd").count(), 3)
        self.assertTrue(pg.locator(".kt-uzd").nth(1).locator("button").is_disabled(), "matmenys - tik po plokštelės")
        rez = lambda: pg.evaluate("Kontrolinis.rez()")
        try:
            K["imitacija"] = "blogai"
            pg.locator(".kt-uzd").nth(0).locator("button").click()
            pg.wait_for_selector("#ktTikr")
            pg.click("#ktTikr")
            pg.wait_for_selector("#ktAts .atsakas.blogai")
            pg.click("text=Praleisti")
            self.assertEqual((rez()["tikslumas"], rez()["2d"]), ("pakartok", "pakartok"))
            self.assertEqual(pg.evaluate("pirmaNebaigta().id"), "tikslumas")
            K["imitacija"] = "gerai"
            for n in (0, 1, 2):
                pg.locator(".kt-uzd").nth(n).locator("button").click()
                pg.wait_for_selector("#ktTikr")
                pg.click("#ktTikr")
                pg.wait_for_selector("#ktAts .atsakas.gerai")
                pg.click("#ktAts .btn.pagr")
            r = rez()
            self.assertEqual([r[p] for p in ("tikslumas", "2d", "redagavimas", "matmenys")], ["moki"] * 4)
            self.assertEqual(r["masyvai"], "mokysiesi")
            self.assertEqual(pg.evaluate("pirmaNebaigta().id"), "masyvai")
            self.assertIn("atnaujintas", pg.locator(".kt-pastaba").last.inner_text())
        finally:
            K["imitacija"] = None


if __name__ == "__main__":
    unittest.main()
