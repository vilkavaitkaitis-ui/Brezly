"""
Monge AI korepetitorius: programa, režimai, sistemos instrukcija, kontekstas ir pokalbio istorija.

Monge moko inžinerinių programų (programos.PROGRAMOS: AutoCAD, SOLIDWORKS, Inventor, Revit, Fusion) tik pokalbyje.
Trys režimai (kaip Astra AI: Socratic / Solver / Exam prep):
  mokytis       - AI veda temą: paaiškina, duoda mažą užduotį programoje, patikrina („Nubraižiau / Padariau – patikrink“);
  pagalba       - trumpas tiesus atsakymas: komanda, kur spausti, ką reiškia klaida;
  atsiskaitymas - patikra pagal užduotį ir „Dėstytojo akies“ pastabas, sąrašas ką taisyti.
Prie klausimo gali būti programos lango nuotrauka („Mato ekraną“) - AI atsakyme pažymi vietas, kurias Monge parodo ekrane.

Nustatymai (tiekėjas, modelis, raktai, programa) - Dokumentai\\Monge\\ai.json. Raktai niekur kitur neįrašomi.
"""

import json
import os
import sys
import time

import ai_tiekejai as AI
import destytojo_akis
import jungtys
import mini_testas
import pazanga
import programos
import reikalavimai
from vertimas import tr

PROGRAMOS_APLANKAS = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
REZIMAI = ("mokytis", "pagalba", "atsiskaitymas")
MAKS_ISTORIJA = 12              # paskutinių žinučių (klausimas + atsakymas = 2)
MAKS_PRIEDAS = 10 * 1024 * 1024
PRIEDU_TIPAI = ("image/png", "image/jpeg", "image/webp", "application/pdf")
# Mokymosi kelias: AI pagal jį veda „nuo nulio“ ir siūlo kitą temą. Pavadinimai rodomi sąsajoje.
TEMOS = programos.PROGRAMOS["autocad"]["temos"]
# 2.4 (bandomoji): AI žymė [[ismokta]] temos iškart nepažymi - studentas pirma atsako į mini testą (mini_testas.py)
TESTAS_PRIES_ISMOKTA = True
# Kai pagrindinis AI neatsako dėl šių priežasčių, bandomas kitas (Monge AI arba studento raktas kitam tiekėjui)
ATSARGINIAI_KODAI = ("limitas", "tiekejas", "tinklas", "modelis")
ATSARGINIO_LAIKAS = 45
# Pokalbis (žinutės, paskutinė įkelta užduotis, užduoties planas) - pazanga.py: atskirai kiekvienai programai, išsaugomas diske.


# ------------------------------------------------------------------ nustatymai
def _kelias(aplankas):
    return os.path.join(aplankas, "ai.json")


