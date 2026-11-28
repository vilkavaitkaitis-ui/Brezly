"""Dizaino sistemos tikrintuvas: randa spalvas ir šriftus, kurie ateina ne iš žetonų.

Žetonai - brezly.css tarp žymių „/* == ŽETONAI ==“ ir „/* == ŽETONŲ PABAIGA == */“.
Tikrinami brezly.css (už žetonų bloko), brezly.js ir brezly.html.

Pažeidimų rūšys:
  ne_paletes   - spalva, kurios nėra tarp žetonų reikšmių (CSS, JS, HTML);
  zalia_css    - CSS spalva parašyta reikšme, o ne var(--žetonas) (net jei iš paletės);
  style_spalva - HTML/JS šablonų style="..." su spalva, fonu, rėmeliu ar šešėliu;
  sriftas      - šrifto šeima ne per var(--font) / var(--kond) / var(--mono).
JS SVG piešiniuose (personažai, iššūkiai) paletės spalvos reikšmėmis leidžiamos: PNG eksportas CSS nemato.

Naudojimas:
  python irankiai/dizainas_tikrinti.py            ataskaita ir palyginimas su bazine
  python irankiai/dizainas_tikrinti.py --visi     plius kiekvienas pažeidimas su eilute
  python irankiai/dizainas_tikrinti.py --bazine   įrašyti dabartinę būklę kaip bazinę (kai pažeidimų sumažėjo)
Išeinant kodas 1, jei kurioje nors vietoje pažeidimų daugiau nei bazinėje.
"""
import collections
import json
import os
import re
import sys

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAZINE = os.path.join(SAKNIS, "irankiai", "dizainas_bazine.json")
FAILAI = ("brezly.css", "brezly.js", "brezly.html")
PRADZIA, PABAIGA = "/* == ŽETONAI ==", "/* == ŽETONŲ PABAIGA == */"
RUSYS = {
    "ne_paletes": "spalvos ne iš paletės",
    "zalia_css": "CSS spalvos reikšmėmis vietoj var(--…)",
    "style_spalva": "style=\"…\" su spalvomis šablonuose",
    "sriftas": "šriftai ne per žetonus",
}

SPALVA = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b|rgba?\(\s*[\d.]+\s*,\s*[\d.]+\s*,\s*[\d.]+\s*(?:,\s*[\d.]+%?\s*)?\)")
VARDINES = re.compile(r"(?<![-\w])(white|black|red|blue|green|yellow|orange|gray|grey|silver|navy|purple|pink|gold|teal|maroon)(?![-\w])", re.I)
DEKL = re.compile(r"([-\w]+)(\s*:\s*)([^;{}]+)(?=[;}])")
SPALVOS_SAVYBES = re.compile(r"^(color|background(-color|-image)?|border(-(top|right|bottom|left))?(-color)?|outline(-color)?|"
                             r"box-shadow|text-shadow|fill|stroke|caret-color|accent-color|text-decoration(-color)?|--[-\w]+)$", re.I)
SRIFTO_SAVYBES = re.compile(r"^font(-family)?$", re.I)
SRIFTU_ZODZIAI = re.compile(r"[\"']|\b(system-ui|sans-serif|serif|monospace|arial|segoe|consolas|helvetica|roboto|cascadia|plex|archivo|space mono)\b", re.I)
SELEKTORIUS = re.compile(r"(\$\(|querySelector(All)?\(|closest\(|getElementById\(|href=)\s*[\"'`]?$")
STYLE = re.compile(r"style=([\"'])(.*?)\1", re.S)


def normuoti(v):
    """#111 / #111111 / rgb(17,17,17) -> #111111; su permatomumu -> #rrggbbaa."""
    v = v.lower().replace(" ", "")
    if v.startswith("#"):
        h = v[1:]
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) == 8 and h.endswith("ff"):
            h = h[:6]
        return "#" + h
    m = re.match(r"rgba?\(([\d.]+),([\d.]+),([\d.]+)(?:,([\d.]+)(%?))?\)", v)
    r, g, b = (round(float(x)) for x in m.groups()[:3])
    h = "#%02x%02x%02x" % (r, g, b)
    if m.group(4) is not None:
        a = float(m.group(4)) / (100 if m.group(5) else 1)
        if a < 1:
            h += "%02x" % round(a * 255)
    return h


