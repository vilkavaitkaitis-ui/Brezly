"""
Monge 2.1 - „Mato ekraną“ patikra tikrame Windows (GitHub Actions windows-latest).

Atidaro Notepad, randa jo langą, nufotografuoja, parodo žymę ekrane ir patikrina, ar ekrane tikrai atsirado
raudonas žiedas. Be SOLIDWORKS ir Inventor - jų jungtis turi grąžinti aiškią klaidą, ne lūžti.
Paleidimas: python irankiai/windows_ekrano_patikra.py
"""
import base64
import io
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jungtys       # noqa: E402
import programos     # noqa: E402


def main():
    p = subprocess.Popen(["notepad.exe"])
    try:
        langas = None
        for _ in range(40):
            time.sleep(0.5)
            langas = next((l for l in programos.langai() if l["exe"] == "notepad.exe"), None)
            if langas:
                break
        assert langas, "Neradau Notepad lango: " + repr(programos.langai()[:5])
        print("Langas:", {k: v for k, v in langas.items() if k != "h"})
        assert langas["programa"] == programos.KITA
        assert programos.rasti_langa("solidworks") is None

        e = programos.nufotografuoti(langas=langas)
        from PIL import Image, ImageGrab
        img = Image.open(io.BytesIO(base64.b64decode(e["duomenys"])))
        spalvos = img.convert("L").getextrema()
        print("Nuotrauka:", e["plotis"], "x", e["aukstis"], "ribos", e["ribos"], "šviesumas", spalvos)
        assert e["plotis"] > 100 and e["aukstis"] > 60 and spalvos[1] - spalvos[0] > 30, "Tuščia nuotrauka"

        x0, y0, x1, y1 = e["ribos"]
        taskai = programos.rodyti_zymes(langas["h"], e["ribos"], [{"nr": 1, "x": 500, "y": 500, "pavadinimas": "Patikra"}], sekundes=4)
        print("Žymė ekrane:", taskai)
        time.sleep(1.2)
        cx, cy = taskai[0]["x"], taskai[0]["y"]
        R = programos._R
        with programos._DPI():
            ek = ImageGrab.grab(bbox=(cx - R - 12, cy - R - 12, cx + R + 12, cy + R + 12), include_layered_windows=True,
                                all_screens=True).convert("RGB")
        # 2.2: žiedas vermiliono spalvos #F2643A (242, 100, 58)
        raudoni = sum(1 for px in getattr(ek, "get_flattened_data", ek.getdata)() if px[0] > 190 and 60 < px[1] < 140 and px[2] < 110 and px[0] - px[1] > 90)
        print("Vermiliono taškų prie žymės:", raudoni)
        assert raudoni > 40, "Žiedas ekrane nesimato"
        time.sleep(4)
        with programos._ZIEDU_UZRAKTAS:
            liko = len(programos._ZIEDAI["langai"])
        print("Žiedų po laiko:", liko)
        assert liko == 0, "Žiedas neišnyko"

        for prog in jungtys.SKAITOMOS:
            try:
                jungtys.santrauka(prog)
                raise AssertionError(f"{prog}: turėjo būti klaida")
            except jungtys.Klaida as k:
                print(f"{prog}:", k)
        print("GERAI")
    finally:
        p.kill()


if __name__ == "__main__":
    main()