def nustatymai(aplankas):
    try:
        with open(_kelias(aplankas), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    tiek = d.get("tiekejas") if d.get("tiekejas") in AI.TIEKEJAI else AI.NUMATYTAS
    raktai = {k: v for k, v in (d.get("raktai") or {}).items() if k in AI.TIEKEJAI and isinstance(v, str)}
    return {"tiekejas": tiek, "modelis": d.get("modelis") or "", "raktai": raktai,
            "rezimas": d.get("rezimas") if d.get("rezimas") in REZIMAI else "mokytis",
            "programa": d.get("programa") if d.get("programa") in programos.PROGRAMOS else programos.NUMATYTA,
            "programa_pasirinkta": d.get("programa") in programos.PROGRAMOS}


def issaugoti(aplankas, **pakeitimai):
    """Pakeičia ir įrašo nustatymus. raktas="" - pamiršti dabartinio tiekėjo raktą."""
    n = nustatymai(aplankas)
    if pakeitimai.get("tiekejas") in AI.TIEKEJAI:
        if pakeitimai["tiekejas"] != n["tiekejas"]:
            n["modelis"] = ""
        n["tiekejas"] = pakeitimai["tiekejas"]
    if "modelis" in pakeitimai:
        n["modelis"] = str(pakeitimai["modelis"] or "").strip()[:80]
    if pakeitimai.get("rezimas") in REZIMAI:
        n["rezimas"] = pakeitimai["rezimas"]
    if pakeitimai.get("programa") in programos.PROGRAMOS:
        n["programa"] = pakeitimai["programa"]
        n["programa_pasirinkta"] = True
    if "raktas" in pakeitimai:
        r = str(pakeitimai["raktas"] or "").strip()
        if r:
            n["raktai"][n["tiekejas"]] = r[:300]
        else:
            n["raktai"].pop(n["tiekejas"], None)
    os.makedirs(aplankas, exist_ok=True)
    laikinas = _kelias(aplankas) + ".tmp"
    with open(laikinas, "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in n.items() if k != "programa_pasirinkta" and (k != "programa" or n["programa_pasirinkta"])},
                  f, ensure_ascii=False, indent=1)
    os.replace(laikinas, _kelias(aplankas))
    return n


def viesi(n):
    """Nustatymai sąsajai: be rakto (tik 4 paskutiniai simboliai)."""
    r = n["raktai"].get(n["tiekejas"], "")
    return {"tiekejas": n["tiekejas"], "modelis": n["modelis"], "rezimas": n["rezimas"],
            "programa": n["programa"], "programa_pasirinkta": n["programa_pasirinkta"],
            "programos": programos.sarasas(),
            "turi_rakta": bool(r) or AI.be_rakto(n["tiekejas"]), "be_rakto": AI.be_rakto(n["tiekejas"]),
            "rakto_pabaiga": r[-4:] if len(r) >= 8 else "",
            "tiekejai": [{"id": k, "pavadinimas": v["pavadinimas"], "nemokamas": v["nemokamas"],
                          "rakto_url": v["rakto_url"], "modeliai": v["modeliai"], "be_rakto": AI.be_rakto(k),
                          "pdf": "application/pdf" in v["priedai"], "turi_rakta": bool(n["raktai"].get(k)) or AI.be_rakto(k)}
                         for k, v in AI.TIEKEJAI.items()],
            "temos": [{"id": i, "pavadinimas": p} for i, p, _ in programos.PROGRAMOS[n["programa"]]["temos"]]}


# ------------------------------------------------------------------ žinios
def _json(vardas):
    try:
        with open(os.path.join(PROGRAMOS_APLANKAS, vardas), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _kelias_tekstas(programa=programos.NUMATYTA, su_id=False):
    return "\n".join(f"{n}. " + (f"[{i}] " if su_id else "") + f"{p}: {apie}"
                     for n, (i, p, apie) in enumerate(programos.PROGRAMOS[programa]["temos"], 1))


def _atmintine():
    eil = []
    for sk in _json("zinynas.json").get("atmintine") or []:
        eil.append(f"{sk.get('pavadinimas')}: " + "; ".join(" – ".join(map(str, e)) for e in sk.get("eilutes") or [])
                   + (f". {sk['pastaba']}" if sk.get("pastaba") else ""))
    return "\n".join(eil)


def patikrink_tekstas(programa, telefonas=False):
    """Mokymosi ciklo mygtuko tekstas (jį studentas „pasako“ pokalbyje)."""
    return "Nubraižiau – patikrink" if programa == "autocad" and not telefonas else "Padariau – patikrink"


def _ka_mato(programa, telefonas=False):
    """Iš ko AI tikrina atliktą užduotį."""
    if telefonas:          # telefone nėra ryšio su programa - tik nuotrauka
        return ("palygink telefonu padarytą ekrano ar brėžinio nuotrauką su paskutine užduotimi",
                "Jei nuotraukos nėra arba ji neįskaitoma, paprašyk nufotografuoti ekraną arčiau, tiesiai ir be atspindžių.")
    if programa == "autocad":
        return ("palygink brėžinio objektų sąrašą ir matmenis su paskutine užduotimi",
                "Jei brėžinio nematai (AutoCAD neprijungtas), paprašyk atidaryti brėžinį ir spausti dar kartą.")
    if programa in jungtys.SKAITOMOS:
        return ("palygink modelio santrauką (eskizai, elementai, medžiaga, masė, lapai) ir ekrano nuotrauką su paskutine užduotimi",
                "Jei modelio santraukos nėra, remkis ekrano nuotrauka; jei ir jos nėra - paprašyk atidaryti failą ir spausti dar kartą.")
    return ("palygink programos lango ekrano nuotrauką su paskutine užduotimi",
            "Jei iš nuotraukos ko nors nematyti (pvz. matmens), paprašyk pažymėti elementą ir atsiųsti nuotrauką dar kartą.")


def _rezimo_instrukcija(rezimas, programa, telefonas=False):
    P = programos.PROGRAMOS[programa]
    vardas, patikrink = P["pavadinimas"], patikrink_tekstas(programa, telefonas)
    ka, jei_nematai = _ka_mato(programa, telefonas)
    if rezimas == "pagalba":
        return ("REŽIMAS: GREITA PAGALBA. Atsakyk trumpai ir tiesiai: kokia komanda, kokia seka, kur spausti, ką reiškia klaida. "
                "Iki 6 eilučių, jei nepaprašyta daugiau.")
    if rezimas == "atsiskaitymas":
        return ("REŽIMAS: ATSISKAITYMAS. Peržiūrėk darbą kaip dėstytoja prieš priimdama: remkis užduotimi (jei įkelta), "
                "„Dėstytojo akies“ pastabomis, modelio ar brėžinio santrauka ir ekrano nuotrauka. Pateik numeruotą sąrašą, ką taisyti, "
                "svarbiausia pirma, ir trumpai - kas jau gerai. Jei ko nors negali patikrinti (pvz. linijų storio spaudinyje), taip ir pasakyk.")
    return ("REŽIMAS: MOKYTIS. Monge neturi pamokų - mokymąsi vedi tu, čia, pokalbyje. Tikslas - kad studentas suprastų ir padarytų pats.\n"
            "Kai studentas nori išmokti temą arba pradėti nuo nulio:\n"
            "1) jei nežinai, ką jis jau moka, paklausk vienu trumpu klausimu (sako „nuo nulio“ - pradėk nuo 1 temos);\n"
            "2) paaiškink esmę iki 5 sakinių, su komandomis;\n"
            f"3) duok VIENĄ mažą užduotį {vardas} su konkrečiais skaičiais, kurią galima patikrinti (pvz. {P['pavyzdys']});\n"
            f"4) paprašyk ją atlikti ir spausti „{patikrink}“.\n"
            f"Kai studentas parašo „{patikrink}“, {ka}: "
            "pirma konkrečiai pasakyk, kas teisinga, tada vieną svarbiausią klaidą ir kaip ją ištaisyti. "
            "Jei viskas teisinga - pagirk ir duok kitą, šiek tiek sunkesnę užduotį; kai tema išmokta - pasiūlyk kitą temą iš kelio. "
            f"{jei_nematai}\n"
            "Kai studentas klausia ar stringa - pradėk nuo užuominos ar klausimo, pilną eigą duok tik paprašytas. "
            "Baik vienu konkrečiu veiksmu, ką daryti dabar.")


REZIMU_INSTRUKCIJOS = {r: _rezimo_instrukcija(r, "autocad") for r in REZIMAI}

EKRANO_INSTRUKCIJA = (
    "EKRANAS: prie klausimo gali būti studento programos lango ekrano nuotrauka (tik to lango). Pirma pažiūrėk, kas joje matyti: "
    "atidaryta komanda ar dialogas, pažymėti elementai, klaidos pranešimai, medis. Remkis tuo, ką tikrai matai, nespėliok. "
    "Kai patariama spausti mygtuką, meniu punktą ar elementą, kurį matai nuotraukoje, pažymėk jį atskiroje eilutėje: "
    "[[rodyk y=Y x=X | trumpas pavadinimas]] - Y ir X yra elemento centras skalėje 0–1000 (y nuo viršaus, x nuo kairės). "
    "Daugiausia 3 žymės, eilės tvarka, kaip spausti; nežymėk to, ko nuotraukoje nėra. Monge žymes parodys ekrane.")

ZYMIU_INSTRUKCIJA = (
    "MOKYMOSI KELIO ŽYMĖS (Monge jas paslepia ir parodo studentui kaip varneles; kiekviena - atskiroje eilutėje, ID - iš laužtinių skliaustų kelyje):\n"
    "[[tema ID]] - kai pradedi mokyti temą (vieną kartą temos pradžioje).\n"
    "[[ismokta ID]] - TIK kai studentas teisingai atliko šios temos užduotis ir supranta esmę; nespėk ir nežymėk vien už klausimą.\n"
    "[[planas | trumpas užduoties pavadinimas]] - kai skaidai įkeltą užduotį į žingsnius: iškart po šios eilutės parašyk "
    "numeruotus žingsnius (iki 12, po vieną eilutę, kiekvienas - patikrinamas veiksmas). Monge iš jų padarys varnelių sąrašą.\n"
    "[[atlikta N]] - kai patikrinai ir plano N-tas žingsnis atliktas teisingai (galima „[[atlikta 2, 3]]“).\n"
    "Studentas gali varneles keisti ir pats - remkis pažanga ir planu, kurie parašyti žemiau.")

TELEFONO_INSTRUKCIJA = (
    "TELEFONAS: studentas rašo iš Monge telefono programėlės. Ji nesusijusi su kompiuterio programa ir modelio neskaito - "
    "matai tik tai, kas parašyta, ir nuotraukas. Nuotrauka dažniausiai padaryta telefonu: kompiuterio ekranas (gali būti kampu, "
    "su atspindžiais ar moiré), atspausdintas ar ranka braižytas brėžinys, užduoties lapas. Pirma įvardink, kas nuotraukoje. "
    "Žymes [[rodyk y=Y x=X | pavadinimas]] dėk pagal šią nuotrauką (0–1000) - Monge jas parodys ant nuotraukos telefone. "
    "Atsakymai telefonui - dar trumpesni: iki 120 žodžių, žingsniai po vieną eilutę.")


def sistema(rezimas, kalba="lt", programa=programos.NUMATYTA, telefonas=False, pazangos="", reikalavimu=""):
    """telefonas=True - Monge telefono programėlei: be ryšio su programa, tik nuotraukos.
    pazangos - studento pažanga ir užduoties planas (pazanga.tekstas_ai), tik kompiuteryje."""
    lt = kalba != "en"
    if programa not in programos.PROGRAMOS:
        programa = programos.NUMATYTA
    P = programos.PROGRAMOS[programa]
    vardas = P["pavadinimas"]
    visos = ", ".join(p["pavadinimas"] for p in programos.PROGRAMOS.values())
    santrauka = ("Brėžinio santrauka - tai, ką Monge perskaitė iš AutoCAD; ji gali būti nepilna." if programa == "autocad" else
                 f"Modelio santrauka - tai, ką Monge perskaitė iš {vardas}; ji gali būti nepilna." if programa in jungtys.SKAITOMOS else
                 f"{vardas} modelio Monge neskaito - matai tik tai, kas yra ekrano nuotraukoje.")
    if telefonas:
        santrauka = "Telefone Monge modelio neskaito - matai tik tai, kas yra nuotraukoje."
    return "\n\n".join(x for x in [
        (f"Tu - Monge, AI korepetitorius inžinerijos studentams, kurie mokosi inžinerinių programų ({visos}). "
         f"Dabar studentas mokosi {vardas}. Kalbi kaip vyresnio kurso draugas, gerai mokantis {vardas}: "
         "trumpai, aiškiai, draugiškai, be pamokslavimo."),
        ("Atsakyk lietuviškai." if lt else "Answer in English."),
        (f"Taisyklės: {P['taisykles']} "
         "Brėžiniams remkis LST EN ISO standartais (ISO 128 linijos, ISO 5455 masteliai, ISO 7200 kampinis įrašas, ISO 3098 šriftas ISOCPEUR, "
         "ISO 129 matmenys, projekcijos - pirmo kampo metodas). Nesugalvok matmenų ir reikalavimų, kurių nėra užduotyje, modelyje ar ekrane - "
         f"jei kažko nežinai ar nematai, pasakyk ir paklausk. {santrauka}"),
        ("Sąžiningumas: nedaryk viso darbo už studentą ir nekurk pilno brėžinio ar modelio jo vardu. Jei prašo „padaryk už mane“ - "
         "pasiūlyk eiti žingsniais kartu ir patikrinti jo rezultatą."),
        ("Formatas: paprastas tekstas, trumpos pastraipos, numeruoti žingsniai. Galima **paryškinti** ir `KOMANDA`. "
         "Be lentelių ir antraščių. Įprastai iki 150 žodžių."),
        (f"{vardas} mokymosi kelias (temos eilės tvarka; Monge jų nerodo kaip pamokų - tai tavo planas):\n"
         + _kelias_tekstas(programa, su_id=not telefonas)),
        ("Standartų atmintinė:\n" + _atmintine()) if _atmintine() else "",
        TELEFONO_INSTRUKCIJA if telefonas else EKRANO_INSTRUKCIJA,
        "" if telefonas else ZYMIU_INSTRUKCIJA,
        "" if telefonas else pazangos,
        "" if telefonas else reikalavimu,
        _rezimo_instrukcija(rezimas if rezimas in REZIMAI else "mokytis", programa, telefonas),
    ] if x)


def konteksto_tekstas(kontekstas):
    """Brėžinio ar modelio santrauka + „Dėstytojo akies“ pastabos -> tekstas, pridedamas prie klausimo."""
    dalys = []
    programa = (kontekstas or {}).get("programa") or "autocad"
    s = kontekstas.get("santrauka") if kontekstas else None
    if s and programa in jungtys.SKAITOMOS:
        dalys.append(f"MODELIS {programos.pavadinimas(programa)}:\n" + jungtys.tekstu(s))
        pastabos = kontekstas.get("pastabos")
        if pastabos is None:
            pastabos = jungtys.patikrinti(s)
    elif s:
        dalys.append("BRĖŽINYS AutoCAD'e:\n" + destytojo_akis.santrauka_tekstu(s))
        pastabos = kontekstas.get("pastabos")
        if pastabos is None:
            pastabos = destytojo_akis.patikrinti(s)
    else:
        pastabos = None
        if kontekstas is not None:
            dalys.append("AutoCAD neprijungtas arba brėžinys neatidarytas - brėžinio nematai." if programa == "autocad" else
                         f"{programos.pavadinimas(programa)} neprijungtas arba failas neatidarytas - modelio santraukos nėra."
                         if programa in jungtys.SKAITOMOS else
                         f"{programos.pavadinimas(programa)} modelio Monge neskaito - remkis ekrano nuotrauka, jei ji pridėta.")
    if pastabos:
        dalys.append("„DĖSTYTOJO AKIES“ PASTABOS:\n" + "\n".join(
            f"- [{p['lygis']}] {p['tekstas']}" + (f" Kaip: {p['kaip']}" if p.get("kaip") else "") for p in pastabos))
    return "\n\n".join(dalys)


# ------------------------------------------------------------------ pokalbis
def isvalyti(aplankas=None, programa=None, tema=None):
    """„Naujas pokalbis“ programai: senas lieka „Naujausiuose“ (2.4). Grąžina naujo pokalbio id.
    Be argumentų - tik atmintis (testams)."""
    if aplankas is None:
        pazanga.pamirsti_atminti()
        return None
    return pazanga.naujas(aplankas, programa if programa in programos.PROGRAMOS else nustatymai(aplankas)["programa"], tema)


def _priedas(p):
    if not p:
        return None
    tipas = str(p.get("tipas") or "").lower()
    duom = str(p.get("duomenys") or "")
    if "," in duom[:80] and duom.startswith("data:"):
        duom = duom.split(",", 1)[1]
    if tipas not in PRIEDU_TIPAI:
        raise AI.AIKlaida("priedas", tr("Galima įkelti PDF, PNG, JPG arba WEBP.", "You can upload PDF, PNG, JPG or WEBP."))
    if len(duom) * 3 // 4 > MAKS_PRIEDAS:
        raise AI.AIKlaida("priedas", tr("Failas per didelis (daugiausia 10 MB).", "The file is too large (10 MB max)."))
    return {"tipas": tipas, "duomenys": duom, "vardas": str(p.get("vardas") or "")[:120]}


def _atsarginiai(n, zinutes):
    """Kiti tiekėjai, kuriuos galima bandyti: Monge AI (be rakto) ir tie, kuriems studentas įvedė raktą.
    Tik tie, kurie priima pridėtų failų tipus (PDF skaito tik Gemini ir Claude)."""
    tipai = {p.get("tipas") for z in zinutes for p in z.get("priedai") or []}
    eile = ["gemini", "groq", "claude"] if n["tiekejas"] == "monge" else ["monge", "gemini", "groq", "claude"]
    return [k for k in eile if k != n["tiekejas"] and (AI.be_rakto(k) or n["raktai"].get(k))
            and all(AI.palaiko_prieda(k, t) for t in tipai)]


def klausti_ai(n, sistemos, zinutes):
    """AI užklausa su atsarginiu tiekėju. Grąžina (tekstas, atsarginis|None).
    atsarginis = {"tiekejas": vardas, "priezastis": kodėl pagrindinis neatsakė}. Visiems nepavykus - pirmoji AIKlaida
    su pastaba, kuriuos dar bandyta."""
    try:
        return AI.klausti(n["tiekejas"], n["raktai"].get(n["tiekejas"], ""), sistemos, zinutes, modelis=n["modelis"] or None), None
    except AI.AIKlaida as e:
        pirma = e
    if pirma.kodas not in ATSARGINIAI_KODAI:
        raise pirma
    bandyta = []
    for k in _atsarginiai(n, zinutes):
        bandyta.append(AI.pavadinimas(k))
        try:
            t = AI.klausti(k, n["raktai"].get(k, ""), sistemos, zinutes, laikas=ATSARGINIO_LAIKAS)
        except AI.AIKlaida:
            continue
        return t, {"tiekejas": AI.pavadinimas(k), "id": k, "priezastis": pirma.pranesimas, "kodas": pirma.kodas}
    if bandyta:
        pirma.pranesimas += " " + tr(f"Bandžiau ir {', '.join(bandyta)} - irgi nepavyko.",
                                     f"I also tried {', '.join(bandyta)} - that didn't work either.")
    pirma.bandyta = bandyta
    raise pirma


def pasiulymai(kodas, n):
    """Ką studentas gali padaryti po klaidos (sąsajos mygtukai)."""
    turi_kita = any(n["raktai"].get(k) for k in ("gemini", "groq", "claude") if k != n["tiekejas"])
    if kodas == "tinklas":
        return ["kartoti"]
    if kodas in ("limitas", "tiekejas"):
        return ["kartoti"] + ([] if turi_kita else ["raktas"])
    if kodas in ("raktas", "modelis"):
        return ["nustatymai", "kartoti"] if kodas == "modelis" else ["nustatymai"]
    if kodas in ("turinys", "kita"):
        return ["kartoti"]
    return []


def klausti(aplankas, tekstas, rezimas=None, kontekstas=None, priedas=None, kalba="lt", programa=None, ekranas=None, tema=None,
            pokalbio_id=None):
    """Vienas klausimas korepetitoriui. Grąžina atsakymą (be žymių), žymes, pažangą ir planą arba kelia AI.AIKlaida.
    ekranas - programos lango nuotrauka {tipas, duomenys, pavadinimas, lango_pavadinimas, plotis, aukstis}:
    AI siunčiama tik su šiuo klausimu (į AI istoriją nepatenka), bet lieka išsaugotame pokalbyje.
    tema - studentas pasirinko temą (Monge įsimena ją kaip „Tęsti“)."""
    n = nustatymai(aplankas)
    rezimas = rezimas if rezimas in REZIMAI else n["rezimas"]
    programa = programa if programa in programos.PROGRAMOS else n["programa"]
    tekstas = (tekstas or "").strip()[:4000]
    rodomas = tekstas
    p = _priedas(priedas)
    ekr = None
    if ekranas and ekranas.get("duomenys"):
        ekr = {"tipas": ekranas.get("tipas") or "image/jpeg", "duomenys": ekranas["duomenys"]}
        if ekr["tipas"] not in AI.TIEKEJAI[n["tiekejas"]]["priedai"]:
            raise AI.AIKlaida("priedas", tr(f"{AI.pavadinimas(n['tiekejas'])} nemato paveikslėlių.", f"{AI.pavadinimas(n['tiekejas'])} can't see images."))
    if not tekstas and not p and not ekr:
        raise AI.AIKlaida("turinys", tr("Parašyk klausimą arba pridėk užduotį.", "Type a question or attach a task."))
    if ekr and not tekstas:
        tekstas = tr("Pažiūrėk į mano ekraną: kas čia vyksta ir ką daryti toliau?",
                     "Look at my screen: what is going on here and what should I do next?")
    if p and not tekstas:
        tekstas = tr("Čia mano užduotis. Išskaidyk ją į žingsnius: kokio formato lapas, kokie vaizdai ir masteliai, nuo ko pradėti.",
                     "Here is my task. Break it into steps: sheet size, which views and scales, where to start.")
    if pokalbio_id and pazanga.tinkamas_id(pokalbio_id) and pazanga.id_programa(pokalbio_id) == programa:
        pazanga.nustatyti_aktyvu(aplankas, programa, pokalbio_id)
    pid = pazanga.aktyvus(aplankas, programa)
    if tema:
        pazanga.dabartine(aplankas, programa, tema)
    kont = konteksto_tekstas(kontekstas)
    klausimas = (kont + "\n\nKLAUSIMAS:\n" + tekstas) if kont else tekstas
    if ekr:
        langas = str(ekranas.get("lango_pavadinimas") or "")[:120]
        klausimas = (f"(Pridėta {ekranas.get('pavadinimas') or programos.pavadinimas(programa)} lango ekrano nuotrauka"
                     + (f" „{langas}“" if langas else "") + f", {ekranas.get('plotis', '?')}×{ekranas.get('aukstis', '?')} px.)\n" + klausimas)
    with pazanga.uzraktas():
        b = pazanga.pokalbis(aplankas, pid)
        if tema and not b["tema"] and not b["zinutes"]:
            b["tema"] = pazanga._tema_id(programa, tema)
        if p:
            b["uzduotis"] = {**pazanga.issaugoti_uzduoti(aplankas, pid, p), "duomenys": p["duomenys"]}
        uzd = pazanga.uzduoties_failas(aplankas, b["uzduotis"])
        if uzd and b["uzduotis"] and not b["uzduotis"].get("duomenys"):
            b["uzduotis"]["duomenys"] = uzd["duomenys"]          # perskaitytas iš disko - toliau iš atminties
        planas = b["planas"]
    zinutes = pazanga.ai_istorija(aplankas, pid, MAKS_ISTORIJA)
    nauja = {"role": "user", "tekstas": klausimas, "priedai": []}
    if uzd:     # paskutinė įkelta užduotis siunčiama kartu su kiekvienu klausimu, kol pokalbis neišvalytas
        nauja["priedai"] = [{"tipas": uzd["tipas"], "duomenys": uzd["duomenys"]}]
        if not p:
            nauja["tekstas"] = f"(Užduoties failas: {uzd['vardas'] or 'užduotis'})\n" + nauja["tekstas"]
    if ekr:
        nauja["priedai"].append(ekr)
    zinutes.append(nauja)
    pradzia = time.time()
    atsakymas, atsarginis = klausti_ai(n, sistema(rezimas, kalba, programa, pazangos=pazanga.tekstas_ai(aplankas, programa, planas),
                                                  reikalavimu=reikalavimai.tekstas_ai(aplankas, programa)), zinutes)
    atsakymas, iv = pazanga.istraukti(atsakymas, programa, uzduotis_ikelta=bool(p), uzduoties_vardas=(uzd or {}).get("vardas", ""))
    atsakymas, zymes = programos.istraukti_zymes(atsakymas)
    if iv["tema"]:
        pazanga.dabartine(aplankas, programa, iv["tema"])
    testui = []
    for t in iv["ismokta"]:
        if TESTAS_PRIES_ISMOKTA:
            if pazanga.laukia_testo(aplankas, programa, t):
                testui.append(t)
        else:
            pazanga.pazymeti(aplankas, programa, t, True, "ai")
    if TESTAS_PRIES_ISMOKTA:
        iv["ismokta"] = []
    laikas = time.strftime("%Y-%m-%d %H:%M")
    with pazanga.uzraktas():
        b = pazanga.pokalbis(aplankas, pid)
        if iv["tema"] and not b["tema"]:
            b["tema"] = iv["tema"]
        if iv["planas"]:
            b["planas"] = iv["planas"]
        if b["planas"]:
            for nr in iv["atlikta"]:
                if nr <= len(b["planas"]["punktai"]):
                    b["planas"]["punktai"][nr - 1].update({"atlikta": True, "kas": "ai"})
        vartotojo = {"role": "user", "tekstas": rodomas, "ai": ("(su ekrano nuotrauka) " if ekr else "") + tekstas, "laikas": laikas}
        atsako = {"role": "assistant", "tekstas": atsakymas, "laikas": laikas}
        if atsarginis:
            atsako["atsarginis"] = atsarginis["tiekejas"]
        if p:
            vartotojo["priedas"] = p["vardas"] or tr("Užduotis", "Task")
        if ekr:
            kelias = pazanga.issaugoti_nuotrauka(aplankas, programa, ekr["tipas"], ekr["duomenys"])
            pav = tr(f"{ekranas.get('pavadinimas') or programos.pavadinimas(programa)} lango nuotrauka",
                     f"{ekranas.get('pavadinimas') or programos.pavadinimas(programa)} window screenshot")
            for z in (vartotojo, atsako):
                z.update({"ekranas": kelias, "ekrTipas": ekr["tipas"], "ekrPav": pav})
            if zymes:
                atsako["zymes"] = zymes
        b["zinutes"] += [vartotojo, atsako]
        pazanga.rasyti(aplankas, pid)
        planas = b["planas"]
    v = pazanga.viesa(aplankas, programa)
    vardai = {t["id"]: t["pavadinimas"] for t in v["temos"]}
    return {"atsakymas": atsakymas, "zymes": zymes if ekr else [], "rezimas": rezimas, "tiekejas": n["tiekejas"],
            "programa": programa, "sekundes": round(time.time() - pradzia, 1),
            "uzduotis": (uzd or {}).get("vardas", "") if uzd else "",
            "pazanga": v, "planas": planas, "atsarginis": atsarginis, "pokalbis": pid,
            "ivykiai": {"ismokta": [vardai[t] for t in iv["ismokta"]], "planas": bool(iv["planas"]), "atlikta": iv["atlikta"],
                        "testas": [{"id": t, "pavadinimas": vardai[t]} for t in testui]}}


# ------------------------------------------------------------------ kurso reikalavimai ir mini testas (2.4)
def istraukti_reikalavimus(aplankas, programa, priedas, kalba="lt"):
    """Dėstytojo reikalavimų lapas (nuotrauka ar PDF) -> išsaugoti reikalavimai. Kelia AI.AIKlaida."""
    p = _priedas(priedas)
    if not p:
        raise AI.AIKlaida("turinys", tr("Pridėk reikalavimų lapo nuotrauką ar PDF.", "Attach a photo or PDF of the requirements sheet."))
    n = nustatymai(aplankas)
    zinutes = [{"role": "user", "tekstas": tr("Ištrauk iš šio lapo reikalavimus.", "Extract the requirements from this sheet."),
                "priedai": [{"tipas": p["tipas"], "duomenys": p["duomenys"]}]}]
    if not AI.palaiko_prieda(n["tiekejas"], p["tipas"]):
        kiti = _atsarginiai({**n, "tiekejas": "-"}, zinutes)
        if not kiti:
            raise AI.AIKlaida("priedas", tr("PDF skaito tik Gemini ir Claude. Įkelk lapo nuotrauką arba įklijuok tekstą.",
                                            "Only Gemini and Claude read PDFs. Upload a photo of the sheet or paste the text."))
        n = {**n, "tiekejas": kiti[0], "modelis": ""}
    instr = reikalavimai.ISTRAUKIMO_INSTRUKCIJA + ("\nAtsakyk lietuviškai." if kalba != "en" else "\nWrite the rules in English.")
    atsakymas, _ = klausti_ai(n, instr, zinutes)
    pav, taisykles = reikalavimai.is_ai_atsakymo(atsakymas)
    if not taisykles:
        raise AI.AIKlaida("turinys", tr("Šiame lape neradau patikrinamų reikalavimų. Nufotografuok aiškiau arba įklijuok tekstą.",
                                        "I couldn't find checkable requirements on this sheet. Take a clearer photo or paste the text."))
    return reikalavimai.issaugoti(aplankas, programa, taisykles, pav or p["vardas"], "pdf" if p["tipas"] == "application/pdf" else "nuotrauka", "ai")


def sudaryti_testa(aplankas, programa, tema, kalba="lt"):
    """Mini testas temai: AutoCAD - iš pamokų, kitaip - AI sudaro. Kelia AI.AIKlaida."""
    if programa not in programos.PROGRAMOS or tema not in [i for i, _, _ in programos.PROGRAMOS[programa]["temos"]]:
        raise AI.AIKlaida("kita", tr("Nežinoma tema.", "Unknown topic."))
    klausimai = mini_testas.is_pamoku(programa, tema, kalba)
    if len(klausimai) < mini_testas.KLAUSIMU:
        n = nustatymai(aplankas)
        atsakymas, _ = klausti_ai(n, mini_testas.generavimo_instrukcija(programa, tema, kalba),
                                  [{"role": "user", "tekstas": tr("Sudaryk testą.", "Make the quiz."), "priedai": []}])
        klausimai = (klausimai + mini_testas.is_ai_atsakymo(atsakymas))[:mini_testas.KLAUSIMU]
    if len(klausimai) < 2:
        raise AI.AIKlaida("turinys", tr("Nepavyko sudaryti testo. Pabandyk dar kartą.", "Couldn't make the quiz. Try again."))
    return mini_testas.pradeti(programa, tema, klausimai)
