"""
AI tiekėjai Monge korepetitoriui: Monge AI (be rakto, per tarpininką), Google Gemini, Groq ir Claude.

Tik standartinė biblioteka (urllib) - jokių naujų paketų, todėl .exe ir MSIX nesikeičia.
Raktas ateina iš studento nustatymų (Dokumentai\\Monge\\ai.json) ir niekur neįrašomas.

Vienoda sąsaja:
    klausti(tiekejas, raktas, sistema, zinutes, modelis=None) -> tekstas
    zinutes = [{"role": "user"|"assistant", "tekstas": "...", "priedai": [{"tipas": "image/png", "duomenys": base64}]}]
Klaidos - AIKlaida(kodas, pranesimas): kodas iš KLAIDU_KODAI.
"""

import json
import os
import re
import socket
import ssl
import urllib.error
import urllib.request

from vertimas import tr

# Monge AI: įmontuotas nemokamas AI be rakto. Klausimas eina į Monge tarpininką (Cloudflare Worker, debesis/monge-ai),
# kuris atsako per Groq (slaptas raktas) arba, kai Groq ribos išnaudotos, per Cloudflare Workers AI. Programoje jokio
# rakto nėra. Adresą galima pakeisti aplinkos kintamuoju MONGE_AI_URL.
MONGE_AI_URL = os.environ.get("MONGE_AI_URL") or "https://monge-ai.vilkavaitkaitis.workers.dev"
KLIENTAS = "kompiuteris"

# Modelių vardai keičiasi - tik čia. Pirmas - numatytas, kiti - atsarginiai (bandomi, jei modelio nėra).
TIEKEJAI = {
    "monge": {
        "pavadinimas": "Monge AI",
        "modeliai": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"],
        "priedai": ("image/png", "image/jpeg", "image/webp"),
        "rakto_url": "",
        "nemokamas": True,
        "be_rakto": True,
    },
    "gemini": {
        "pavadinimas": "Google Gemini",
        "modeliai": ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"],
        "priedai": ("image/png", "image/jpeg", "image/webp", "application/pdf"),
        "rakto_url": "https://aistudio.google.com/apikey",
        "nemokamas": True,
    },
    "groq": {
        "pavadinimas": "Groq",
        "modeliai": ["qwen/qwen3.8-27b", "openai/gpt-oss-120b"],
        "priedai": ("image/png", "image/jpeg", "image/webp"),
        "rakto_url": "https://console.groq.com/keys",
        "nemokamas": True,
    },
    "claude": {
        "pavadinimas": "Claude (Anthropic)",
        "modeliai": ["claude-haiku-5-5", "claude-sonnet-5-5"],
        "priedai": ("image/png", "image/jpeg", "image/webp", "application/pdf"),
        "rakto_url": "https://console.anthropic.com/settings/keys",
        "nemokamas": False,
    },
}
MODELIAI = {k: v["modeliai"] for k, v in TIEKEJAI.items()}
NUMATYTAS = "monge"
KLAIDU_KODAI = ("raktas", "limitas", "tinklas", "modelis", "priedas", "tiekejas", "turinys", "kita")
MAKS_ISVESTIS = 2048
LAIKAS = 75                     # s - ilgiausiai laukiame atsakymo
_MASTIS = re.compile(r"<think>.*?</think>", re.S)

# Testams pakeičiama netikra funkcija: (url, antrastes, kunas_baitai, laikas) -> (http_kodas, tekstas)
SIUSTI = None


class AIKlaida(Exception):
    def __init__(self, kodas, pranesimas, techninis=""):
        super().__init__(pranesimas)
        self.kodas = kodas if kodas in KLAIDU_KODAI else "kita"
        self.pranesimas = pranesimas
        self.techninis = techninis


def pavadinimas(tiekejas):
    return TIEKEJAI.get(tiekejas, {}).get("pavadinimas", tiekejas)


def be_rakto(tiekejas):
    return bool(TIEKEJAI.get(tiekejas, {}).get("be_rakto"))


def palaiko_prieda(tiekejas, tipas):
    return tipas in TIEKEJAI.get(tiekejas, {}).get("priedai", ())


# ------------------------------------------------------------------ HTTP
def _siusti(url, antrastes, kunas, laikas):
    if SIUSTI is not None:
        return SIUSTI(url, antrastes, kunas, laikas)
    uzk = urllib.request.Request(url, data=kunas, method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "Brezly", **antrastes})
    try:
        with urllib.request.urlopen(uzk, timeout=laikas, context=ssl.create_default_context()) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            tekstas = e.read().decode("utf-8", "replace")
        except Exception:
            tekstas = ""
        return e.code, tekstas


def _monge_pranesimas(tekstas):
    """Tarpininko klaidos pranešimas (lietuviškai), jei kalba lietuvių; kitu atveju - None."""
    try:
        pr = (json.loads(tekstas or "{}").get("error") or {}).get("message") or ""
    except ValueError:
        return None
    return pr if pr and tr("lt", "en") == "lt" else None


