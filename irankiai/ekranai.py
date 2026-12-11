"""Brėžly ekranų nuotraukos (dizaino sistemos patikrai): visi rodiniai LT/EN × šviesi/tamsi × 1280/480 px.

Paleidžia Brėžly serverį šiame procese su laikinu aplanku ir demo (seed) progresu, AutoCAD „prisijungęs“
(netikras), ir Playwright'u nufotografuoja rodinius. Atsitiktinumas, laikas ir animacijos užfiksuoti,
todėl dvi nuotraukų serijos turi sutapti pikselis į pikselį, jei dizainas nepasikeitė.

  python irankiai/ekranai.py isvestis/ekranai/pries            # nuotraukos
  python irankiai/ekranai.py isvestis/ekranai/po --palyginti isvestis/ekranai/pries
                                                                # + skirtumai (isvestis/ekranai/po/_skirtumai)
  --greitai   tik LT šviesi 1280
  --deriniai=lt_dark_1280,lt_light_480   tik nurodyti deriniai

Reikia: pip install playwright pillow && playwright install chromium (tik kūrėjo kompiuteryje, ne CI)."""
import json
import os
import shutil
import sys
import tempfile
import threading
import time

SAKNIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SAKNIS)

# demo (seed) progresas - tik nuotraukoms, niekada nekeliamas viešai
DEMO_S = {"xp": 240, "atlikta": {"failas": ["naujas", "units", "limits", "issaugoti"], "linija": ["line1", "line2"]},
          "dabartinis": {"pamoka": "linija", "zingsnis": 2}, "zenkleliai": ["pirmas"], "vardas": "Kadis", "savininkas": "",
          "eq": {"personazas": "robotas", "galva": "kepure", "akys": None, "kaklas": None, "ranka": "piestukas",
                 "spalva": "zydra", "fonas": "tamsus"},
          "issukiai": {"kampuotis": {"geriausias": 151, "kartai": 2, "zv": 3, "data": "2026-11-25"}}}

RODINIAI = [
    ("01_pradzia", "rodytiPradzia()"),
    ("02_pamoka", "rodytiPradzia('linija');rodytiZingsni(2)"),
    ("03_testas", "rodytiTesta()"),
    ("04_praktika", "rodytiPraktika()"),
    ("05_issukis", "rodytiIssuki('plokstele')"),
    ("06_kartojimas", "kartTab='diena';rodytiKartojima()"),
    ("07_zinynas", "rodytiZinyna()"),
    ("08_spinta", "spintosSkirtukas='personazas';rodytiSpinta()"),
    ("09_spinta_galva", "spintosSkirtukas='galva';rodytiSpinta()"),
    ("10_lygiai", "rodytiLygius()"),
    ("11_profilis", "rodytiProfili()"),
    ("12_nustatymai", "rodytiNustatymus()"),
    ("13_naujienos", "rodytiPradzia();kasNaujo()"),
    ("14_atlygis", "rodytiPradzia();atlygioEile=['ausines'];rodytiAtlygi()"),
    ("15_kontrolinis", "S.kontrolinis=null;Kontrolinis.rodyti()"),
    ("16_kontrolinis_klausimas", "Kontrolinis.pradeti();Kontrolinis.b.eile.forEach(e=>e.kl=[0,1]);Kontrolinis.atsakyti(-1)"),
    ("17_kontrolinis_rezultatas", "S.kontrolinis={d:'2026-11-28',sustojo:true,rez:Object.fromEntries(INFO.pamokos.map((p,i)=>[p.id,i<4?'moki':i<6?'pakartok':'mokysiesi'])),uzd:{plokstele:true,uzapvalinta:false}};Kontrolinis.rezultatas()"),
    ("19_korepetitorius", "Kor.nust=null;rodytiKorepetitoriu()"),
    ("18_kontrolinis_uzduotis", "S.kontrolinis={d:'2026-11-28',sustojo:false,rez:Object.fromEntries(INFO.pamokos.map(p=>[p.id,'moki'])),uzd:{plokstele:null,matmenys:null,uzapvalinta:null}};Kontrolinis.ats={teisingai:false,pastabos:['Trūksta: apskritimas ⌀10.']};Kontrolinis.uzduotis('plokstele')"),
]
PRIES_KADRA = """(()=>{ try{ if(!$('#langelis').classList.contains('hidden')) uzdarytiLangeli(); }catch(e){}
  try{ $('#atlygis').classList.add('hidden'); }catch(e){} try{ Gidas.slepti(); }catch(e){} })()"""
FIKSUOTI = """
(()=>{ let s=42; Math.random=()=>{ s=(s*16807)%2147483647; return (s-1)/2147483646; };
  const T=new Date('2026-11-28T12:00:00').getTime(), D=Date; window.Date=class extends D{ constructor(...a){ super(...(a.length?a:[T])); } static now(){ return T; } };
  addEventListener('DOMContentLoaded',()=>{ const st=document.createElement('style');
    st.textContent='*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}';
    document.head.appendChild(st); });
})();"""


