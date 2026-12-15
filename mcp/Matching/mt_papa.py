"""Papasamya (malefic balance) between two charts.

Counts Mars, Saturn, Sun and Rahu (optionally Ketu) standing in the houses 1, 2, 4, 7, 8, 12 counted from the Lagna, the Moon and Venus, then compares the two totals.
No classical text gives a papa point table, and published schemes use different weights, so the weights are NAMED SCHEMES taken from named sources and the
output always shows the totals under every scheme.  Nothing here says a match is good or bad.
"""

from __future__ import annotations

from typing import Any, Optional

import mt_data as D
from mt_astro import Chart
from mt_core import MatchingError

SCHEMES: dict[str, dict[str, Any]] = {
    "equal": {"weights": {"Lagna": 1.0, "Moon": 1.0, "Venus": 1.0},
              "source": "Equal-point (1-1-1) method used by a published horoscope-matching software report; every afflicting planet counts 1 from each reference."},
    "weighted_reference": {"weights": {"Lagna": 1.0, "Moon": 0.5, "Venus": 0.25},
                           "source": "RoxyAPI's published Papasamyam convention: Lagna 1, Moon 0.5, Venus 0.25 per affliction (its own article says schools disagree)."},
}
DEFAULT_PLANETS = ["Mars", "Saturn", "Sun", "Rahu"]
REFERENCES = ["Lagna", "Moon", "Venus"]


def _mars_exception(ch: Chart) -> bool:
    """Mars as lord of the 7th placed in the 8th (Taurus or Libra Lagna): one practitioner source says no Mars dosha is attributed."""
    return ch.lagna in (1, 6) and ch.house_from(ch.planets["Mars"], ch.lagna) == 8


def papa_points(chart: Optional[Chart], scheme: str = "weighted_reference", include_ketu: bool = False, houses: str = "standard",
                apply_exceptions: bool = False) -> dict[str, Any]:
    if chart is None:
        raise MatchingError("Papasamya needs a chart: give birth data, or manual_lagna + manual_planets alongside the Moon nakshatra")
    if scheme not in SCHEMES:
        raise MatchingError(f"scheme must be one of {list(SCHEMES)}")
    if houses not in D.KUJA_HOUSES:
        raise MatchingError(f"houses must be one of {list(D.KUJA_HOUSES)}")
    planets = DEFAULT_PLANETS + (["Ketu"] if include_ketu else [])
    need = ["Venus"] + [p for p in planets if p != "Rahu"]
    miss = [p for p in need if p not in chart.planets]
    if "Rahu" in planets and "Rahu" not in chart.planets:
        miss.append("Rahu")
    if miss:
        raise MatchingError(f"Papasamya needs {sorted(set(miss))} in manual_planets (Rahu may be given alone; Ketu follows it)")
    weights = SCHEMES[scheme]["weights"]
    dosha_houses = D.KUJA_HOUSES[houses]
    exception = _mars_exception(chart) if "Mars" in chart.planets else False
    rows, total = [], 0.0
    for ref in REFERENCES:
        ref_sign = chart.lagna if ref == "Lagna" else chart.planets[ref]
        aff = []
        for p in planets:
            h = chart.house_from(chart.planets[p], ref_sign)
            if h in dosha_houses:
                if p == "Mars" and exception and apply_exceptions:
                    continue
                aff.append({"graha": p, "house": h})
        pts = weights[ref] * len(aff)
        total += pts
        rows.append({"reference": ref, "weight": weights[ref], "afflictions": aff, "points": pts})
    return {"scheme": scheme, "total": total, "by_reference": rows, "planets_counted": planets, "houses_counted": dosha_houses,
            "mars_seventh_lord_in_eighth_exception_present": exception, "exception_applied": bool(exception and apply_exceptions)}


def compare(bride: Optional[Chart], groom: Optional[Chart], scheme: str = "weighted_reference", include_ketu: bool = False, houses: str = "standard",
            apply_exceptions: bool = False, rule: str = "bride_not_heavier", tolerance: float = 0.0) -> dict[str, Any]:
    """rule: 'bride_not_heavier' (bride's total no more than the groom's) or 'equal_within' (totals differ by no more than `tolerance`)."""
    if rule not in ("bride_not_heavier", "equal_within"):
        raise MatchingError("rule must be 'bride_not_heavier' or 'equal_within'")
    if tolerance < 0:
        raise MatchingError("tolerance must be >= 0")
    b = papa_points(bride, scheme, include_ketu, houses, apply_exceptions)
    g = papa_points(groom, scheme, include_ketu, houses, apply_exceptions)
    other = {}
    for s in SCHEMES:
        if s != scheme:
            other[s] = {"bride_total": papa_points(bride, s, include_ketu, houses, apply_exceptions)["total"],
                        "groom_total": papa_points(groom, s, include_ketu, houses, apply_exceptions)["total"]}
    diff = b["total"] - g["total"]
    met = diff <= 1e-9 if rule == "bride_not_heavier" else abs(diff) <= tolerance + 1e-9
    return {"scheme": scheme, "scheme_source": SCHEMES[scheme]["source"], "bride": b, "groom": g, "difference_bride_minus_groom": diff,
            "rule": rule, "tolerance": tolerance, "rule_condition_met": met,
            "rule_text": ("Bride's total is no more than the groom's (Roxy's reading of the doctrine)." if rule == "bride_not_heavier"
                          else f"The two totals differ by at most {tolerance} (the 'equally strong in both horoscopes' reading; no source gives a tolerance)."),
            "totals_under_the_other_scheme": other,
            "note": ("No classical text publishes a papa point table; schemes differ in weights, in whether Ketu counts and in the houses used. "
                     "'rule_condition_met' only says whether the chosen reading of the balance rule holds; it is not a verdict on the match.")}
