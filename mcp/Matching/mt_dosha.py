"""Chart-based matching facts: Mangal (Kuja) dosha with cancellation rules, the 7th house and its karakas, and a pair comparison.

Facts and named rules only.  A cancellation rule that 'applies' means its stated condition is met in the chart, not that the dosha is gone for certain:
sources differ on which rules count, so every rule carries a tier and the caller decides.
"""

from __future__ import annotations

from typing import Any, Optional

import mt_data as D
from mt_astro import Chart
from mt_core import MatchingError

MALEFICS = ["Sun", "Mars", "Saturn", "Rahu", "Ketu"]
MOVABLE = [0, 3, 6, 9]


def dignity(planet: str, sign: int) -> str:
    if planet in D.EXALT:
        if D.EXALT[planet] == sign:
            return "exalted"
        if D.DEBIL[planet] == sign:
            return "debilitated"
        if sign in D.OWN[planet]:
            return "own sign"
        lord = D.SIGN_LORD[sign]
        rel = "same" if lord == planet else next((r for r in ("friend", "neutral", "enemy") if lord in D.FRIENDS[planet][r]), "neutral")
        return {"same": "own sign", "friend": "friend's sign", "neutral": "neutral sign", "enemy": "enemy's sign"}[rel]
    return "n/a"


