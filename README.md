# bsn_gen.py

Genereer BSN-nummers die aan een opgegeven **masker** voldoen en de **11-proef** doorstaan. Bedoeld voor testdoeleinden: met een vast voorvoegsel (bijv. `80000`) zijn testgevallen direct herkenbaar.

## Vereisten

- Python 3.8 of nieuwer
- Geen externe pakketten (voor gebruik in Robot Framework: `robotframework`)

## Bestanden

| Bestand | Inhoud |
|---|---|
| `bsn_gen.py` | commandoregelprogramma én Python-module met alle logica |
| `BsnLibrary.py` | Robot Framework-library (keywords) bovenop `bsn_gen.py` |
| `bsn_voorbeeld.robot` | voorbeeldtests die laten zien hoe je de keywords gebruikt |

## Voorloopnullen

Een BSN heeft 9 cijfers, maar oudere nummers worden vaak zonder voorloopnul geschreven. Nummers (en maskers) korter dan 9 tekens worden daarom links aangevuld met nullen:

- `10000021` wordt gecontroleerd als `010000021` (geldig)
- masker `1000002?` wordt `01000002?`

Bij `--controleer` mogen spaties, punten en streepjes in het nummer staan (`0100.00.021`, `0100 00 021`); die worden genegeerd.

## Masker

Een masker bestaat uit maximaal **9 tekens** (korter wordt aangevuld met voorloopnullen):

| Teken | Betekenis |
|---|---|
| `0`–`9` | vast cijfer op die positie |
| `?` `x` `X` `.` `_` | vrije positie (wordt ingevuld) |

Voorbeelden:

- `80000????`: alle BSN's beginnen met `80000`
- `8????????`: alle BSN's beginnen met `8`
- `8?00?00??`: vrije posities mogen overal staan

## Gebruik

```bash
python3 bsn_gen.py 80000????              # 10 willekeurige, unieke BSN's
python3 bsn_gen.py 80000???? -n 50        # 50 willekeurige, unieke BSN's
python3 bsn_gen.py 80000???? --alle       # alle geldige BSN's, oplopend
python3 bsn_gen.py 80000???? --tel        # alleen het aantal mogelijke BSN's
python3 bsn_gen.py 80000???? -n 20 --seed 42 -o test_bsns.txt
python3 bsn_gen.py --controleer 111222333 123456789
python3 bsn_gen.py --controleer 111222333 123456789 --kort
```

### Opties

| Optie | Omschrijving |
|---|---|
| `masker` | maximaal 9 tekens, zie hierboven |
| `-n`, `--aantal N` | aantal te genereren BSN's (standaard 10) |
| `--alle` | toon alle geldige BSN's voor het masker, oplopend |
| `--tel` | toon alleen hoeveel geldige BSN's er voor het masker bestaan |
| `--seed N` | vaste seed, zodat je elke keer dezelfde set krijgt |
| `-o`, `--uitvoer BESTAND` | schrijf naar een bestand in plaats van naar het scherm |
| `--controleer BSN ...` | controleer nummers, met stap-voor-stap uitwerking van de 11-proef |
| `-k`, `--kort` | bij `--controleer`: alleen het resultaat per nummer, zonder uitwerking |

Uitvoer: één BSN per regel, gesorteerd. Binnen één run komt geen nummer dubbel voor.

### Uitwerking bij `--controleer`

Per nummer toont het script:

1. eventuele aanvulling met voorloopnullen;
2. een tabel met per positie het cijfer, het gewicht en het product;
3. de som, de deling door 11 en de rest;
4. het resultaat met de reden:
   - **GELDIG**: de som is deelbaar door 11;
   - **ONGELDIG**: de som is niet deelbaar door 11. Het script toont dan welk laatste cijfer het nummer wel geldig zou maken, of meldt dat dit niet kan omdat dat cijfer 10 zou moeten zijn;
   - **ONGELDIG**: het formaat klopt niet (meer dan 9 cijfers, andere tekens dan cijfers) of het nummer is `000000000`.