def be_komentaru(s):
    """CSS/JS blokiniai komentarai -> tarpai (eilučių numeriai nepasikeičia)."""
    return re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), s, flags=re.S)


def eilute(s, i):
    return s.count("\n", 0, i) + 1


def skaityti(f):
    with open(os.path.join(SAKNIS, f), encoding="utf-8") as fh:
        return fh.read()


def zetonai(css=None):
    """{vardas: reikšmė} iš žetonų bloko ir (pradžia, pabaiga) to bloko vieta faile."""
    css = css if css is not None else skaityti("brezly.css")
    a, b = css.find(PRADZIA), css.find(PABAIGA)
    if a < 0 or b < a:
        raise SystemExit("brezly.css: nerastas žetonų blokas (" + PRADZIA + " … " + PABAIGA + ")")
    blokas = be_komentaru(css[a:b])
    return dict(re.findall(r"--([-\w]+)\s*:\s*([^;{}]+?)\s*(?=[;}])", blokas)), (a, b + len(PABAIGA))


def paletes_reiksmes(zet):
    r = {}
    for k, v in zet.items():
        for m in SPALVA.finditer(v):
            r.setdefault(normuoti(m.group(0)), k)
    return r


def _deklaracijos(tekstas, poslinkis=0):
    for m in DEKL.finditer(tekstas):
        yield m.group(1), m.group(3), m.start(3) + poslinkis


def _tikrinti_deklaracija(sav, reiksme, kur, paleta, rasti, css):
    for m in SPALVA.finditer(reiksme):
        n = normuoti(m.group(0))
        if n not in paleta:
            rasti.append(("ne_paletes", n, kur))
        if css:
            rasti.append(("zalia_css", n, kur))
    if SPALVOS_SAVYBES.match(sav) and not sav.startswith("--"):
        for m in VARDINES.finditer(reiksme):
            rasti.append(("ne_paletes", m.group(1).lower(), kur))
            if css:
                rasti.append(("zalia_css", m.group(1).lower(), kur))
    if SRIFTO_SAVYBES.match(sav):
        be_var = re.sub(r"var\(--(font|kond|mono)\)", "", reiksme)
        if SRIFTU_ZODZIAI.search(be_var) and "inherit" not in be_var:
            rasti.append(("sriftas", re.sub(r"\s+", " ", reiksme.strip())[:60], kur))


def tikrinti_css(css, zet_vieta, paleta):
    rasti = []
    s = be_komentaru(css)
    a, b = zet_vieta
    s = s[:a] + re.sub(r"[^\n]", " ", s[a:b]) + s[b:]
    for sav, reiksme, i in _deklaracijos(s):
        _tikrinti_deklaracija(sav, reiksme, eilute(s, i), paleta, rasti, css=True)
    return rasti


def tikrinti_sablonus(tekstas, paleta, js):
    """JS ir HTML: spalvų reikšmės bet kur (ne selektoriuose) ir style=\"…\" su spalvomis."""
    rasti = []
    s = be_komentaru(tekstas) if js else re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), tekstas, flags=re.S)
    if not js:   # HTML <style> blokai tikrinami kaip CSS
        for m in re.finditer(r"<style[^>]*>(.*?)</style>", s, re.S):
            for sav, reiksme, i in _deklaracijos(m.group(1), m.start(1)):
                _tikrinti_deklaracija(sav, reiksme, eilute(s, i), paleta, rasti, css=True)
            s = s[:m.start(1)] + re.sub(r"[^\n]", " ", m.group(1)) + s[m.end(1):]
    for m in SPALVA.finditer(s):
        if SELEKTORIUS.search(s[max(0, m.start() - 20):m.start()]):
            continue
        n = normuoti(m.group(0))
        if n not in paleta:
            rasti.append(("ne_paletes", n, eilute(s, m.start())))
    for m in STYLE.finditer(s):
        savybes = sorted({sav.lower() for sav, _, _ in _deklaracijos(m.group(2) + ";") if SPALVOS_SAVYBES.match(sav) and not sav.startswith("--")})
        if savybes:
            rasti.append(("style_spalva", ",".join(savybes), eilute(s, m.start())))
        for sav, reiksme, _ in _deklaracijos(m.group(2) + ";"):
            if SRIFTO_SAVYBES.match(sav):
                be_var = re.sub(r"var\(--(font|kond|mono)\)", "", reiksme)
                if SRIFTU_ZODZIAI.search(be_var) and "inherit" not in be_var:
                    rasti.append(("sriftas", re.sub(r"\s+", " ", reiksme.strip())[:60], eilute(s, m.start())))
    return rasti


