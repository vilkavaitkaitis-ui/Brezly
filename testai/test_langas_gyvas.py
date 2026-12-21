"""2.4: programa nebeišsijungia, kai langas uždengtas ar sumažintas.
Naršyklė tokio lango laikmačius sulėtina iki ~1 k./min., todėl /api/ping ateina retai. Išsijungiama, kai puslapis
praneša /api/uzdaryta ir neliko atvirų langų, arba po TYLOS_RIBA be jokios užklausos. Antras paleidimas atidaro
langą į jau veikiančią programą (tas pats prievadas - tie patys nustatymai)."""
import http.client
import json
import os
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)
import brezly as B          # noqa: E402
import serveris as P        # noqa: E402


class Busena(unittest.TestCase):
    def setUp(self):
        self.senas = dict(P.BUSENA)
        P.LANGAI.clear()
        P.BUSENA.update(buvo_ping=True, uzdaryta=0.0, su_langais=False, paskutinis_ping=1000.0)

    def tearDown(self):
        P.BUSENA.clear()
        P.BUSENA.update(self.senas)
        P.LANGAI.clear()

    def test_senas_puslapis_be_lango_id_kaip_anksciau(self):
        self.assertFalse(P.reikia_isjungti(1000 + P.SENA_TYLA - 1))
        self.assertTrue(P.reikia_isjungti(1000 + P.SENA_TYLA + 1))

    def test_uzdengtas_langas_neissijungia(self):
        P.ping({"langas": "a1"})
        P.LANGAI["a1"] = 1000.0
        P.BUSENA["su_langais"] = True
        for po in (13, 60, 5 * 60, 30 * 60):            # pingai kas minutę ar rečiau - vis tiek veikia
            self.assertFalse(P.reikia_isjungti(1000 + po), po)
        self.assertTrue(P.reikia_isjungti(1000 + P.TYLOS_RIBA + 1))

    def test_uzdarius_langa_issijungia_po_keliu_sekundziu(self):
        P.ping({"langas": "a1"})
        P.BUSENA["paskutinis_ping"] = 1000.0
        P.uzdaryta({"langas": "a1"})
        P.BUSENA["uzdaryta"] = 1000.0
        self.assertFalse(P.reikia_isjungti(1000 + P.UZDARYMO_LAUKTI - 1))
        self.assertTrue(P.reikia_isjungti(1000 + P.UZDARYMO_LAUKTI + 0.1))

    def test_perkrovus_puslapi_neissijungia(self):
        P.ping({"langas": "senas"})
        P.uzdaryta({"langas": "senas"})
        P.BUSENA["uzdaryta"] = 1000.0
        P.BUSENA["paskutinis_ping"] = 1001.0         # naujas puslapis jau kreipiasi
        P.ping({"langas": "naujas"})
        P.LANGAI["naujas"] = 1003.0
        self.assertFalse(P.reikia_isjungti(1010))
        self.assertFalse(P.reikia_isjungti(1000 + 30 * 60))

    def test_kitas_langas_lieka_atviras(self):
        P.ping({"langas": "a"})
        P.ping({"langas": "b"})
        P.LANGAI.update(a=1000.0, b=1000.0)
        P.uzdaryta({"langas": "a"})
        P.BUSENA["uzdaryta"] = 1000.0
        self.assertFalse(P.reikia_isjungti(1000 + 60))

    def test_netinkamas_lango_id_ignoruojamas(self):
        for d in ({"langas": ""}, {"langas": "x" * 41}, {"langas": 5}, None, []):
            P.ping(d)
        self.assertEqual(P.LANGAI, {})
        self.assertFalse(P.BUSENA["su_langais"])


class Serveris(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), B.BrezlyTvarkykle)
        cls.srv.daemon_threads = True
        cls.p = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        P.LANGAI.clear()

    def u(self, metodas, kelias, kunas=None, antrastes=None):
        c = http.client.HTTPConnection("127.0.0.1", self.p, timeout=10)
        c.request(metodas, kelias, body=kunas, headers=antrastes or {})
        r = c.getresponse()
        d = r.read()
        c.close()
        return r.status, d

    def test_kas_veikia(self):
        st, d = self.u("GET", "/kas")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(d), {"programa": B.PROGRAMOS_VARDAS, "versija": B.VERSIJA_BREZLY})
        self.assertEqual(self.u("GET", "/kas", antrastes={"Host": "blogas.example"})[0], 403)

    def test_jau_veikia(self):
        self.assertTrue(P.jau_veikia(B.BrezlyTvarkykle, self.p))

        class Kita(B.BrezlyTvarkykle):
            VERSIJA = "0.0.1"
        self.assertFalse(P.jau_veikia(Kita, self.p))
        self.assertFalse(P.jau_veikia(P.Tvarkykle, self.p))      # be pavadinimo - niekada
        with __import__("socket").socket() as s:                  # laisvas prievadas - niekas neveikia
            s.bind(("127.0.0.1", 0))
            laisvas = s.getsockname()[1]
        self.assertFalse(P.jau_veikia(B.BrezlyTvarkykle, laisvas, laikas=0.5))

    def test_ping_ir_uzdaryta_per_sendbeacon(self):
        P.LANGAI.clear()
        st, d = self.u("POST", "/api/ping", json.dumps({"langas": "t1"}),
                       {"X-Brezly-Raktas": P.RAKTAS, "Content-Type": "application/json"})
        self.assertEqual(st, 200)
        self.assertIn("t1", P.LANGAI)
        st, d = self.u("POST", "/api/uzdaryta?r=" + P.RAKTAS, json.dumps({"langas": "t1"}),
                       {"Content-Type": "text/plain;charset=UTF-8"})
        self.assertEqual(st, 200)
        self.assertNotIn("t1", P.LANGAI)
        self.assertGreater(P.BUSENA["uzdaryta"], 0)
        self.assertEqual(self.u("POST", "/api/uzdaryta", json.dumps({"langas": "t1"}))[0], 403)   # be rakto - ne


if __name__ == "__main__":
    unittest.main()
