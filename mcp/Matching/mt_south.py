"""Dashakoota (the ten South Indian poruthams): pass / fail per porutham from the two Moon positions.

Rules follow the common Tamil / Prokerala-style statements (see RESEARCH.md); thresholds that differ between sources are options.
The output lists which poruthams agree.  It does not say whether a marriage should go ahead.
"""

from __future__ import annotations

from typing import Any

import mt_core as C
import mt_data as D

CRITICAL = ("Rajju", "Vedha")


def _row(name: str, status: str, rule: str, **detail: Any) -> dict[str, Any]:
    return {"porutham": name, "status": status, "agrees": status in ("agrees", "agrees_by_exception"), "critical": name in CRITICAL, "rule": rule, **detail}


def dina(bride: C.Moon, groom: C.Moon, extra_counts: bool = False) -> dict[str, Any]:
    c = C.count_stars(bride.nak, groom.nak)
    good = D.DINA_GOOD_COUNTS + (D.DINA_EXTRA_COUNTS if extra_counts else [])
    return _row("Dina", "agrees" if c in good else "fails", "Count from the bride's star to the groom's (inclusive); 2, 4, 6, 8, 9, 11, 13, 15, 18, 20, 24, 26 agree.",
                count=c, good_counts=sorted(good))


def gana(bride: C.Moon, groom: C.Moon) -> dict[str, Any]:
    bg, gg = C.gana_of(bride.nak), C.gana_of(groom.nak)
    ok = bg == gg or {bg, gg} == {"Deva", "Manushya"}
    return _row("Gana", "agrees" if ok else "fails", "Same gana, or Deva with Manushya, agrees; any pairing with a mismatched Rakshasa does not.", bride_gana=bg, groom_gana=gg)


def mahendra(bride: C.Moon, groom: C.Moon) -> dict[str, Any]:
    c = C.count_stars(bride.nak, groom.nak)
    return _row("Mahendra", "agrees" if c in D.MAHENDRA_COUNTS else "fails", "Groom's star is the 4th, 7th, 10th, 13th, 16th, 19th, 22nd or 25th from the bride's.", count=c)


def stree_deergha(bride: C.Moon, groom: C.Moon, threshold: int = 13) -> dict[str, Any]:
    c = C.count_stars(bride.nak, groom.nak)
    return _row("Stree Deergha", "agrees" if c > threshold else "fails", f"Count from the bride's star to the groom's should be more than {threshold} (sources use 7, 13 or 15).",
                count=c, threshold=threshold)


def yoni(bride: C.Moon, groom: C.Moon) -> dict[str, Any]:
    ba, ga = D.YONI_ANIMALS[D.YONI_OF[bride.nak][0]], D.YONI_ANIMALS[D.YONI_OF[groom.nak][0]]
    enemy = (ba, ga) in D.YONI_ENEMY_PAIRS or (ga, ba) in D.YONI_ENEMY_PAIRS
    return _row("Yoni", "fails" if enemy else "agrees", "Fails only when the two animals are sworn enemies.", bride_yoni=ba, groom_yoni=ga)


def rasi(bride: C.Moon, groom: C.Moon, allow_exception: bool = True) -> dict[str, Any]:
    c = C.count_rasis(bride.rasi, groom.rasi)
    if c > 6:
        status = "agrees"
    elif allow_exception and c != 6 and C.lords_friendly(bride.lord, groom.lord):
        status = "agrees_by_exception"
    else:
        status = "fails"
    return _row("Rasi", status, "Groom's Moon sign should be the 7th or later from the bride's; a count below 6 is accepted by some authors when the sign lords are friendly; the 6th never.",
                count=c, lords_friendly=C.lords_friendly(bride.lord, groom.lord))


def rasyadhipati(bride: C.Moon, groom: C.Moon, neutral_agrees: bool = False) -> dict[str, Any]:
    p = C.maitri_points(bride.lord, groom.lord)
    status = "agrees" if p >= 4 else ("agrees_by_exception" if (p == 3 and neutral_agrees) else "fails")
    return _row("Rasyadhipati", status, "Sign lords the same or friendly (Graha Maitri 4 or 5); mutually neutral (3) agrees only if the option is set.",
                bride_lord=bride.lord, groom_lord=groom.lord, graha_maitri_points=p)


def vasya(bride: C.Moon, groom: C.Moon) -> dict[str, Any]:
    ok = groom.rasi in D.VASYA_SOUTH[bride.rasi]
    return _row("Vasya", "agrees" if ok else "fails", "Groom's Moon sign must be one the bride's sign holds in the Tamil vasya table.",
                bride_sign=bride.sign_name, groom_sign=groom.sign_name, bride_vasya_signs=[D.SIGNS[i] for i in D.VASYA_SOUTH[bride.rasi]])


def rajju(bride: C.Moon, groom: C.Moon) -> dict[str, Any]:
    br, gr = C.rajju_of(bride.nak), C.rajju_of(groom.nak)
    note = None
    if br == gr:
        bd, gd = D.RAJJU_DIRECTION[br][bride.nak], D.RAJJU_DIRECTION[gr][groom.nak]
        note = f"same rajju ({bd} and {gd}); strict reading fails any same-rajju pair"
    return _row("Rajju", "fails" if br == gr else "agrees", "The two stars must fall in different rajju (foot, waist, stomach, neck, head).", bride_rajju=br, groom_rajju=gr, note=note)


def vedha(bride: C.Moon, groom: C.Moon) -> dict[str, Any]:
    pair = tuple(sorted((bride.nak, groom.nak)))
    bad = pair in {tuple(sorted(p)) for p in D.VEDHA_PAIRS}
    return _row("Vedha", "fails" if bad else "agrees", "The two stars must not be a vedha (mutual obstruction) pair.", pair=[D.NAKSHATRAS[i - 1] for i in pair] if bad else None)


def dashakoota(bride: C.Moon, groom: C.Moon, *, dina_extra_counts: bool = False, stree_deergha_threshold: int = 13, rasi_exception: bool = True,
               neutral_lords_agree: bool = False) -> dict[str, Any]:
    rows = [dina(bride, groom, dina_extra_counts), gana(bride, groom), mahendra(bride, groom), stree_deergha(bride, groom, stree_deergha_threshold), yoni(bride, groom),
            rasi(bride, groom, rasi_exception), rasyadhipati(bride, groom, neutral_lords_agree), vasya(bride, groom), rajju(bride, groom), vedha(bride, groom)]
    n = sum(r["agrees"] for r in rows)
    by = {r["porutham"]: r["agrees"] for r in rows}
    return {"poruthams": rows, "agreeing_count": n, "of": 10, "failed": [r["porutham"] for r in rows if not r["agrees"]],
            "critical_poruthams_clear": {"Rajju": by["Rajju"], "Vedha": by["Vedha"]},
            "one_common_rule_of_thumb": {"text": "At least 6 or 7 of 10 agree, including Dina, Gana, Yoni, Rasi and Rajju.",
                                         "five_key_poruthams_agree": all(by[k] for k in ("Dina", "Gana", "Yoni", "Rasi", "Rajju")),
                                         "count_at_least_6": n >= 6, "note": "One widely quoted rule among several; shown as a fact about the rule, not a verdict."},
            "options_used": {"dina_extra_counts": dina_extra_counts, "stree_deergha_threshold": stree_deergha_threshold, "rasi_exception": rasi_exception,
                             "neutral_lords_agree": neutral_lords_agree}}
