"""Navamsa (D9) matching: a transparent checklist, not a classical score.

No classical text gives a numeric Navamsa matching score.  Published practice compares the D9 lagna and its lord, the D9 7th house and lord, Venus and Jupiter in D9,
and relates the Lagna lord of one chart to the 7th lord of the other.  This module turns those named checks into facts and an equal-weight tally.
The tally is this server's convention so the checks can be counted; it is not a traditional number.  Needs birth data (D9 needs degrees).
"""

from __future__ import annotations

from typing import Any, Optional

import mt_core as C
import mt_data as D
import mt_dosha as X
from mt_astro import Chart
from mt_core import MatchingError

DUSTHANA = (6, 8, 12)
KENDRA_TRINE = (1, 4, 5, 7, 9, 10)
MALEFIC_OCCUPANTS = ["Sun", "Mars", "Saturn", "Rahu", "Ketu"]
SRC = {"vaya": "cited (modern Navamsa-for-marriage guides)", "outlook": "cited (modern how-to-match guide)", "mel": "cited (compiled notes on mutual kendra/trine rules)"}


def navamsa_chart(ch: Chart) -> Chart:
    if ch.lagna_deg is None or any(ch.degrees.get(p) is None for p in ch.planets):
        raise MatchingError("Navamsa matching needs birth data: a Navamsa sign cannot be found without degrees inside the sign (a manual sign-only chart has none)")
    planets = {p: X.navamsa_sign(s, ch.degrees[p]) for p, s in ch.planets.items()}
    return Chart(X.navamsa_sign(ch.lagna, ch.lagna_deg), planets, {}, None, {}, "navamsa (D9)")


def _chk(cid: str, text: str, tier: str, met: bool, **detail: Any) -> dict[str, Any]:
    return {"id": cid, "check": text, "tier": tier, "met": bool(met), **detail}


def person_view(d1: Chart) -> dict[str, Any]:
    d9 = navamsa_chart(d1)
    lag_lord = D.SIGN_LORD[d9.lagna]
    s7 = (d9.lagna + 6) % 12
    l7 = D.SIGN_LORD[s7]
    d1_l7 = D.SIGN_LORD[(d1.lagna + 6) % 12]

    def h9(p: str) -> int:
        return d9.house_from(d9.planets[p], d9.lagna)

    occupants = [p for p, s in d9.planets.items() if s == s7]
    mal_occ = [p for p in occupants if p in MALEFIC_OCCUPANTS]
    facts = {"d9_lagna": D.SIGNS[d9.lagna], "d9_lagna_lord": lag_lord, "d9_lagna_lord_house": h9(lag_lord), "d9_seventh_sign": D.SIGNS[s7], "d9_seventh_lord": l7,
             "d9_seventh_lord_sign": D.SIGNS[d9.planets[l7]], "d9_seventh_lord_house": h9(l7), "d9_seventh_lord_dignity_in_d9": X.dignity(l7, d9.planets[l7]),
             "d9_seventh_occupants": occupants, "venus_d9": {"sign": D.SIGNS[d9.planets["Venus"]], "house": h9("Venus"), "dignity": X.dignity("Venus", d9.planets["Venus"])},
             "jupiter_d9": {"sign": D.SIGNS[d9.planets["Jupiter"]], "house": h9("Jupiter"), "dignity": X.dignity("Jupiter", d9.planets["Jupiter"])},
             "vargottama": [p for p in ["Moon", "Venus", "Jupiter", "Mars", "Sun", "Mercury", "Saturn"] if d1.planets[p] == d9.planets[p]] + (["Lagna"] if d1.lagna == d9.lagna else [])}
    checks = [
        _chk("P1", "Lord of the D9 lagna is not in the 6th, 8th or 12th from the D9 lagna.", SRC["vaya"], h9(lag_lord) not in DUSTHANA, house=h9(lag_lord)),
        _chk("P2", "Lord of the D9 7th is not debilitated in D9 or in D1.", SRC["vaya"] + "; the combust condition in the same sources is not checked",
             X.dignity(l7, d9.planets[l7]) != "debilitated" and X.dignity(l7, d1.planets[l7]) != "debilitated", d9_dignity=X.dignity(l7, d9.planets[l7]),
             d1_dignity=X.dignity(l7, d1.planets[l7])),
        _chk("P3", "Venus in D9 is not in the 6th, 8th or 12th from the D9 lagna.", SRC["vaya"], h9("Venus") not in DUSTHANA, house=h9("Venus")),
        _chk("P4", "Venus in D9 is not in a sign of Mars or Saturn.", SRC["vaya"], d9.planets["Venus"] not in (0, 7, 9, 10), sign=D.SIGNS[d9.planets["Venus"]]),
        _chk("P5", "Jupiter in D9 is not in the 6th, 8th or 12th from the D9 lagna.", SRC["outlook"], h9("Jupiter") not in DUSTHANA, house=h9("Jupiter")),
        _chk("P6", "No Sun, Mars, Saturn, Rahu or Ketu occupies the D9 7th house.", SRC["vaya"], not mal_occ, malefic_occupants=mal_occ),
    ]
    return {"d9": d9, "d1_seventh_lord": d1_l7, "facts": facts, "checks": checks}


