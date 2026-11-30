"""Robot Framework-library voor het genereren en controleren van BSN-nummers (11-proef).

Gebruikt de logica uit ``bsn_gen.py``; zet beide bestanden in dezelfde map (of op het
Python-pad).

= Masker =

Een masker heeft maximaal 9 tekens. Cijfers staan vast, ``?`` (of ``x``, ``X``, ``.``, ``_``)
is een vrije positie. Kortere maskers worden aangevuld met voorloopnullen.
Voorbeeld: ``80000????`` geeft BSN's die met 80000 beginnen.

= Voorloopnullen =

Nummers korter dan 9 cijfers worden aangevuld met voorloopnullen: ``10000021`` wordt
gecontroleerd als ``010000021``. Spaties, punten en streepjes worden genegeerd.

= Uniek binnen een run =

De library onthoudt welke BSN's ze tijdens de run heeft uitgegeven en geeft geen enkel
nummer twee keer (scope GLOBAL). Met `Vergeet Uitgegeven Bsns` begin je opnieuw.

= Reproduceerbaar =

Geef een seed mee bij het importeren (``Library    BsnLibrary.py    seed=42``) of met
`Zet Seed`, dan krijg je elke run dezelfde nummers.
"""

import os
import random
import sys
from typing import List, Optional

# Zorg dat bsn_gen.py (in dezelfde map) altijd gevonden wordt, ook als de VS Code-
# extensie of robot de library laadt zonder deze map op het Python-pad.
_HIER = os.path.dirname(os.path.abspath(__file__))
if _HIER not in sys.path:
    sys.path.insert(0, _HIER)

import bsn_gen  # noqa: E402