def _klaida_is(tiekejas, kodas, tekstas):
    """HTTP klaidos kodas + tiekėjo atsakymas -> AIKlaida su suprantamu pranešimu."""
    vardas = pavadinimas(tiekejas)
    mazas = (tekstas or "").lower()
    trumpas = (tekstas or "")[:300]
    if tiekejas == "monge" and kodas in (401, 403, 429, 503):
        pr = _monge_pranesimas(tekstas)
        if kodas == 429:
            return AIKlaida("limitas", pr or tr("Nemokamas Monge AI limitas šiuo metu išnaudotas. Pabandyk vėliau arba įvesk savo nemokamą raktą Nustatymuose.",
                                                 "The free Monge AI limit is used up for now. Try later or enter your own free key in Settings."), trumpas)
        return AIKlaida("tiekejas", pr or tr("Monge AI šiuo metu neveikia. Įvesk savo nemokamą raktą Nustatymuose.",
                                             "Monge AI isn't working right now. Enter your own free key in Settings."), trumpas)
    if kodas in (401, 403) or (kodas == 400 and ("api key" in mazas or "api_key" in mazas)):
        return AIKlaida("raktas", tr(f"{vardas} raktas netinka. Patikrink, ar nukopijavai visą, arba susikurk naują.",
                                     f"The {vardas} key doesn't work. Check that you copied all of it, or create a new one."), trumpas)
    if kodas == 429:
        return AIKlaida("limitas", tr(f"Nemokamas {vardas} limitas šiuo metu išnaudotas. Pabandyk po minutės arba pakeisk tiekėją Nustatymuose.",
                                      f"The free {vardas} limit is used up for now. Try again in a minute or switch provider in Settings."), trumpas)
    if kodas == 404 or "not found" in mazas and "model" in mazas:
        return AIKlaida("modelis", tr(f"{vardas} nebeturi šio modelio.", f"{vardas} no longer has this model."), trumpas)
    if kodas == 413 or "too large" in mazas or "request payload size" in mazas:
        return AIKlaida("priedas", tr("Failas per didelis. Įkelk mažesnę nuotrauką ar PDF.",
                                      "The file is too large. Upload a smaller picture or PDF."), trumpas)
    if kodas and kodas >= 500:
        return AIKlaida("tiekejas", tr(f"{vardas} šiuo metu neatsako. Pabandyk po kelių minučių.",
                                       f"{vardas} isn't responding right now. Try again in a few minutes."), trumpas)
    return AIKlaida("kita", tr(f"{vardas} grąžino klaidą ({kodas}).", f"{vardas} returned an error ({kodas})."), trumpas)


def _uzklausa(tiekejas, url, antrastes, kunas, laikas):
    try:
        kodas, tekstas = _siusti(url, antrastes, json.dumps(kunas).encode("utf-8"), laikas)
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, ssl.SSLError, OSError) as e:
        raise AIKlaida("tinklas", tr(f"Nepavyko pasiekti {pavadinimas(tiekejas)}. Patikrink internetą - pamokos ir „Dėstytojo akis“ veikia ir be jo.",
                                     f"Couldn't reach {pavadinimas(tiekejas)}. Check your internet - lessons and „Tutor's eye“ work without it."),
                       str(e)[:200]) from None
    if kodas != 200:
        raise _klaida_is(tiekejas, kodas, tekstas)
    try:
        return json.loads(tekstas)
    except ValueError:
        raise AIKlaida("kita", tr("Netikėtas AI atsakymas.", "Unexpected AI response."), tekstas[:200]) from None


# ------------------------------------------------------------------ tiekėjai
def _gemini(raktas, modelis, sistema, zinutes, laikas):
    turinys = []
    for z in zinutes:
        dalys = [{"inlineData": {"mimeType": p["tipas"], "data": p["duomenys"]}} for p in z.get("priedai") or []]
        if z.get("tekstas"):
            dalys.append({"text": z["tekstas"]})
        turinys.append({"role": "model" if z["role"] == "assistant" else "user", "parts": dalys})
    kunas = {"systemInstruction": {"parts": [{"text": sistema}]}, "contents": turinys,
             "generationConfig": {"temperature": 0.4, "maxOutputTokens": MAKS_ISVESTIS}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelis}:generateContent"
    d = _uzklausa("gemini", url, {"x-goog-api-key": raktas}, kunas, laikas)
    if (d.get("promptFeedback") or {}).get("blockReason"):
        raise AIKlaida("turinys", tr("Gemini atsisakė atsakyti į šį klausimą. Perrašyk jį kitaip.",
                                     "Gemini declined to answer this question. Rephrase it."))
    kandidatai = d.get("candidates") or []
    dalys = ((kandidatai[0].get("content") or {}).get("parts") or []) if kandidatai else []
    return "".join(p.get("text", "") for p in dalys if not p.get("thought"))


