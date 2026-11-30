#!/usr/bin/env python3
"""
bsn_gen.py - Genereer BSN-nummers die aan een masker voldoen en de 11-proef doorstaan.

Masker: 9 tekens, cijfers staan vast, '?' (of 'x', 'X', '.', '_') is een vrije positie.
    80000????   -> alle BSN's beginnen met 80000
Kortere maskers en BSN's worden aangevuld met voorloopnullen (10000021 = 010000021).

11-proef (BSN-variant):
    9*d1 + 8*d2 + 7*d3 + 6*d4 + 5*d5 + 4*d6 + 3*d7 + 2*d8 - 1*d9  ≡ 0 (mod 11)

Voorbeelden:
    python3 bsn_gen.py 80000????              # 10 willekeurige BSN's
    python3 bsn_gen.py 80000???? -n 50        # 50 willekeurige, unieke BSN's
    python3 bsn_gen.py 80000???? --alle       # alle geldige BSN's, oplopend
    python3 bsn_gen.py 80000???? --tel        # alleen het aantal mogelijke BSN's
    python3 bsn_gen.py 80000???? -n 20 --seed 42 -o test_bsns.txt
    python3 bsn_gen.py --controleer 800001234 111222333
    python3 bsn_gen.py --controleer 800001234 111222333 --kort
"""

import argparse
import itertools
import random
import sys

GEWICHTEN = (9, 8, 7, 6, 5, 4, 3, 2, -1)
JOKERS = set("?xX._")


SCHEIDINGSTEKENS = " .-"


def normaliseer_bsn(bsn: str) -> str:
    """Verwijder spaties/punten/streepjes en vul aan tot 9 cijfers met voorloopnullen.
    Gooit ValueError als het geen geldig formaat is."""
    s = str(bsn).strip()
    for t in SCHEIDINGSTEKENS:
        s = s.replace(t, "")
    if not s:
        raise ValueError("leeg nummer")
    if not s.isdigit():
        fout = next(c for c in s if not c.isdigit())
        raise ValueError(f"bevat een ongeldig teken '{fout}'; een BSN bestaat alleen uit cijfers")
    if len(s) > 9:
        raise ValueError(f"heeft {len(s)} cijfers; een BSN heeft er hooguit 9")
    return s.zfill(9)


def is_geldig_bsn(bsn: str) -> bool:
    """Controleer of een BSN geldig is. Kortere nummers worden aangevuld met voorloopnullen,
    dus '10000021' wordt gecontroleerd als '010000021'."""
    try:
        s = normaliseer_bsn(bsn)
    except ValueError:
        return False
    if s == "000000000":
        return False
    return sum(int(c) * w for c, w in zip(s, GEWICHTEN)) % 11 == 0


def kort_resultaat(bsn: str) -> str:
    """Eén regel per nummer: geldig of ongeldig, met korte reden."""
    try:
        s = normaliseer_bsn(bsn)
    except ValueError as e:
        return f"{bsn}: ONGELDIG ({e})"
    kaal = "".join(c for c in str(bsn) if c.isdigit())
    naam = f"{bsn} (= {s})" if s != kaal else str(bsn)
    if s == "000000000":
        return f"{naam}: ONGELDIG (000000000 is uitgesloten)"
    if is_geldig_bsn(s):
        return f"{naam}: geldig"
    return f"{naam}: ONGELDIG (som niet deelbaar door 11)"


