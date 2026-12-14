"""
Monge telefonui (iPhone ir Android): surenka programėlę į isvestis/telefonas/.

Šaltiniai - tie patys kaip kompiuterio Monge, kad telefonas ir kompiuteris mokytų vienodai:
  programos.py               - programos ir jų mokymosi keliai
  korepetitorius.sistema()   - AI instrukcijos (telefonas=True: be ryšio su programa, tik nuotraukos)
  ai_tiekejai.py             - AI tiekėjai, modeliai, raktų puslapiai
  zinynas.json               - standartų atmintinė (veikia be interneto)
  sasaja_en.json             - temų pavadinimai angliškai
  telefonas/                 - programėlės failai (index.html, app.js, stilius.css, sw.js, manifestas)
  sriftai/Gelasio, Lato, Spline Sans Mono - šriftai (be Google Fonts)

Paleidimas: python irankiai/telefonas.py [aplankas]
Android APK iš to paties aplanko surenka .github/workflows/monge-telefonas.yml (Capacitor).
"""

import hashlib
import json
import os
import shutil
import sys

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)

import ai_tiekejai as AI        # noqa: E402
import korepetitorius as K     # noqa: E402
import programos as PR         # noqa: E402

SALTINIS = os.path.join(SAKNIS, "telefonas")
FAILAI = ["index.html", "app.js", "stilius.css", "sw.js", "manifest.webmanifest"]
SRIFTAI = ["Gelasio-Italic-var.woff", "Lato-Regular.woff", "Lato-Bold.woff", "SplineSansMono-var.woff",
           "OFL-Gelasio.txt", "OFL-Lato.txt", "OFL-SplineSansMono.txt"]
VERSIJA = "2.2"


def duomenys():
    en = json.load(open(os.path.join(SAKNIS, "sasaja_en.json"), encoding="utf-8"))["tekstai"]
    zinynas = json.load(open(os.path.join(SAKNIS, "zinynas.json"), encoding="utf-8"))
    return {
        "versija": VERSIJA,
        "programos": [{"id": pid, "pavadinimas": p["pavadinimas"],
                       "temos": [{"id": i, "lt": pav, "en": en.get(pav, pav)} for i, pav, _ in p["temos"]]}
                      for pid, p in PR.PROGRAMOS.items()],
        "sistemos": {pid: {r: K.sistema(r, "lt", pid, telefonas=True) for r in K.REZIMAI} for pid in PR.PROGRAMOS},
        "tiekejai": {k: {"pavadinimas": v["pavadinimas"], "modeliai": v["modeliai"], "rakto_url": v["rakto_url"],
                         "priedai": list(v["priedai"]), "nemokamas": v["nemokamas"], "be_rakto": bool(v.get("be_rakto"))}
                     for k, v in AI.TIEKEJAI.items()},
        "monge_ai": AI.MONGE_AI_URL,
        "atmintine": zinynas.get("atmintine") or [],
    }


def ikona(dydis, maskable=False):
    """Monžo epiūras ant naktinės braižyklos fono (2.2 spalvos). Piešiama 4× didesnė ir sumažinama - lygūs kraštai."""
    from PIL import Image, ImageDraw, ImageFilter
    k = 4
    S = dydis * k
    img = Image.new("RGBA", (S, S), (14, 21, 29, 255))          # naktis #0E151D
    m = 0.62 if maskable else 0.78            # maskable: ženklas saugioje zonoje
    v = S * m
    x0, x1, cy = (S - v) / 2, (S + v) / 2, S / 2
    sv = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(sv)
    w = max(2, round(v * 0.036))
    d.line([(x0, cy), (x1, cy)], fill=(143, 179, 217, 255), width=w)
    img = Image.alpha_composite(img, sv.filter(ImageFilter.GaussianBlur(S * 0.02)))
    d = ImageDraw.Draw(img)
    d.line([(x0, cy), (x1, cy)], fill=(143, 179, 217, 255), width=w)
    for x in (x0, x1):
        d.line([(x, cy - v * 0.06), (x, cy + v * 0.06)], fill=(143, 179, 217, 255), width=w)
    cx = S / 2
    y, bruks = cy - v * 0.25, v * 0.045
    while y < cy + v * 0.25:
        d.line([(cx, y), (cx, min(y + bruks, cy + v * 0.25))], fill=(239, 232, 216, 255), width=max(2, round(w * 0.6)))
        y += bruks * 2
    r1 = v * 0.085
    d.ellipse([cx - r1, cy - v * 0.29 - r1, cx + r1, cy - v * 0.29 + r1], fill=(239, 232, 216, 255))
    r2, s2 = v * 0.075, max(2, round(v * 0.038))
    d.ellipse([cx - r2, cy + v * 0.29 - r2, cx + r2, cy + v * 0.29 + r2], outline=(242, 100, 58, 255), width=s2)
    return img.resize((dydis, dydis), Image.LANCZOS).convert("RGB")


