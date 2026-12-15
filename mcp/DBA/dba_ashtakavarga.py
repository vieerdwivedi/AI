"""DBA Phase D support: Ashtakavarga (Bhinnashtakavarga and Sarvashtakavarga). Pure, no ephemeris.

Facts only: a bindu is a count of how many of the eight contributors (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn,
Lagna) are in a "benefic place" for a given planet, counted by whole signs from the contributor's natal sign. The numbers say
nothing about what a transit does; no source gives evidence beyond tradition, and the threshold lore (e.g. "28 bindus
is good") is NOT built.

TWO TABLE VARIANTS (option `variant`). The sources disagree on four entries; the totals are identical in both:
  bphs       (default) Moon from Moon 1,3,6,7,9,10,11; Moon from Mars 2,3,5,6,10,11; Moon from Jupiter 1,2,4,7,8,10,11;
             Venus from Mars 3,4,6,9,11,12. SUPPORTED BY THE DEVANAGARI OF BPHS ch.66 (read 2026-12-02), see below.
  alternate  my original table: Moon from Moon 1,3,6,7,10,11; Moon from Mars 2,3,5,6,9,10,11; Moon from Jupiter 1,4,7,8,10,11,12;
             Venus from Mars 3,5,6,9,11,12 (printed in some textbooks; not what the verses say)
`bphs` equals PyJHora's defaults (its comments attribute them to PVR Narasimha Rao's book); `alternate` equals PyJHora with its
six `moon_*` / `venus_*` flags switched off.
EVIDENCE FROM BPHS ch.66 (Sanskrit numbering). The chapter gives, for each planet, (a) the number of bindus (karana) in each house
counted from the contributors, in compounds such as `tanu-sva-ayu-tri-rishpheshu pancha` (v.16 Sun), v.20-21 (Moon), v.23-24
(Mars), v.28 (Mercury), v.31-32 (Jupiter), v.35-36 (Venus), v.38-39 (Saturn); and (b) the contributors of each rekha house by
house (v.43-68, Sun v.44-46, Moon v.46-48). Reading the numbers: Sun, Mars, Mercury, Jupiter and Saturn agree with the table in all
12 houses (test_ashtakavarga.py pins them); the Moon's line gives 2nd = 6 and 12th = 8 bindus (table `bphs`: 6 and 8; `alternate`:
7 and 7), and Venus's line gives 5th, 8th and 3rd = 2 bindus (`bphs`: 2; `alternate`: 5th = 1). The Moon's rekha lists show the 2nd
house contributors `Mars, Jupiter` (`kujaryau`), the 9th `Venus, Moon` (`shukrendu`, not Mars) and the 12th EMPTY (`shunyam`), which
fixes all four entries; a 5th-house list `Lagna, Mercury, Moon, Jupiter, Saturn, Venus` without Mars (v.57) fits Venus. The
machine glosses on enjoylearningsanskrit.com garble these lists, so the Devanagari was parsed by hand; the per-house totals
cross-check the parse (every planet's 12 counts add to 96 - its total).

TABLE: `ALTERNATE_PLACES[planet][contributor]` (the `alternate` variant; `places()` applies the four changes for `bphs`) = houses (counted from the contributor's sign, 1 = the same sign) in which
`planet` receives a bindu from that contributor. Pinned by these checks:
  1. the known totals: Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39; Sarvashtakavarga 337
  2. a hand-worked chart in test/test_ashtakavarga.py
  3. test/diff_ashtakavarga.py: the same numbers from PyJHora on random charts (its Moon / Venus variants are options there)
Not built: Trikona and Ekadhipatya sodhana (reductions), Pinda values, Kakshya, Prastara display beyond the per-contributor
rows, the Rahu/Ketu contributions of some schools.
"""
import dba_context as ctx