def _kt(a_sign: int, b_sign: int) -> tuple[bool, int]:
    d = C.count_rasis(a_sign, b_sign)
    return d in KENDRA_TRINE, d


def cross_checks(a1: Chart, b1: Chart, av: dict[str, Any], bv: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    # bride chart = a1, groom chart = b1
    pairs = [("C1", "bride's Lagna lord and the groom's 7th lord", a1, b1), ("C2", "groom's Lagna lord and the bride's 7th lord", b1, a1)]
    for cid, text, x, y in pairs:
        x_lord = D.SIGN_LORD[x.lagna]
        y_l7 = D.SIGN_LORD[(y.lagna + 6) % 12]
        ok, d = _kt(x.planets[x_lord], y.planets[y_l7])
        out.append(_chk(cid, f"D1: {text} stand in mutual kendras or trines (signs 1, 4, 5, 7, 9 or 10 apart).", SRC["mel"], ok,
                        lord_a=x_lord, sign_a=D.SIGNS[x.planets[x_lord]], lord_b=y_l7, sign_b=D.SIGNS[y.planets[y_l7]], sign_distance=d))
    pairs = [("C3", "owner of the sign holding the bride's Lagna lord and owner of the sign holding the groom's 7th lord", a1, b1),
             ("C4", "owner of the sign holding the groom's Lagna lord and owner of the sign holding the bride's 7th lord", b1, a1)]
    for cid, text, x, y in pairs:
        x_owner = D.SIGN_LORD[x.planets[D.SIGN_LORD[x.lagna]]]
        y_owner = D.SIGN_LORD[y.planets[D.SIGN_LORD[(y.lagna + 6) % 12]]]
        ok, d = _kt(x.planets[x_owner], y.planets[y_owner])
        out.append(_chk(cid, f"D1: {text} stand in mutual kendras or trines (this server's reading of the source's 'compare the owners').", SRC["mel"], ok,
                        owner_a=x_owner, owner_b=y_owner, sign_distance=d))
    l7a, l7b = D.SIGN_LORD[(a1.lagna + 6) % 12], D.SIGN_LORD[(b1.lagna + 6) % 12]
    out.append(_chk("C5", "D1: the two 7th-house lords are the same or friendly (Graha Maitri 4 or 5).", SRC["outlook"], C.lords_friendly(l7a, l7b), lords=[l7a, l7b],
                    graha_maitri_points=C.maitri_points(l7a, l7b)))
    d7a, d7b = av["facts"]["d9_seventh_lord"], bv["facts"]["d9_seventh_lord"]
    out.append(_chk("C6", "D9: the two 7th-house lords are the same or friendly (Graha Maitri 4 or 5).", SRC["outlook"], C.lords_friendly(d7a, d7b), lords=[d7a, d7b],
                    graha_maitri_points=C.maitri_points(d7a, d7b)))
    return out


def navamsa_matching(bride: Optional[Chart], groom: Optional[Chart]) -> dict[str, Any]:
    if bride is None or groom is None:
        raise MatchingError("Navamsa matching needs birth data (a chart with degrees) for both people")
    bv, gv = person_view(bride), person_view(groom)
    cross = cross_checks(bride, groom, bv, gv)
    all_checks = bv["checks"] + gv["checks"] + cross
    met = sum(c["met"] for c in all_checks)
    strip = lambda v: {"facts": v["facts"], "checks": v["checks"], "checks_met": sum(c["met"] for c in v["checks"]), "of": len(v["checks"])}  # noqa: E731
    return {"bride_d9": strip(bv), "groom_d9": strip(gv), "cross_chart": {"checks": cross, "checks_met": sum(c["met"] for c in cross), "of": len(cross)},
            "tally": {"checks_met": met, "of": len(all_checks), "percent": round(100.0 * met / len(all_checks), 1),
                      "convention": "Equal-weight count of the named checks. This is the server's own tally so the checks can be summarised; no classical Navamsa matching score exists."},
            "note": ("Practitioners weigh the D9 lagna lord, the 7th house and lord, Venus and Jupiter together with the D1 chart and dasha, and offset single difficult placements elsewhere in the chart. "
                     "A check that is not met is a placement to look at, not a finding about the marriage.")}