def uitwerking(bsn: str) -> str:
    """Geef een stap-voor-stap uitwerking van de 11-proef voor dit nummer."""
    regels = [f"BSN: {bsn}"]
    try:
        s = normaliseer_bsn(bsn)
    except ValueError as e:
        regels.append(f"  Resultaat: ONGELDIG - het nummer {e}.")
        return "\n".join(regels)

    kaal = "".join(c for c in str(bsn) if c.isdigit())
    if s != kaal:
        regels.append(f"  {len(kaal)} cijfers, aangevuld met voorloopnullen tot 9: {s}")
    if s == "000000000":
        regels.append("  Resultaat: ONGELDIG - 000000000 is nooit een geldig BSN "
                      "(de som is wel 0, maar het nummer is uitgesloten).")
        return "\n".join(regels)

    regels.append("")
    regels.append("  Positie  Cijfer  Gewicht  Product")
    totaal = 0
    for i, (c, w) in enumerate(zip(s, GEWICHTEN), 1):
        p = int(c) * w
        totaal += p
        regels.append(f"  {i:>7}  {c:>6}  {w:>7}  {p:>7}")
    regels.append(f"  {'':>7}  {'':>6}  {'Som':>7}  {totaal:>7}")
    regels.append("")

    termen = " + ".join(f"{w}·{c}" for c, w in zip(s[:8], GEWICHTEN[:8]))
    regels.append(f"  Berekening: {termen} − 1·{s[8]} = {totaal}")
    rest = totaal % 11
    regels.append(f"  {totaal} gedeeld door 11 = {totaal // 11}, rest {rest}")

    if rest == 0:
        regels.append(f"  Resultaat: GELDIG - de som {totaal} is deelbaar door 11 "
                      f"({totaal // 11} × 11 = {totaal}).")
    else:
        som8 = totaal + int(s[8])           # som zonder het laatste cijfer
        nodig = som8 % 11                   # laatste cijfer dat de som deelbaar zou maken
        regels.append(f"  Resultaat: ONGELDIG - de som {totaal} is niet deelbaar door 11 (rest {rest}).")
        if nodig <= 9:
            regels.append(f"  De eerste 8 cijfers geven samen {som8}. Met laatste cijfer {nodig} "
                          f"zou het kloppen: {som8} − {nodig} = {som8 - nodig} = "
                          f"{(som8 - nodig) // 11} × 11 -> {s[:8]}{nodig}.")
        else:
            regels.append(f"  De eerste 8 cijfers geven samen {som8}. Het laatste cijfer zou 10 "
                          f"moeten zijn, dus met deze eerste 8 cijfers bestaat geen geldig BSN.")
    return "\n".join(regels)


def parse_masker(masker: str):
    """Geeft (vaste_cijfers, vrije_posities) terug. vaste_cijfers bevat None op vrije plekken."""
    masker = masker.strip()
    if not masker or len(masker) > 9:
        raise ValueError(f"Masker moet 1 t/m 9 tekens zijn, '{masker}' heeft er {len(masker)}.")
    masker = masker.rjust(9, "0")  # korter masker: aanvullen met voorloopnullen
    cijfers, vrij = [], []
    for i, c in enumerate(masker):
        if c.isdigit():
            cijfers.append(int(c))
        elif c in JOKERS:
            cijfers.append(None)
            vrij.append(i)
        else:
            raise ValueError(f"Ongeldig teken '{c}' op positie {i + 1} in masker.")
    return cijfers, vrij


def _los_op(cijfers, pos):
    """Bereken het cijfer op positie `pos` zodat de 11-proef klopt. None als dat niet kan (uitkomst 10)."""
    rest = sum(d * GEWICHTEN[i] for i, d in enumerate(cijfers) if i != pos)
    w = GEWICHTEN[pos] % 11
    # w * d ≡ -rest (mod 11); 11 is priem, dus w heeft een inverse
    d = (-rest * pow(w, -1, 11)) % 11
    return d if d <= 9 else None


def alle_bsns(masker: str):
    """Generator van alle geldige BSN's voor het masker, in oplopende volgorde."""
    cijfers, vrij = parse_masker(masker)
    if not vrij:
        bsn = "".join(map(str, cijfers))
        if is_geldig_bsn(bsn):
            yield bsn
        return
    # Laatste vrije positie wordt berekend, de rest wordt doorlopen
    oplos_pos, doorloop = vrij[-1], vrij[:-1]
    for combi in itertools.product(range(10), repeat=len(doorloop)):
        c = cijfers[:]
        for p, d in zip(doorloop, combi):
            c[p] = d
        d = _los_op(c, oplos_pos)
        if d is None:
            continue
        c[oplos_pos] = d
        bsn = "".join(map(str, c))
        if bsn != "000000000":
            yield bsn