CONTRIBUTORS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Lagna")
BAV_TOTALS = {"Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54, "Jupiter": 56, "Venus": 52, "Saturn": 39}
SAV_TOTAL = 337

ALTERNATE_PLACES = {
    "Sun": {"Sun": (1, 2, 4, 7, 8, 9, 10, 11), "Moon": (3, 6, 10, 11), "Mars": (1, 2, 4, 7, 8, 9, 10, 11),
            "Mercury": (3, 5, 6, 9, 10, 11, 12), "Jupiter": (5, 6, 9, 11), "Venus": (6, 7, 12),
            "Saturn": (1, 2, 4, 7, 8, 9, 10, 11), "Lagna": (3, 4, 6, 10, 11, 12)},
    "Moon": {"Sun": (3, 6, 7, 8, 10, 11), "Moon": (1, 3, 6, 7, 10, 11), "Mars": (2, 3, 5, 6, 9, 10, 11),
             "Mercury": (1, 3, 4, 5, 7, 8, 10, 11), "Jupiter": (1, 4, 7, 8, 10, 11, 12),
             "Venus": (3, 4, 5, 7, 9, 10, 11), "Saturn": (3, 5, 6, 11), "Lagna": (3, 6, 10, 11)},
    "Mars": {"Sun": (3, 5, 6, 10, 11), "Moon": (3, 6, 11), "Mars": (1, 2, 4, 7, 8, 10, 11), "Mercury": (3, 5, 6, 11),
             "Jupiter": (6, 10, 11, 12), "Venus": (6, 8, 11, 12), "Saturn": (1, 4, 7, 8, 9, 10, 11),
             "Lagna": (1, 3, 6, 10, 11)},
    "Mercury": {"Sun": (5, 6, 9, 11, 12), "Moon": (2, 4, 6, 8, 10, 11), "Mars": (1, 2, 4, 7, 8, 9, 10, 11),
                "Mercury": (1, 3, 5, 6, 9, 10, 11, 12), "Jupiter": (6, 8, 11, 12), "Venus": (1, 2, 3, 4, 5, 8, 9, 11),
                "Saturn": (1, 2, 4, 7, 8, 9, 10, 11), "Lagna": (1, 2, 4, 6, 8, 10, 11)},
    "Jupiter": {"Sun": (1, 2, 3, 4, 7, 8, 9, 10, 11), "Moon": (2, 5, 7, 9, 11), "Mars": (1, 2, 4, 7, 8, 10, 11),
                "Mercury": (1, 2, 4, 5, 6, 9, 10, 11), "Jupiter": (1, 2, 3, 4, 7, 8, 10, 11),
                "Venus": (2, 5, 6, 9, 10, 11), "Saturn": (3, 5, 6, 12), "Lagna": (1, 2, 4, 5, 6, 7, 9, 10, 11)},
    "Venus": {"Sun": (8, 11, 12), "Moon": (1, 2, 3, 4, 5, 8, 9, 11, 12), "Mars": (3, 5, 6, 9, 11, 12),
              "Mercury": (3, 5, 6, 9, 11), "Jupiter": (5, 8, 9, 10, 11), "Venus": (1, 2, 3, 4, 5, 8, 9, 10, 11),
              "Saturn": (3, 4, 5, 8, 9, 10, 11), "Lagna": (1, 2, 3, 4, 5, 8, 9, 11)},
    "Saturn": {"Sun": (1, 2, 4, 7, 8, 10, 11), "Moon": (3, 6, 11), "Mars": (3, 5, 6, 10, 11, 12),
               "Mercury": (6, 8, 9, 10, 11, 12), "Jupiter": (5, 6, 11, 12), "Venus": (6, 11, 12),
               "Saturn": (3, 5, 6, 11), "Lagna": (1, 3, 4, 6, 10, 11)},
}


VARIANTS = ("bphs", "alternate")
DEFAULT_VARIANT = "bphs"


def places(variant=DEFAULT_VARIANT):
    """The benefic-place table of a variant (a fresh copy)."""
    if variant not in VARIANTS:
        raise ValueError("variant must be one of %s" % (VARIANTS,))
    t = {p: {w: tuple(h) for w, h in d.items()} for p, d in ALTERNATE_PLACES.items()}
    if variant == "bphs":
        t["Moon"]["Moon"] = tuple(sorted(set(t["Moon"]["Moon"]) | {9}))
        t["Moon"]["Mars"] = tuple(h for h in t["Moon"]["Mars"] if h != 9)
        t["Moon"]["Jupiter"] = tuple(sorted((set(t["Moon"]["Jupiter"]) | {2}) - {12}))
        t["Venus"]["Mars"] = tuple(sorted((set(t["Venus"]["Mars"]) | {4}) - {5}))
    return t


def contributor_signs(cx):
    """Natal sign index of each contributor (Lagna = the lagna sign)."""
    out = {p: cx.sign[p] for p in ctx.SEVEN}
    out["Lagna"] = cx.lagna
    return out


def prastara(planet, signs, variant=DEFAULT_VARIANT):
    """{contributor: [12 flags per sign Aries..Pisces]}: where each contributor gives `planet` a bindu."""
    rows, table = {}, places(variant)
    for who in CONTRIBUTORS:
        flags = [0] * 12
        for h in table[planet][who]:
            flags[(signs[who] + h - 1) % 12] = 1
        rows[who] = flags
    return rows


def bhinna(planet, signs, variant=DEFAULT_VARIANT):
    """Bhinnashtakavarga of `planet`: bindus in each of the 12 signs, Aries first."""
    rows = prastara(planet, signs, variant)
    return [sum(rows[who][s] for who in CONTRIBUTORS) for s in range(12)]


def ashtakavarga(cx, variant=DEFAULT_VARIANT):
    """{"bav": {planet: [12]}, "sav": [12], "contributor_signs": {...}} for a chart (Rahu and Ketu are not contributors)."""
    signs = contributor_signs(cx)
    bav = {p: bhinna(p, signs, variant) for p in ctx.SEVEN}
    return {"variant": variant, "bav": bav, "sav": [sum(bav[p][s] for p in ctx.SEVEN) for s in range(12)],
            "contributor_signs": {k: ctx.SIGNS[v] for k, v in signs.items()}}


# ---------- Sodhana (reductions) and pindas ----------
# SOURCE STATUS: the rules below are the standard Trikona and Ekadhipatya reductions and the Rasi / Graha pindas as given in PVR
# Narasimha Rao's book and secondary references (and as implemented by PyJHora, which this module is checked against). The BPHS
# verses on them (ch.67-68) were NOT decoded. Two points are conventions: (1) the Ekadhipatya rule for an occupied / empty pair with
# EQUAL values (the printed rule omits it; PyJHora, and here, the empty sign goes to zero), (2) what counts as "occupied":
# `occupancy="pyjhora"` = any planet, a node or the lagna in the sign (PyJHora's test); `"seven_planets"` = Sun..Saturn only.
RASIMANA = {"pvr": (7, 10, 8, 4, 10, 6, 7, 8, 9, 5, 11, 12), "alternate": (7, 10, 8, 4, 10, 5, 7, 8, 9, 5, 11, 12)}
GRAHAMANA = {"Sun": 5, "Moon": 5, "Mars": 8, "Mercury": 5, "Jupiter": 10, "Venus": 7, "Saturn": 5}
DUAL_PAIRS = ((0, 7), (2, 5), (8, 11), (1, 6), (9, 10))     # Mars, Mercury, Jupiter, Venus, Saturn
OCCUPANCY = ("pyjhora", "seven_planets")


def trikona_sodhana(bav):
    """Reduce a 12-list for the four trikona groups (signs r, r+4, r+8): any zero = no change; all equal = all zero; else subtract the minimum."""
    out = list(bav)
    for r in range(4):
        a, b, c = out[r], out[r + 4], out[r + 8]
        if a == 0 or b == 0 or c == 0:
            continue
        m = a if a == b == c else min(a, b, c)
        out[r], out[r + 4], out[r + 8] = a - m, b - m, c - m
    return out


def ekadhipatya_sodhana(bav, occupied):
    """Reduce a 12-list for the five pairs of signs owned by one planet. `occupied` = set of sign indices counted as occupied."""
    out = list(bav)
    for r1, r2 in DUAL_PAIRS:
        o1, o2 = r1 in occupied, r2 in occupied
        if out[r1] == 0 or out[r2] == 0 or (o1 and o2):
            continue
        if not o1 and not o2:
            m = min(out[r1], out[r2]) if out[r1] != out[r2] else 0
            out[r1] = out[r2] = m
        elif o1:
            out[r2] = 0 if out[r2] <= out[r1] else out[r1]
        else:
            out[r1] = 0 if out[r1] <= out[r2] else out[r2]
    return out


def sodhana(cx, variant=DEFAULT_VARIANT, rasimana="pvr", occupancy="pyjhora"):
    """{planet: {"trikona": [12], "ekadhipatya": [12], "rasi_pinda", "graha_pinda", "sodhya_pinda"}} for Sun..Saturn."""
    if rasimana not in RASIMANA:
        raise ValueError("rasimana must be one of %s" % (sorted(RASIMANA),))
    if occupancy not in OCCUPANCY:
        raise ValueError("occupancy must be one of %s" % (OCCUPANCY,))
    base = ashtakavarga(cx, variant)["bav"]
    if occupancy == "pyjhora":
        occ = {cx.sign[p] for p in ctx.SEVEN + ctx.NODES} | {cx.lagna}
    else:
        occ = {cx.sign[p] for p in ctx.SEVEN}
    out = {}
    for p in ctx.SEVEN:
        t = trikona_sodhana(base[p])
        e = ekadhipatya_sodhana(t, occ)
        rp = sum(v * m for v, m in zip(e, RASIMANA[rasimana]))
        gp = sum(GRAHAMANA[q] * e[cx.sign[q]] for q in ctx.SEVEN)
        out[p] = {"trikona": t, "ekadhipatya": e, "rasi_pinda": rp, "graha_pinda": gp, "sodhya_pinda": rp + gp}
    return out


# ---------- Kakshya ----------
KAKSHYA_LORDS = ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Lagna")      # from the start of each sign, 3 deg 45 min each


def kakshya(longitude):
    """(index 0..7, lord) of the kakshya containing the sidereal longitude. Order of lords from memory of the standard rule, not decoded from a verse."""
    k = int((longitude % 30) // (30 / 8))
    return k, KAKSHYA_LORDS[min(k, 7)]
