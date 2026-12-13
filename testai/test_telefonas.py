"""Monge telefonui: surinkimas, duomenys, AI instrukcijos telefonui, talpykla ir Android paruošimas."""

import json
import os
import re
import shutil
import sys
import tempfile
import unittest

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)
sys.path.insert(0, os.path.join(SAKNIS, "irankiai"))

import ai_tiekejai as AI          # noqa: E402
import korepetitorius as K        # noqa: E402
import programos as PR            # noqa: E402
import telefonas as TEL           # noqa: E402


class Instrukcija(unittest.TestCase):
    def test_telefonui_tik_nuotrauka(self):
        for pid in PR.PROGRAMOS:
            s = K.sistema("mokytis", programa=pid, telefonas=True)
            self.assertIn("TELEFONAS", s)
            self.assertIn("Padariau – patikrink", s)
            self.assertNotIn("Nubraižiau – patikrink", s)
            self.assertNotIn("EKRANAS:", s)
            self.assertIn("Telefone Monge modelio neskaito", s)
            self.assertIn(f"Dabar studentas mokosi {PR.PROGRAMOS[pid]['pavadinimas']}", s)

    def test_kompiuteriui_nepasikeite(self):
        s = K.sistema("mokytis")
        self.assertIn("Nubraižiau – patikrink", s)
        self.assertIn("EKRANAS:", s)
        self.assertNotIn("TELEFONAS", s)


class Surinkimas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ap = tempfile.mkdtemp()
        cls.kur, cls.versija = TEL.surinkti(os.path.join(cls.ap, "tel"))
        cls.d = json.load(open(os.path.join(cls.kur, "duomenys.json"), encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.ap, ignore_errors=True)

    def test_duomenys(self):
        self.assertEqual([p["id"] for p in self.d["programos"]], list(PR.PROGRAMOS))
        for p in self.d["programos"]:
            self.assertGreaterEqual(len(p["temos"]), 7)
            for t in p["temos"]:
                self.assertFalse(re.search(r"[ąčęėįšųūž]", t["en"]), t)      # temos angliškai išverstos
        for pid in PR.PROGRAMOS:
            self.assertEqual(set(self.d["sistemos"][pid]), set(K.REZIMAI))
            self.assertEqual(self.d["sistemos"][pid]["pagalba"], K.sistema("pagalba", "lt", pid, telefonas=True))
            self.assertIn("Atsakyk lietuviškai.", self.d["sistemos"][pid]["mokytis"])      # app.js keičia į anglų
        self.assertEqual({k: v["modeliai"] for k, v in self.d["tiekejai"].items()}, AI.MODELIAI)
        self.assertTrue(self.d["atmintine"])

    def test_failai_ir_talpykla(self):
        index = open(os.path.join(self.kur, "index.html"), encoding="utf-8").read()
        self.assertNotIn("__VERSIJA__", index)
        self.assertIn(f"app.js?v={self.versija}", index)
        sw = open(os.path.join(self.kur, "sw.js"), encoding="utf-8").read()
        self.assertIn(f'"monge-tel-{self.versija}"', sw)
        failai = json.loads(re.search(r"const FAILAI = (\[.*?\]);", sw).group(1))
        for f in failai:
            if f != "./":
                self.assertTrue(os.path.exists(os.path.join(self.kur, f.split("?")[0])), f)
        man = json.load(open(os.path.join(self.kur, "manifest.webmanifest"), encoding="utf-8"))
        self.assertEqual(man["short_name"], "Monge")
        from PIL import Image
        for ik in man["icons"]:
            w, h = Image.open(os.path.join(self.kur, ik["src"])).size
            self.assertEqual(f"{w}x{h}", ik["sizes"])
        self.assertTrue(any(ik["purpose"] == "maskable" for ik in man["icons"]))
        self.assertEqual(Image.open(os.path.join(self.kur, "ikonos", "apple-touch-icon.png")).size, (180, 180))

    def test_jokiu_paslapciu_ir_isoriniu_sriftu(self):
        for sakn, _, fs in os.walk(self.kur):
            for f in fs:
                if f.endswith((".html", ".js", ".css", ".json", ".webmanifest")):
                    t = open(os.path.join(sakn, f), encoding="utf-8").read()
                    self.assertNotIn("fonts.googleapis", t, f)
                    self.assertFalse(re.search(r"AIza[0-9A-Za-z_\-]{30,}", t), f)
                    self.assertNotIn("api_raktas", t, f)

    def test_android_paruosimas(self):
        a = os.path.join(self.ap, "android")
        os.makedirs(os.path.join(a, "app", "src", "main", "res", "mipmap-anydpi-v26"))
        os.makedirs(os.path.join(a, "app", "src", "main", "res", "mipmap-hdpi"))
        open(os.path.join(a, "app", "src", "main", "res", "mipmap-hdpi", "ic_launcher_foreground.png"), "wb").write(b"x")
        open(os.path.join(a, "app", "src", "main", "AndroidManifest.xml"), "w").write(
            '<manifest>\n    <uses-permission android:name="android.permission.INTERNET" />\n</manifest>\n')
        open(os.path.join(a, "app", "build.gradle"), "w").write('versionCode 1\n        versionName "1.0"\n')
        TEL.paruosti_android(a)
        TEL.paruosti_android(a)          # antrą kartą - nieko nedubliuoja
        m = open(os.path.join(a, "app", "src", "main", "AndroidManifest.xml")).read()
        self.assertEqual(m.count("android.permission.CAMERA"), 1)
        self.assertFalse(os.path.exists(os.path.join(a, "app", "src", "main", "res", "mipmap-anydpi-v26")))
        from PIL import Image
        self.assertEqual(Image.open(os.path.join(a, "app", "src", "main", "res", "mipmap-xxxhdpi", "ic_launcher.png")).size, (192, 192))
        self.assertFalse(os.path.exists(os.path.join(a, "app", "src", "main", "res", "mipmap-hdpi", "ic_launcher_foreground.png")))
        self.assertIn(f'versionName "{TEL.VERSIJA}"', open(os.path.join(a, "app", "build.gradle")).read())


if __name__ == "__main__":
    unittest.main()
