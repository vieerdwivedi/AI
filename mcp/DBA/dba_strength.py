"""DBA: the position-only components of Shadbala, in virupas (60 virupas = 1 rupa). Pure, no ephemeris.

BUILT: Uccha bala, Kendradi bala, Naisargika bala, Dig bala. NOT BUILT (so no total, no rupa, no "strong" verdict is given): the other
Sthana parts (Saptavargaja, Ojayugma, Drekkana), the nine Kala bala parts, Cheshta bala and Drik bala. Shadbala is therefore NOT
complete here and the "strong (balibhiH)" condition of the Mahapurusha verse (BPHS 75.1) is still untested; these numbers are inputs
a person can look at, nothing more.

DEFINITIONS (standard Parashari / Saravali, written from knowledge, not decoded from BPHS ch.27 verses):
  Uccha bala     angular distance of the planet from its deep debilitation point, folded to 0..180, divided by 3 (0..60).
                 Deep debilitation point = the point opposite the deep exaltation point of BPHS 3.49-50 (dba_context tables).
  Kendradi bala  60 in a kendra (1/4/7/10 from the lagna), 30 in a panapara (2/5/8/11), 15 in an apoklima (3/6/9/12); whole signs.
  Naisargika     fixed: Sun 60, Moon 51.43, Venus 42.86, Jupiter 34.29, Mercury 25.71, Mars 17.14, Saturn 8.57 (60 x 7..1 / 7).
  Dig bala       distance from the powerless point / 3 (0..60). Strongest point (the cusp): Mercury and Jupiter at the 1st, Sun and
                 Mars at the 10th, Saturn at the 7th, Moon and Venus at the 4th. Cusps are EQUAL-HOUSE points from the lagna degree
                 (house h cusp = lagna + 30 (h-1)); other house systems give other numbers.
Each value is rounded to 2 decimals.
"""
import dba_context as ctx

NAISARGIKA = {"Sun": 60.0, "Moon": 51.43, "Venus": 42.86, "Jupiter": 34.29, "Mercury": 25.71, "Mars": 17.14, "Saturn": 8.57}
DIG_STRONG_HOUSE = {"Mercury": 1, "Jupiter": 1, "Sun": 10, "Mars": 10, "Saturn": 7, "Moon": 4, "Venus": 4}
KENDRA, PANAPARA, APOKLIMA = (1, 4, 7, 10), (2, 5, 8, 11), (3, 6, 9, 12)


def deep_debilitation_longitude(planet):
    return (ctx.EXALT_SIGN[planet] * 30 + ctx.EXALT_DEG[planet] + 180) % 360


def _fold(d):
    d %= 360
    return 360 - d if d > 180 else d


def uccha_bala(planet, longitude):
    return round(_fold(longitude - deep_debilitation_longitude(planet)) / 3, 2)


def kendradi_bala(house_from_lagna):
    return 60.0 if house_from_lagna in KENDRA else 30.0 if house_from_lagna in PANAPARA else 15.0


def dig_bala(planet, longitude, lagna_longitude):
    strong = (lagna_longitude + 30 * (DIG_STRONG_HOUSE[planet] - 1)) % 360
    return round(60 - _fold(longitude - strong) / 3, 2)


def partial_shadbala(cx, positions, lagna_longitude):
    """{planet: {uccha, kendradi, naisargika, dig, sum_of_built_parts}} for Sun..Saturn. `positions` as given to Context."""
    out = {}
    for p in ctx.SEVEN:
        lon = positions[p]["lon"] % 360
        parts = {"uccha": uccha_bala(p, lon), "kendradi": kendradi_bala(ctx.count_from(cx.lagna, cx.sign[p])),
                 "naisargika": NAISARGIKA[p], "dig": dig_bala(p, lon, lagna_longitude)}
        parts["sum_of_built_parts"] = round(sum(parts.values()), 2)
        out[p] = parts
    return out