def tikrinti():
    """{failas: [(rūšis, reikšmė, eilutė), …]}, žetonai."""
    css = skaityti("brezly.css")
    zet, vieta = zetonai(css)
    paleta = paletes_reiksmes(zet)
    rez = {"brezly.css": tikrinti_css(css, vieta, paleta)}
    for f in FAILAI[1:]:
        rez[f] = tikrinti_sablonus(skaityti(f), paleta, js=f.endswith(".js"))
    return rez, zet


def suvestine(rez):
    """{failas: {rūšis: {reikšmė: kiekis}}} - tai saugoma bazinėje."""
    out = {}
    for f, sar in rez.items():
        d = collections.defaultdict(collections.Counter)
        for rusis, reiksme, _ in sar:
            d[rusis][reiksme] += 1
        out[f] = {r: dict(sorted(c.items())) for r, c in sorted(d.items())}
    return out


def blogiau(dabar, bazine):
    """Vietos, kur pažeidimų daugiau nei bazinėje: [(failas, rūšis, reikšmė, buvo, yra)]."""
    blog = []
    for f, rusys in dabar.items():
        for r, vertes in rusys.items():
            for v, n in vertes.items():
                buvo = bazine.get(f, {}).get(r, {}).get(v, 0)
                if n > buvo:
                    blog.append((f, r, v, buvo, n))
    return blog


def nenaudojami(zet):
    tekstai = "".join(skaityti(f) for f in FAILAI)
    return [k for k in zet if tekstai.count("var(--" + k + ")") + tekstai.count("var(--" + k + ",") == 0]


def skaityti_bazine():
    if not os.path.exists(BAZINE):
        return {}
    with open(BAZINE, encoding="utf-8") as fh:
        return json.load(fh)


def main(argv):
    rez, zet = tikrinti()
    dabar = suvestine(rez)
    if "--bazine" in argv:
        with open(BAZINE, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(dabar, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        print("Bazinė įrašyta:", os.path.relpath(BAZINE, SAKNIS))
    bazine = skaityti_bazine()
    print(f"Žetonų: {len(zet)} (spalvų reikšmių: {len(paletes_reiksmes(zet))})")
    viso = 0
    for r, apr in RUSYS.items():
        eil = []
        for f in FAILAI:
            n = sum(dabar.get(f, {}).get(r, {}).values())
            b = sum(bazine.get(f, {}).get(r, {}).values())
            if n or b:
                eil.append(f"{f} {n}" + (f" (bazinė {b})" if bazine and b != n else ""))
            viso += n
        print(f"  {apr:42} " + ("; ".join(eil) if eil else "0"))
    print(f"Iš viso pažeidimų: {viso}")
    nn = nenaudojami(zet)
    if nn:
        print("Nenaudojami žetonai:", ", ".join("--" + k for k in nn))
    if "--visi" in argv:
        for f, sar in rez.items():
            for rusis, reiksme, eil in sorted(sar, key=lambda x: (x[0], x[2])):
                print(f"{f}:{eil}: {rusis}: {reiksme}")
    blog = blogiau(dabar, bazine) if bazine else []
    for f, r, v, buvo, n in blog:
        print(f"BLOGIAU: {f} {r} {v}: buvo {buvo}, dabar {n}")
    if blog:
        print("Naudok žetonus iš brezly.css (/* == ŽETONAI == */). Jei reikia naujo atspalvio - pridėk žetoną.")
    return 1 if blog else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