def _groq_kunas(modelis, sistema, zinutes):
    zin = [{"role": "system", "content": sistema}]
    for z in zinutes:
        if z["role"] == "assistant":
            zin.append({"role": "assistant", "content": z.get("tekstas", "")})
            continue
        turinys = [{"type": "text", "text": z.get("tekstas") or "-"}]
        for p in z.get("priedai") or []:
            turinys.append({"type": "image_url", "image_url": {"url": f"data:{p['tipas']};base64,{p['duomenys']}"}})
        zin.append({"role": "user", "content": turinys if len(turinys) > 1 else turinys[0]["text"]})
    return {"model": modelis, "messages": zin, "temperature": 0.4, "max_tokens": MAKS_ISVESTIS}


def _groq_tekstas(d):
    pasirinkimai = d.get("choices") or []
    tekstas = ((pasirinkimai[0].get("message") or {}).get("content") or "") if pasirinkimai else ""
    return _MASTIS.sub("", tekstas).strip()


def _groq(raktas, modelis, sistema, zinutes, laikas):
    d = _uzklausa("groq", "https://api.groq.com/openai/v1/chat/completions",
                  {"Authorization": f"Bearer {raktas}"}, _groq_kunas(modelis, sistema, zinutes), laikas)
    return _groq_tekstas(d)


def _monge(raktas, modelis, sistema, zinutes, laikas):
    """Monge AI tarpininkas: tas pats Groq formatas, bet be rakto - jį prideda tarpininkas."""
    if "KURIAMA" in MONGE_AI_URL:
        raise AIKlaida("tiekejas", tr("Monge AI dar neparuoštas. Kol kas įvesk savo nemokamą raktą Nustatymuose.",
                                      "Monge AI isn't ready yet. For now, enter your own free key in Settings."))
    d = _uzklausa("monge", MONGE_AI_URL.rstrip("/") + "/v1/chat", {"X-Monge-Klientas": KLIENTAS},
                  _groq_kunas(modelis, sistema, zinutes), laikas)
    return _groq_tekstas(d)


def _claude(raktas, modelis, sistema, zinutes, laikas):
    zin = []
    for z in zinutes:
        turinys = []
        for p in z.get("priedai") or []:
            rusis = "document" if p["tipas"] == "application/pdf" else "image"
            turinys.append({"type": rusis, "source": {"type": "base64", "media_type": p["tipas"], "data": p["duomenys"]}})
        turinys.append({"type": "text", "text": z.get("tekstas") or "-"})
        zin.append({"role": z["role"], "content": turinys})
    kunas = {"model": modelis, "max_tokens": MAKS_ISVESTIS, "system": sistema, "messages": zin}
    d = _uzklausa("claude", "https://api.anthropic.com/v1/messages",
                  {"x-api-key": raktas, "anthropic-version": "2023-06-01"}, kunas, laikas)
    return "".join(b.get("text", "") for b in d.get("content") or [] if b.get("type") == "text")


_KVIESTI = {"monge": _monge, "gemini": _gemini, "groq": _groq, "claude": _claude}


def klausti(tiekejas, raktas, sistema, zinutes, modelis=None, laikas=LAIKAS):
    """Siunčia pokalbį tiekėjui, grąžina atsakymo tekstą. Jei modelio nėra - bando atsarginius."""
    if tiekejas not in _KVIESTI:
        raise AIKlaida("kita", tr("Nežinomas AI tiekėjas.", "Unknown AI provider."))
    if not (raktas or "").strip() and not be_rakto(tiekejas):
        raise AIKlaida("raktas", tr("Neįvestas AI raktas. Įvesk jį Nustatymuose → AI.", "No AI key yet. Enter it in Settings → AI."))
    for z in zinutes:
        for p in z.get("priedai") or []:
            if not palaiko_prieda(tiekejas, p.get("tipas")):
                raise AIKlaida("priedas", tr(f"{pavadinimas(tiekejas)} nepriima šio failo tipo. PDF skaito Gemini ir Claude, nuotraukas - visi.",
                                             f"{pavadinimas(tiekejas)} doesn't accept this file type. Gemini and Claude read PDFs, all of them read pictures."))
    eile = [modelis] if modelis else []
    eile += [m for m in MODELIAI[tiekejas] if m not in eile]
    paskutine = None
    for m in eile:
        try:
            tekstas = _KVIESTI[tiekejas]((raktas or "").strip(), m, sistema, zinutes, laikas)
        except AIKlaida as e:
            if e.kodas == "modelis":
                paskutine = e
                continue
            raise
        if not tekstas.strip():
            raise AIKlaida("turinys", tr("AI grąžino tuščią atsakymą. Pabandyk paklausti dar kartą.",
                                         "The AI returned an empty answer. Try asking again."))
        return tekstas.strip()
    raise paskutine or AIKlaida("modelis", tr("Nerastas veikiantis modelis.", "No working model found."))


def patikrinti_rakta(tiekejas, raktas):
    """Trumpa užklausa: ar raktas veikia. Grąžina None arba AIKlaida."""
    try:
        klausti(tiekejas, raktas, "Atsakyk vienu žodžiu.", [{"role": "user", "tekstas": "Ar girdi? Atsakyk: taip."}], laikas=30)
    except AIKlaida as e:
        return e
    return None