def navamsa_sign(sign: int, deg: float) -> int:
    idx = int(deg // (30.0 / 9.0))
    start = {0: sign, 1: (sign + 8) % 12, 2: (sign + 4) % 12}[sign % 3]  # movable from itself, fixed from 9th, dual from 5th
    return (start + idx) % 12


def aspects_sign(planet: str, planet_sign: int, target_sign: int) -> bool:
    return any((planet_sign + k - 1) % 12 == target_sign for k in D.ASPECTS.get(planet, [7]))


def _need_chart(chart: Optional[Chart], what: str) -> Chart:
    if chart is None:
        raise MatchingError(f"{what} needs a chart: give birth data, or manual_lagna + manual_planets alongside the Moon nakshatra")
    for p in ("Mars", "Venus", "Jupiter"):
        if p not in chart.planets:
            raise MatchingError(f"{what} needs {p} in manual_planets")
    return chart


def _cancellations(ch: Chart, house: int, mars_sign: int) -> list[dict[str, Any]]:
    jup = ch.planets.get("Jupiter")
    mer = ch.planets.get("Mercury")

    def r(rid: str, text: str, tier: str, applies: bool) -> dict[str, Any]:
        return {"id": rid, "applies": bool(applies), "rule": text, "tier": tier}

    return [
        r("M1", "Mars is in its own sign (Aries, Scorpio) or exalted (Capricorn).", "widely cited", mars_sign in (0, 7, 9)),
        r("M2", "Mars is in a sign exempted for this house: 2nd Gemini/Virgo; 4th Aries/Scorpio/Taurus/Libra; 7th Cancer/Capricorn; 8th Sagittarius/Pisces/Cancer/Capricorn; 12th Taurus/Libra/Gemini/Virgo.",
          "cited (Kuja dosha mitigation verses)", mars_sign in D.KUJA_SIGN_EXCEPTIONS.get(house, [])),
        r("M3", "Mars is in a movable sign (Aries, Cancer, Libra, Capricorn).", "cited by some (Jataka Parijata reading)", mars_sign in MOVABLE),
        r("M4", "Jupiter is in the same sign as Mars.", "widely cited", jup is not None and jup == mars_sign),
        r("M5", "Jupiter aspects Mars's sign (5th, 7th or 9th from Jupiter).", "widely cited", jup is not None and jup != mars_sign and aspects_sign("Jupiter", jup, mars_sign)),
        r("M6", "Mercury is in Mars's sign or aspects it.", "cited by some (Jataka Parijata)", mer is not None and (mer == mars_sign or aspects_sign("Mercury", mer, mars_sign))),
        r("M7", "Lagna is Leo or Cancer (signs of the Sun and Moon).", "cited by some (verse quoted in Kuja dosha texts)", ch.lagna in (3, 4)),
        r("M8", "Mars is the 7th lord placed in the 8th (Taurus or Libra Lagna).", "cited by one practitioner source", ch.lagna in (1, 6) and ch.house_from(mars_sign, ch.lagna) == 8),
    ]


def mangal_dosha(chart: Optional[Chart], houses: str = "standard", references: str = "lagna_moon_venus") -> dict[str, Any]:
    """Kuja dosha of one chart.  houses: 'standard' (1,2,4,7,8,12) or 'without_second'.  references: 'lagna_moon_venus' | 'lagna_moon' | 'lagna'."""
    ch = _need_chart(chart, "Mangal dosha")
    if houses not in D.KUJA_HOUSES:
        raise MatchingError(f"houses must be one of {list(D.KUJA_HOUSES)}")
    refs_all = {"lagna_moon_venus": ["Lagna", "Moon", "Venus"], "lagna_moon": ["Lagna", "Moon"], "lagna": ["Lagna"]}
    if references not in refs_all:
        raise MatchingError(f"references must be one of {list(refs_all)}")
    dosha_houses = D.KUJA_HOUSES[houses]
    mars = ch.planets["Mars"]
    rows, flagged = [], []
    for ref in refs_all[references]:
        ref_sign = ch.lagna if ref == "Lagna" else ch.planets[ref]
        h = ch.house_from(mars, ref_sign)
        hit = h in dosha_houses
        row: dict[str, Any] = {"reference": ref, "reference_sign": D.SIGNS[ref_sign], "mars_house_from_reference": h, "dosha": hit}
        if hit:
            flagged.append(ref)
            rules = _cancellations(ch, h, mars)
            row["cancellation_rules"] = rules
            row["rules_applying"] = [x["id"] for x in rules if x["applies"]]
        rows.append(row)
    any_hit = bool(flagged)
    all_rules = sorted({rid for row in rows if row["dosha"] for rid in row["rules_applying"]})
    widely = sorted({x["id"] for row in rows if row["dosha"] for x in row["cancellation_rules"] if x["applies"] and x["tier"].startswith("widely")})
    return {"mars": {"sign": D.SIGNS[mars], "house_from_lagna": ch.house_from(mars, ch.lagna), "dignity": dignity("Mars", mars)},
            "houses_counted": dosha_houses, "references": rows, "references_with_dosha": flagged, "manglik_before_cancellation": any_hit,
            "cancellation_rules_applying": all_rules, "widely_cited_rules_applying": widely,
            "status": "no dosha house" if not any_hit else ("dosha with cancellation rule(s) applying" if all_rules else "dosha, no listed cancellation applies"),
            "note": "Sources differ on the reference points (Lagna only, Lagna+Moon, or +Venus), whether the 2nd house counts, and which cancellations count. The 'age 28' idea is folk tradition and is not applied."}


def mangal_pair(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    ma, mb = a["manglik_before_cancellation"], b["manglik_before_cancellation"]
    if ma and mb:
        txt = "Both charts have Mars in a dosha house. Many texts treat two such charts as balancing each other (mutual cancellation); others compare the strength of each."
    elif ma or mb:
        txt = "Only one chart has Mars in a dosha house. Classical advice commonly asks for a closer look at both charts (cancellation rules, strength of Mars, 7th house)."
    else:
        txt = "Neither chart has Mars in a dosha house under the selected rule."
    return {"both_manglik": ma and mb, "only_one_manglik": ma != mb, "neither": not (ma or mb), "statement_of_the_rule": txt,
            "references_a": a["references_with_dosha"], "references_b": b["references_with_dosha"],
            "cancellations_a": a["cancellation_rules_applying"], "cancellations_b": b["cancellation_rules_applying"]}


def seventh_house(chart: Optional[Chart]) -> dict[str, Any]:
    ch = _need_chart(chart, "7th-house analysis")
    s7 = (ch.lagna + 6) % 12
    lord = D.SIGN_LORD[s7]
    if lord not in ch.planets:
        raise MatchingError(f"7th-house analysis needs the 7th lord {lord} in manual_planets")
    lord_sign = ch.planets[lord]
    occupants = [p for p, s in ch.planets.items() if s == s7]
    aspecting = [p for p, s in ch.planets.items() if s != s7 and aspects_sign(p, s, s7)]

    def planet_row(p: str) -> dict[str, Any]:
        s = ch.planets[p]
        row = {"sign": D.SIGNS[s], "house_from_lagna": ch.house_from(s, ch.lagna), "dignity": dignity(p, s), "retrograde": ch.retro.get(p)}
        deg = ch.degrees.get(p)
        if deg is not None:
            row["navamsa_sign"] = D.SIGNS[navamsa_sign(s, deg)]
        return row

    out = {"seventh_sign": D.SIGNS[s7], "seventh_lord": lord, "seventh_lord_placement": planet_row(lord), "occupants": occupants,
           "aspected_by": aspecting, "venus": planet_row("Venus"), "jupiter": planet_row("Jupiter"),
           "malefics_in_marriage_houses_from_lagna": {p: ch.house_from(ch.planets[p], ch.lagna) for p in MALEFICS if p in ch.planets and ch.house_from(ch.planets[p], ch.lagna) in (1, 2, 4, 7, 8, 12)},
           "note": "Aspects are sign-based graha drishti (all planets 7th; Mars 4/8, Jupiter and the nodes 5/9, Saturn 3/10). Venus is the karaka of marriage for men and Jupiter for women in many texts. Facts only."}
    if ch.lagna_deg is not None:
        out["lagna_navamsa_sign"] = D.SIGNS[navamsa_sign(ch.lagna, ch.lagna_deg)]
    return out