```
$ python3 bsn_gen.py --controleer 10000021
BSN: 10000021
  8 cijfers, aangevuld met voorloopnullen tot 9: 010000021

  Positie  Cijfer  Gewicht  Product
        1       0        9        0
        2       1        8        8
        3       0        7        0
        4       0        6        0
        5       0        5        0
        6       0        4        0
        7       0        3        0
        8       2        2        4
        9       1       -1       -1
                       Som       11

  Berekening: 9·0 + 8·1 + 7·0 + 6·0 + 5·0 + 4·0 + 3·0 + 2·2 − 1·1 = 11
  11 gedeeld door 11 = 1, rest 0
  Resultaat: GELDIG - de som 11 is deelbaar door 11 (1 × 11 = 11).
```

Voor een ongeldig nummer, zoals `123456789`, eindigt de uitwerking met:

```
  147 gedeeld door 11 = 13, rest 4
  Resultaat: ONGELDIG - de som 147 is niet deelbaar door 11 (rest 4).
  De eerste 8 cijfers geven samen 156. Met laatste cijfer 2 zou het kloppen: 156 − 2 = 154 = 14 × 11 -> 123456782.
```

### Alleen het resultaat (`--kort`)

Met `-k` / `--kort` krijg je per nummer één regel, zonder uitwerking:

```
$ python3 bsn_gen.py --controleer 10000021 123456789 12a --kort
10000021 (= 010000021): geldig
123456789: ONGELDIG (som niet deelbaar door 11)
12a: ONGELDIG (bevat een ongeldig teken 'a'; een BSN bestaat alleen uit cijfers)
```

## De 11-proef

Een BSN `d1 d2 … d9` is geldig als:

```
9·d1 + 8·d2 + 7·d3 + 6·d4 + 5·d5 + 4·d6 + 3·d7 + 2·d8 − 1·d9  ≡ 0  (mod 11)
```

Het nummer `000000000` wordt altijd afgekeurd.

**Voorbeeld:** `800000006`

```
9·8 + 8·0 + 7·0 + 6·0 + 5·0 + 4·0 + 3·0 + 2·0 − 1·6 = 72 − 6 = 66 = 6 × 11  ✓
```

## Hoe het werkt

Het script raadt niet net zo lang tot er een geldig nummer uitkomt. Op één vrije positie na worden alle vrije posities ingevuld, en het laatste vrije cijfer wordt direct uitgerekend zodat de som deelbaar is door 11. Omdat 11 een priemgetal is, is daar altijd precies één uitkomst voor (0–10). Is die uitkomst 10, dan bestaat er voor die combinatie geen geldig BSN en wordt hij overgeslagen.

- **Kleine maskers** (maximaal 7 vrije posities): alle geldige nummers worden opgesomd en daaruit wordt willekeurig getrokken.
- **Grote maskers** (8 of 9 vrije posities): willekeurige cijfers plus het berekende controlecijfer, totdat er genoeg unieke nummers zijn.

Per 10 combinaties van de overige cijfers levert dat gemiddeld zo'n 9 geldige BSN's op. Voor `80000????` zijn dat er bijvoorbeeld **909**.

## Gebruik als module

```python
import random
from bsn_gen import is_geldig_bsn, alle_bsns, willekeurige_bsns, tel_bsns, uitwerking

is_geldig_bsn("800000006")                            # True
is_geldig_bsn("10000021")                             # True (= 010000021)
print(uitwerking("123456789"))                        # stap-voor-stap uitwerking
tel_bsns("80000????")                                 # 909
list(alle_bsns("80000????"))[:3]                      # ['800000006', '800000018', '800000031']
willekeurige_bsns("80000????", 5, random.Random(42))  # 5 unieke BSN's
```

## Gebruik in Robot Framework

`BsnLibrary.py` maakt de functies beschikbaar als Robot Framework-keywords. De logica blijft in `bsn_gen.py`; zet beide bestanden in dezelfde map.

