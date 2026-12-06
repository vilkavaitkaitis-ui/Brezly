"""Dizaino sistema: žetonai brezly.css ir tikrintuvas irankiai/dizainas_tikrinti.py."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "irankiai"))
import dizainas_tikrinti as D  # noqa: E402


class Zetonai(unittest.TestCase):
    def test_paleta_zetonuose(self):
        zet, _ = D.zetonai()
        paleta = D.paletes_reiksmes(zet)
        for vardas, reiksme in (("popierius", "#f4f7fb"), ("juoda", "#0f1e33"), ("geltona", "#ff8a4c"),
                                ("melyna", "#1f6feb"), ("zydra", "#61d4f0"), ("pers-y", "#ffc400")):
            self.assertEqual(zet[vardas], reiksme)
            self.assertIn(reiksme, paleta)

    def test_abi_temos(self):
        zet, (a, b) = D.zetonai()
        blokas = D.skaityti("brezly.css")[a:b]
        self.assertIn(':root[data-theme="dark"]{', blokas)
        for k in ("bg", "card", "line", "text", "muted", "accent", "err"):
            self.assertIn("--" + k + ":", blokas.split(':root[data-theme="dark"]{')[1], k)

    def test_normuoti(self):
        self.assertEqual(D.normuoti("#111"), "#111111")
        self.assertEqual(D.normuoti("#FFF"), "#ffffff")
        self.assertEqual(D.normuoti("rgb(17, 17, 17)"), "#111111")
        self.assertEqual(D.normuoti("rgba(17,17,17,.5)"), "#11111180")
        self.assertEqual(D.normuoti("#0004"), "#00000044")


class Tikrintuvas(unittest.TestCase):
    def setUp(self):
        self.paleta = {"#111111": "juoda"}

    def test_css(self):
        css = "#add{color:var(--juoda)}.a{color:#123456;border:1px solid #111}/* .x{color:#999} */.b{font:12px Arial}"
        rasti = sorted((r, v) for r, v, _ in D.tikrinti_css(css, (0, 0), self.paleta))
        self.assertEqual(rasti, [("ne_paletes", "#123456"), ("sriftas", "12px Arial"),
                                 ("zalia_css", "#111111"), ("zalia_css", "#123456")])

    def test_sablonai(self):
        js = '$("#add").x; const a=`<b style="color:#111">x</b><i style="margin:0">`; const f="#abcdef";'
        rasti = sorted((r, v) for r, v, _ in D.tikrinti_sablonus(js, self.paleta, js=True))
        self.assertEqual(rasti, [("ne_paletes", "#abcdef"), ("style_spalva", "color")])

    def test_nepablogeta(self):
        """Naujų spalvų ar šriftų ne iš žetonų pridėti negalima (žr. python irankiai/dizainas_tikrinti.py)."""
        rez, _ = D.tikrinti()
        blog = D.blogiau(D.suvestine(rez), D.skaityti_bazine())
        self.assertEqual(blog, [], "\n".join(f"{f} {r} {v}: buvo {b}, dabar {n}" for f, r, v, b, n in blog))

    def test_bauhaus_sluoksnis_tik_zetonai(self):
        """Po žetonų bloko CSS spalvos rašomos tik var(--…) (senas sluoksnis - prieš jį - bus pašalintas)."""
        css = D.skaityti("brezly.css")
        _, (a, b) = D.zetonai(css)
        po = css.count("\n", 0, b) + 1
        rez, _ = D.tikrinti()
        liko = [(eil, v) for r, v, eil in rez["brezly.css"] if r in ("zalia_css", "ne_paletes", "sriftas") and eil > po]
        self.assertEqual(liko, [])


if __name__ == "__main__":
    unittest.main()