def surinkti(isvestis=None):
    isvestis = isvestis or os.path.join(SAKNIS, "isvestis", "telefonas")
    if os.path.isdir(isvestis):
        shutil.rmtree(isvestis)
    os.makedirs(os.path.join(isvestis, "sriftai"))
    os.makedirs(os.path.join(isvestis, "ikonos"))
    tekstai = {f: open(os.path.join(SALTINIS, f), encoding="utf-8").read() for f in FAILAI}
    duom = json.dumps(duomenys(), ensure_ascii=False, separators=(",", ":"))
    for f in SRIFTAI:
        shutil.copy2(os.path.join(SAKNIS, "sriftai", f), os.path.join(isvestis, "sriftai", f))
    for vardas, dydis, mask in (("ikona-192.png", 192, False), ("ikona-512.png", 512, False),
                                ("ikona-maskable-512.png", 512, True), ("apple-touch-icon.png", 180, False)):
        ikona(dydis, mask).save(os.path.join(isvestis, "ikonos", vardas))
    h = hashlib.sha256((duom + "".join(tekstai[f] for f in FAILAI)).encode("utf-8")).hexdigest()[:10]
    versija = f"{VERSIJA}-{h}"
    tekstai["index.html"] = tekstai["index.html"].replace("__VERSIJA__", versija)
    talpinti = ["./", "index.html", f"app.js?v={versija}", f"stilius.css?v={versija}", "manifest.webmanifest", "duomenys.json",
                *[f"sriftai/{f}" for f in SRIFTAI if f.endswith((".woff", ".woff2"))], "ikonos/ikona-192.png", "ikonos/apple-touch-icon.png"]
    tekstai["sw.js"] = (tekstai["sw.js"].replace('const VERSIJA = "monge-tel-kuriama";', f'const VERSIJA = "monge-tel-{versija}";')
                        .replace('const FAILAI = ["./"];', "const FAILAI = " + json.dumps(talpinti) + ";"))
    for f, t in tekstai.items():
        with open(os.path.join(isvestis, f), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(t)
    with open(os.path.join(isvestis, "duomenys.json"), "w", encoding="utf-8") as fh:
        fh.write(duom)
    return isvestis, versija


ANDROID_IKONOS = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def paruosti_android(android):
    """Capacitor sukurtą Android projektą pritaiko Monge: kamera (nuotraukai), ikonos, versija."""
    import re
    rinkmena = os.path.join(android, "app", "src", "main", "AndroidManifest.xml")
    m = open(rinkmena, encoding="utf-8").read()
    if "android.permission.CAMERA" not in m:
        m = m.replace("</manifest>", '    <uses-permission android:name="android.permission.CAMERA" />\n'
                      '    <uses-feature android:name="android.hardware.camera" android:required="false" />\n</manifest>')
    open(rinkmena, "w", encoding="utf-8").write(m)
    res = os.path.join(android, "app", "src", "main", "res")
    shutil.rmtree(os.path.join(res, "mipmap-anydpi-v26"), ignore_errors=True)     # be adaptyvių ikonų - mūsų PNG
    for tankis, dydis in ANDROID_IKONOS.items():
        aplankas = os.path.join(res, f"mipmap-{tankis}")
        os.makedirs(aplankas, exist_ok=True)
        for f in os.listdir(aplankas):
            if f.startswith("ic_launcher"):
                os.remove(os.path.join(aplankas, f))
        for vardas in ("ic_launcher.png", "ic_launcher_round.png"):
            ikona(dydis).save(os.path.join(aplankas, vardas))
    gradle = os.path.join(android, "app", "build.gradle")
    g = open(gradle, encoding="utf-8").read()
    g = re.sub(r'versionName "[^"]*"', f'versionName "{VERSIJA}"', g)
    open(gradle, "w", encoding="utf-8").write(g)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--android":
        paruosti_android(sys.argv[2])
        print("Android projektas paruoštas:", sys.argv[2])
    else:
        kur, v = surinkti(sys.argv[1] if len(sys.argv) > 1 else None)
        print(f"Monge telefonui {v}: {kur}")