```bash
pip install robotframework
robot --pythonpath . bsn_voorbeeld.robot
```

```robotframework
*** Settings ***
Library    BsnLibrary.py    seed=42     # seed is optioneel

*** Test Cases ***
Klant Aanmaken Met Test-BSN
    ${bsn}=    Genereer Bsn    80000????
    Bsn Moet Geldig Zijn    ${bsn}
```

### Keywords

| Keyword | Argumenten | Omschrijving |
|---|---|---|
| `Genereer Bsn` | masker | één geldig, nog niet uitgegeven BSN |
| `Genereer Bsns` | masker, aantal=10 | lijst van unieke geldige BSN's |
| `Genereer Ongeldig Bsn` | masker | nummer volgens masker dat de 11-proef níet haalt (negatieve tests) |
| `Alle Bsns` | masker | alle geldige BSN's voor het masker |
| `Aantal Bsns` | masker | aantal mogelijke geldige BSN's |
| `Is Geldig Bsn` | bsn | `${True}` / `${False}`, faalt nooit |
| `Normaliseer Bsn` | bsn | 9 cijfers, met voorloopnullen (`10000021` → `010000021`) |
| `Uitwerking Elfproef` | bsn | stap-voor-stap uitwerking als tekst (ook in het log) |
| `Bsn Moet Geldig Zijn` | bsn | faalt als ongeldig; de foutmelding bevat de uitwerking |
| `Bsn Moet Ongeldig Zijn` | bsn | faalt als het nummer toch geldig is |
| `Bsn Moet Voldoen Aan Masker` | bsn, masker | faalt als het nummer niet bij het masker past |
| `Zet Seed` | seed | vaste seed instellen (wist ook de uitgegeven nummers) |
| `Vergeet Uitgegeven Bsns` | | uitgegeven nummers mogen weer gebruikt worden |

**Uniek binnen een run:** de library onthoudt welke BSN's al zijn uitgegeven via `Genereer Bsn(s)` en geeft die niet nogmaals, ook niet in een andere test of suite binnen dezelfde run. Raken de nummers voor een masker op, dan faalt het keyword met een duidelijke melding.

### VS Code (RobotCode)

Worden de keywords niet herkend in VS Code:

1. Zet `bsn_gen.py` en `BsnLibrary.py` in **dezelfde map**.
2. Zet in `.vscode/settings.json` van je project:
   ```json
   { "robotcode.robot.pythonPath": ["."] }
   ```
   Staan de bestanden in een submap, bijv. `libraries/`, gebruik dan `["./libraries"]`.
3. Zorg dat de Python-interpreter die VS Code gebruikt (`Python: Select Interpreter`) `robotframework` heeft geïnstalleerd.
4. Voer uit: `Ctrl+Shift+P` → **RobotCode: Clear Cache and Restart Language Servers**.

Lukt het dan nog niet, ga met de muis op de `Library`-regel staan: daar staat de foutmelding van het laden.

**"Imported library ... contains no keywords":** Robot Framework zoekt een class met dezelfde naam als het bestand. Op Windows komt de bestandsnaam soms in kleine letters binnen (`bsnlibrary.py`), waardoor de class `BsnLibrary` niet werd gevonden. Vanaf deze versie maakt `BsnLibrary.py` de class ook bereikbaar onder de werkelijke bestandsnaam, dus het werkt ongeacht hoofd- of kleine letters (of als je het bestand hernoemt). Voer na het vervangen van het bestand opnieuw **RobotCode: Clear Cache and Restart Language Servers** uit.

**Documentatie van de keywords** genereer je met:

```bash
python3 -m robot.libdoc BsnLibrary.py BsnLibrary.html
```

## Let op

Dat je nummers aan het masker herkenbaar zijn, betekent niet dat ze niet echt aan iemand zijn uitgegeven. Elk nummer dat de 11-proef haalt, kan een bestaand BSN zijn. Gebruik gegenereerde nummers daarom alleen in test- en ontwikkelomgevingen en houd ze buiten productiesystemen.
