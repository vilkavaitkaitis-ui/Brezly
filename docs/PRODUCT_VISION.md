# Brėžly 2.0 – produkto vizija

**Brėžly – AI korepetitorius, kuris dirba šalia inžinerinės programos.** Jis mato, ką darai AutoCAD'e,
žino tavo užduotį, veda žingsniais ir patikrina darbą prieš atsiskaitymą. Braižai tu – Brėžly padeda suprasti.

**Sprendimas (2026-12-11, Vilius):** programoje pamokų nereikia – Brėžly yra AI programa. Mokoma tik pokalbyje:
AI pagal temų kelią paaiškina, duoda mažą užduotį AutoCAD'e ir patikrina, ką studentas nubraižė.
Pamokos, praktika, XP, lygiai ir spinta programoje nerodomi (kodas lieka svetainei ir AutoCAD priedui).

## Kam

Kolegijų ir universitetų inžinerijos studentams (1–2 kursas), kurie mokosi AutoCAD inžinerinės grafikos dalyke
ir daro praktinius darbus: formatai, projekcijos, pjūviai, kirtiniai, matmenys, schemos, 3D modelis ir lapas.
Pirmiausia – Lietuva (VIKO, VILNIUS TECH, KTU), anglų kalba jau yra, tad vėliau ir kitos šalys.

Brėžly renkasi ir naudoja pats studentas, ne mokykla (B2C, kaip Astra AI matematikai).

## Transformacija

| Prieš | Po |
|---|---|
| Užduoties PDF neaišku, nuo ko pradėti | Užduotis išskaidyta į žingsnius |
| Nežino, nuo ko pradėti mokytis AutoCAD | Pasirenka temą – AI paaiškina, duoda užduotį ir patikrina nubraižytą |
| Įstrigęs AutoCAD'e ieško YouTube ar klausia draugo | Klausia Brėžly – jis mato brėžinį ir atsako lietuviškai |
| Klaidas randa dėstytoja atsiskaitymo metu | „Dėstytojo akis“ randa jas anksčiau: rėmelis, kampinis įrašas, šriftas, sluoksniai |
| Nukopijuoja draugo darbą ir nieko neišmoksta | Korepetitorius veda užuominomis, todėl studentas supranta, ką daro |

## „Wow“ akimirka

Studentas įkelia savo praktinio darbo užduotį (PDF ar nuotrauką) ir per kelias sekundes gauna
aiškų planą: kokius vaizdus braižyti, kokiu masteliu, kokio formato lapas, ir nuo kurio žingsnio pradėti.
Antra akimirka – „Patikrink mano brėžinį“ randa tą klaidą, kurią būtų radusi dėstytoja.

## Kuo skiriasi nuo kitų

- **Mato tikrą darbą.** Bendri AI pokalbiai ir Astra mato tik nuotrauką ar tekstą. Brėžly per AutoCAD ryšį skaito brėžinį:
  sluoksnius, objektus, matmenis, lapus, kampinį įrašą.
- **Pagal standartus ir kursą.** Atsakymai remiasi LST EN ISO taisyklėmis ir Brėžly žinynu, ne bendru internetu.
- **Moko, o ne daro už tave.** Pagal nutylėjimą – užuominų laiptai. Taip Brėžly nebus draudžiamas dėstytojų.
- **Mokymosi ciklas su tikru brėžiniu.** Užduotis → studentas braižo AutoCAD'e → „Nubraižiau – patikrink“ (ar Ctrl+Alt+T)
  → AI lygina brėžinio objektus ir matmenis su užduotimi.
- **Nemokamas.** „Dėstytojo akis“ veikia be interneto. AI – su studento nemokamu raktu.

## Režimai (kaip Astra: Socratic / Solver / Exam Prep)

| Režimas | Ką daro |
|---|---|
| **Mokytis** | AI veda temą: paaiškina esmę, duoda mažą užduotį AutoCAD'e, patikrina; klausimams – užuominų laiptai |
| **Greita pagalba** | Trumpas tiesus atsakymas: kokia komanda, kur spausti, ką reiškia klaida |
| **Atsiskaitymas** | Patikra pagal užduotį ir standartus, sąrašas, ką taisyti prieš pateikiant |

## MVP (2.0)

**Būtina**
- Korepetitoriaus ekranas – pagrindinis Brėžly rodinys: pokalbis, trys režimai.
- AI su studento nemokamu raktu: Gemini (numatytas), Groq, Claude. Raktas lieka tik kompiuteryje.
- Brėžinio santrauka iš AutoCAD kaip AI kontekstas.
- „Dėstytojo akis“: taisyklių patikra be AI + AI paaiškinimas.
- Užduoties įkėlimas: PDF ar nuotrauka → planas.

- Temų kelias (10 temų nuo pirmų žingsnių iki PDF) ir mokymosi ciklas „Nubraižiau – patikrink“.

**Pageidautina**
- Pažanga: kurias temas AI jau patvirtino kaip išmoktas – kaip kontekstas kitam kartui.
- Pokalbio išsaugojimas tarp paleidimų.

**Galima vėliau**
- Inventor jungtis, vėliau SolidWorks ar Fusion.
- Kurso paketai (konkreti mokykla ir dalykas) – tik su dėstytojų sutikimu.
- „Brėžly Plus“: AI be rakto per Brėžly serverį (mokama). Kol nėra naudotojų – neįjungiama.

## Kas neįeina į 2.0

- Savas AI serveris ir mokėjimai (kol kas viskas nemokama).
- Mobilioji programėlė su AI.
- AI, kuris pats braižo studento užduotį jo faile.

## Verslas ir tikslai

- **Dabar:** viskas nemokama. Studentas pats prisijungia nemokamą AI raktą – Brėžly nieko nekainuoja.
- **Vėliau (jei bus naudotojų):** freemium kaip Astra – nemokamai lieka viskas, kas yra dabar, o „Plus“ duoda AI be rakto.
  Kodas jau dabar daromas taip, kad „Plus“ būtų dar vienas AI tiekėjas, ne perdarymas.
- **90 dienų tikslas:** pirmieji studentai naudoja korepetitorių savo praktiniams darbams ir grįžta antrą kartą.
- **Iš kur naudotojai:** TikTok (studento skausmas pirmą sekundę), studentų grupės, rekomendacijos.

## Prekės ženklas

Tonas – kaip vyresnio kurso draugas, kuris gerai moka AutoCAD: trumpai, lietuviškai, be pamokslavimo.
Dizainas lieka Brėžly (1.6 „Stiklas“). **Neturi atrodyti** kaip bendras pokalbių robotas ar sukčiavimo įrankis
„padarysiu namų darbus už tave“.