class BsnLibrary:
    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ROBOT_LIBRARY_DOC_FORMAT = "ROBOT"

    def __init__(self, seed: Optional[int] = None):
        self._rng = random.Random(seed)
        self._uitgegeven = set()

    # ------------------------------------------------------------------ instellingen

    def zet_seed(self, seed: int):
        """Zet de seed voor de willekeurige generator, voor reproduceerbare nummers.

        Wist ook de lijst met uitgegeven BSN's.

        | `Zet Seed`    42
        """
        self._rng = random.Random(seed)
        self._uitgegeven.clear()

    def vergeet_uitgegeven_bsns(self):
        """Wist de lijst met BSN's die al zijn uitgegeven, zodat ze opnieuw gebruikt kunnen worden."""
        self._uitgegeven.clear()

    # ------------------------------------------------------------------ genereren

    def genereer_bsn(self, masker: str) -> str:
        """Geeft één geldig BSN dat aan ``masker`` voldoet en nog niet is uitgegeven in deze run.

        | ${bsn}=    `Genereer Bsn`    80000????
        """
        return self.genereer_bsns(masker, 1)[0]

    def genereer_bsns(self, masker: str, aantal: int = 10) -> List[str]:
        """Geeft een lijst van ``aantal`` geldige, unieke BSN's die aan ``masker`` voldoen.

        Nummers die al eerder in deze run zijn uitgegeven, worden overgeslagen.
        Faalt als er niet genoeg geldige BSN's meer over zijn voor het masker.

        | @{bsns}=    `Genereer Bsns`    80000????    aantal=5
        """
        if aantal < 1:
            raise ValueError("Aantal moet minimaal 1 zijn.")
        _, vrij = bsn_gen.parse_masker(masker)

        if len(vrij) <= 7:
            # Kleine ruimte: alles opsommen en uit de nog vrije nummers trekken
            pool = [b for b in bsn_gen.alle_bsns(masker) if b not in self._uitgegeven]
            if aantal > len(pool):
                raise AssertionError(
                    f"Nog maar {len(pool)} ongebruikte geldige BSN's voor masker '{masker}', "
                    f"{aantal} gevraagd.")
            gekozen = self._rng.sample(pool, aantal)
        else:
            gekozen, pogingen = [], 0
            while len(gekozen) < aantal:
                pogingen += 1
                if pogingen > aantal * 1000:
                    raise AssertionError(f"Te weinig unieke BSN's gevonden voor masker '{masker}'.")
                b = bsn_gen.willekeurige_bsns(masker, 1, self._rng)[0]
                if b not in self._uitgegeven and b not in gekozen:
                    gekozen.append(b)

        self._uitgegeven.update(gekozen)
        return sorted(gekozen)

    def genereer_ongeldig_bsn(self, masker: str) -> str:
        """Geeft een nummer dat aan ``masker`` voldoet maar NIET door de 11-proef komt.

        Handig voor negatieve tests.

        | ${fout}=    `Genereer Ongeldig Bsn`    80000????
        """
        cijfers, vrij = bsn_gen.parse_masker(masker)
        for _ in range(10000):
            c = [d if d is not None else self._rng.randrange(10) for d in cijfers]
            nummer = "".join(map(str, c))
            if not bsn_gen.is_geldig_bsn(nummer) and nummer != "000000000":
                return nummer
            if not vrij:
                break
        raise AssertionError(f"Met masker '{masker}' kan geen ongeldig nummer worden gemaakt.")

    def alle_bsns(self, masker: str) -> List[str]:
        """Geeft alle geldige BSN's voor ``masker``, oplopend gesorteerd.

        Telt niet mee als 'uitgegeven'. Let op: bij veel vrije posities is de lijst erg lang.

        | @{alle}=    `Alle Bsns`    80000????
        """
        return list(bsn_gen.alle_bsns(masker))

    def aantal_bsns(self, masker: str) -> int:
        """Geeft het aantal geldige BSN's dat bij ``masker`` mogelijk is.

        | ${n}=    `Aantal Bsns`    80000????    # 909
        """
        return bsn_gen.tel_bsns(masker)

    # ------------------------------------------------------------------ controleren

    def is_geldig_bsn(self, bsn: str) -> bool:
        """Geeft ``${True}`` als ``bsn`` geldig is, anders ``${False}``. Faalt nooit.

        | ${ok}=    `Is Geldig Bsn`    10000021    # ${True}
        """
        return bsn_gen.is_geldig_bsn(str(bsn))

    def normaliseer_bsn(self, bsn: str) -> str:
        """Geeft het BSN als 9 cijfers: scheidingstekens weg, aangevuld met voorloopnullen.

        | ${b}=    `Normaliseer Bsn`    1000.00.21    # 010000021
        """
        return bsn_gen.normaliseer_bsn(str(bsn))

    def uitwerking_elfproef(self, bsn: str) -> str:
        """Geeft de stap-voor-stap uitwerking van de 11-proef als tekst (en logt die).

        | ${tekst}=    `Uitwerking Elfproef`    123456789
        """
        tekst = bsn_gen.uitwerking(str(bsn))
        print(tekst)
        return tekst

    def bsn_moet_geldig_zijn(self, bsn: str):
        """Faalt als ``bsn`` geen geldig BSN is. De foutmelding bevat de uitwerking van de 11-proef.

        | `Bsn Moet Geldig Zijn`    10000021
        """
        if not bsn_gen.is_geldig_bsn(str(bsn)):
            raise AssertionError(bsn_gen.uitwerking(str(bsn)))

    def bsn_moet_ongeldig_zijn(self, bsn: str):
        """Faalt als ``bsn`` wel een geldig BSN is. De foutmelding bevat de uitwerking.

        | `Bsn Moet Ongeldig Zijn`    123456789
        """
        if bsn_gen.is_geldig_bsn(str(bsn)):
            raise AssertionError(f"{bsn} is onverwacht een geldig BSN.\n\n"
                                 + bsn_gen.uitwerking(str(bsn)))

    def bsn_moet_voldoen_aan_masker(self, bsn: str, masker: str):
        """Faalt als ``bsn`` niet aan ``masker`` voldoet (los van de 11-proef).

        | `Bsn Moet Voldoen Aan Masker`    ${bsn}    80000????
        """
        b = bsn_gen.normaliseer_bsn(str(bsn))
        cijfers, _ = bsn_gen.parse_masker(masker)
        for i, (c, m) in enumerate(zip(b, cijfers), 1):
            if m is not None and int(c) != m:
                raise AssertionError(
                    f"{bsn} voldoet niet aan masker '{masker}': positie {i} is {c}, verwacht {m}.")


# Robot Framework zoekt een class met dezelfde naam als het bestand. Op Windows komt de
# bestandsnaam soms in kleine letters binnen (bsnlibrary.py) en wordt de class dan niet
# gevonden ("contains no keywords"). Daarom is de class ook bereikbaar onder de werkelijke
# modulenaam, hoe het bestand ook heet.
globals()[__name__.rpartition(".")[2]] = BsnLibrary