def tel_bsns(masker: str) -> int:
    return sum(1 for _ in alle_bsns(masker))


def willekeurige_bsns(masker: str, aantal: int, rng: random.Random):
    """Geef `aantal` unieke, willekeurige geldige BSN's terug."""
    cijfers, vrij = parse_masker(masker)
    # Kleine ruimte (<= 1 miljoen combinaties te doorlopen): alles opsommen en trekken
    if len(vrij) <= 7:
        pool = list(alle_bsns(masker))
        if aantal > len(pool):
            raise ValueError(f"Er zijn maar {len(pool)} geldige BSN's voor dit masker, "
                             f"{aantal} gevraagd.")
        return sorted(rng.sample(pool, aantal))
    # Grote ruimte: willekeurig gokken en laatste cijfer oplossen
    oplos_pos, doorloop = vrij[-1], vrij[:-1]
    gevonden = set()
    pogingen = 0
    while len(gevonden) < aantal:
        pogingen += 1
        if pogingen > aantal * 1000:
            raise RuntimeError("Te weinig unieke BSN's gevonden; verklein het aantal.")
        c = cijfers[:]
        for p in doorloop:
            c[p] = rng.randrange(10)
        d = _los_op(c, oplos_pos)
        if d is None:
            continue
        c[oplos_pos] = d
        bsn = "".join(map(str, c))
        if bsn != "000000000":
            gevonden.add(bsn)
    return sorted(gevonden)


def main():
    ap = argparse.ArgumentParser(
        description="Genereer BSN-nummers (11-proef) volgens een masker, voor testdoeleinden.",
        epilog="Voorbeeld: %(prog)s 80000???? -n 25")
    ap.add_argument("masker", nargs="?", help="9 tekens, bv. 80000???? ('?' = vrij cijfer)")
    ap.add_argument("-n", "--aantal", type=int, default=10, help="aantal BSN's (standaard 10)")
    ap.add_argument("--alle", action="store_true", help="alle geldige BSN's voor het masker")
    ap.add_argument("--tel", action="store_true", help="toon alleen hoeveel BSN's er mogelijk zijn")
    ap.add_argument("--seed", type=int, help="seed voor reproduceerbare uitvoer")
    ap.add_argument("-o", "--uitvoer", help="schrijf naar dit bestand i.p.v. het scherm")
    ap.add_argument("--controleer", nargs="+", metavar="BSN",
                    help="controleer BSN's, met uitwerking van de 11-proef")
    ap.add_argument("-k", "--kort", action="store_true",
                    help="bij --controleer: alleen het resultaat, zonder uitwerking")
    args = ap.parse_args()

    if args.controleer:
        if args.kort:
            print("\n".join(kort_resultaat(b) for b in args.controleer))
        else:
            print("\n\n".join(uitwerking(b) for b in args.controleer))
        return
    if args.kort:
        ap.error("--kort werkt alleen samen met --controleer")

    if not args.masker:
        ap.error("geef een masker op, bv. 80000????")

    try:
        if args.tel:
            print(tel_bsns(args.masker))
            return
        if args.alle:
            resultaat = alle_bsns(args.masker)
        else:
            resultaat = willekeurige_bsns(args.masker, args.aantal, random.Random(args.seed))
    except (ValueError, RuntimeError) as e:
        sys.exit(f"Fout: {e}")

    uit = open(args.uitvoer, "w", encoding="utf-8") if args.uitvoer else sys.stdout
    try:
        for bsn in resultaat:
            uit.write(bsn + "\n")
    except BrokenPipeError:  # bv. bij '| head'
        sys.stderr.close()
    finally:
        if args.uitvoer:
            uit.close()


if __name__ == "__main__":
    main()