def serveris(duom):
    os.environ["BREZLY_DUOMENYS"] = duom
    import brezly
    import serveris as P
    from http.server import ThreadingHTTPServer
    P.busena = lambda _=None: {"ok": True, "prisijungta": True, "brezinys": "Brezinys1.dwg", "versija": "AutoCAD 2027"}
    brezly.aplinka = lambda _=None: {"ok": True, "windows": True, "pilnas_idiegtas": True, "lt_idiegtas": False,
                                     "pilnas_veikia": True, "lt_veikia": False}
    srv = ThreadingHTTPServer(("127.0.0.1", 0), brezly.BrezlyTvarkykle)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, brezly


def nuotraukos(aplankas, greitai=False):
    from playwright.sync_api import sync_playwright
    duom = tempfile.mkdtemp(prefix="brezly_ekranai_")
    srv, brezly = serveris(duom)
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    os.makedirs(aplankas, exist_ok=True)
    klaidos = []
    derinys = ([("lt", "light", 1280)] if greitai is True else [tuple(x.split("_")[:2]) + (int(x.split("_")[2]),) for x in greitai.split(",")]
               if greitai else [(k, t, w) for k in ("lt", "en") for t in ("light", "dark") for w in (1280, 480)])
    with sync_playwright() as p:
        b = p.chromium.launch()
        for kalba, tema, plotis in derinys:
            brezly.progresas({"S": DEMO_S, "nustatymai": {"kalba": kalba, "tema": tema, "vedlys": "1", "gidas": "0", "beta": "1",
                                                          "matyta_versija": brezly.NAUJIENOS[0]["versija"], "langas": "iprastas",
                                                          "cadet_turas": "1", "cadet_turas_zingsnis": "1"}})
            ctx = b.new_context(viewport={"width": plotis, "height": 800}, reduced_motion="reduce", device_scale_factor=1)
            ctx.add_init_script(FIKSUOTI)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e, k=(kalba, tema, plotis): klaidos.append(f"{k}: {e}"))
            try:
                pg.goto(url)
                pg.wait_for_function("typeof INFO!=='undefined' && !!(INFO&&INFO.versija) && typeof rodytiPradzia==='function'", timeout=30000)
                time.sleep(1.0)
                pg.evaluate("document.querySelector('#uzsklanda')?.remove()")
            except Exception as e:
                klaidos.append(f"paleidimas {kalba} {tema} {plotis}: {str(e)[:200]}")
                ctx.close()
                continue
            for vardas, js in RODINIAI:
                try:
                    pg.evaluate(PRIES_KADRA)
                    pg.evaluate(js)
                    time.sleep(0.35)
                    if vardas not in ("13_naujienos", "14_atlygis"):
                        pg.evaluate(PRIES_KADRA)
                    pg.screenshot(path=os.path.join(aplankas, f"{vardas}_{kalba}_{tema}_{plotis}.png"))
                except Exception as e:
                    klaidos.append(f"{vardas} {kalba} {tema} {plotis}: {e}")
            ctx.close()
        b.close()
    srv.shutdown()
    shutil.rmtree(duom, ignore_errors=True)
    return klaidos


def palyginti(po, pries):
    from PIL import Image, ImageChops
    isv = os.path.join(po, "_skirtumai")
    shutil.rmtree(isv, ignore_errors=True)
    os.makedirs(isv)
    rez = []
    for f in sorted(os.listdir(pries)):
        if not f.endswith(".png") or not os.path.exists(os.path.join(po, f)):
            continue
        a, c = Image.open(os.path.join(pries, f)).convert("RGB"), Image.open(os.path.join(po, f)).convert("RGB")
        if a.size != c.size:
            rez.append((f, -1))
            continue
        d = ImageChops.difference(a, c)
        n = d.convert("L").point(lambda v: 255 if v else 0).histogram()[255]   # kiek pikselių skiriasi
        if n:
            d.point(lambda v: 255 if v else 0).save(os.path.join(isv, f))
        rez.append((f, n))
    return rez


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    derin = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--deriniai=")), None)   # pvz. lt_dark_1280,en_light_480
    kl = nuotraukos(sys.argv[1], derin or ("--greitai" in sys.argv))
    print(f"Nuotraukos: {sys.argv[1]} ({len([f for f in os.listdir(sys.argv[1]) if f.endswith('.png')])})")
    for k in kl:
        print("KLAIDA:", k)
    if "--palyginti" in sys.argv:
        r = palyginti(sys.argv[1], sys.argv[sys.argv.index("--palyginti") + 1])
        skirt = [(f, n) for f, n in r if n]
        print(f"Palyginta: {len(r)}, skiriasi: {len(skirt)}")
        for f, n in skirt:
            print(f"  {f}: {'kitas dydis' if n < 0 else str(n) + ' px'}")
    sys.exit(1 if kl else 0)
