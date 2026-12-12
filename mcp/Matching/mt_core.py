"""Pure Ashtakoota (36-point Guna Milan) logic: Moon position -> eight koota scores, dosha flags and cancellation rules.

No ephemeris here: everything works from each person's Moon (nakshatra, pada, rasi, optionally the sidereal longitude).
Tables are directional (bride row, groom column) exactly as published; `ashtakoota(..., both_orientations)` in the engine shows the swap.
This module reports what the rules give.  It never says a couple should or should not marry.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import mt_data as D

NAK_SPAN = 360.0 / 27.0
PADA_SPAN = NAK_SPAN / 4.0
MAX_POINTS = {"Varna": 1, "Vashya": 2, "Tara": 3, "Yoni": 4, "Graha Maitri": 5, "Gana": 6, "Bhakoot": 7, "Nadi": 8}
TOTAL_MAX = sum(MAX_POINTS.values())  # 36


class MatchingError(ValueError):
    """Bad input (unknown nakshatra, pada out of range, inconsistent sign...)."""


@dataclass(frozen=True)
class Moon:
    nak: int            # 1..27
    pada: int           # 1..4
    rasi: int           # 0..11
    lon: Optional[float] = None  # sidereal longitude 0..360 when known
    label: str = ""

    @property
    def nak_name(self) -> str:
        return D.NAKSHATRAS[self.nak - 1]

    @property
    def sign_name(self) -> str:
        return D.SIGNS[self.rasi]

    @property
    def lord(self) -> str:
        return D.SIGN_LORD[self.rasi]

    def describe(self) -> dict[str, Any]:
        out = {"nakshatra": self.nak_name, "nakshatra_number": self.nak, "pada": self.pada, "moon_sign": self.sign_name,
               "moon_sign_lord": self.lord, "gana": gana_of(self.nak), "nadi": nadi_of(self.nak),
               "yoni": f"{D.YONI_ANIMALS[D.YONI_OF[self.nak][0]]} ({'male' if D.YONI_OF[self.nak][1] == 'M' else 'female'})",
               "varna": D.VARNA_NAMES[D.VARNA_OF_SIGN[self.rasi]]}
        if self.lon is not None:
            out["moon_longitude"] = round(self.lon, 5)
        return out


# ------------------------------------------------------------------ helpers
def rasi_from_nak_pada(nak: int, pada: int) -> int:
    check_nak_pada(nak, pada)
    return ((nak - 1) * 4 + (pada - 1)) // 9


def check_nak_pada(nak: int, pada: int) -> None:
    if not (1 <= int(nak) <= 27):
        raise MatchingError(f"nakshatra number must be 1..27, got {nak}")
    if not (1 <= int(pada) <= 4):
        raise MatchingError(f"pada must be 1..4, got {pada}")


def moon_from_longitude(lon: float, label: str = "") -> Moon:
    lon %= 360.0
    nak = int(lon // NAK_SPAN) + 1
    pada = int((lon - (nak - 1) * NAK_SPAN) // PADA_SPAN) + 1
    nak, pada = min(nak, 27), min(pada, 4)
    return Moon(nak, pada, int(lon // 30.0) % 12, lon, label)


def moon_from_nak_pada(nak: int, pada: int, label: str = "", rasi: Optional[int] = None) -> Moon:
    r = rasi_from_nak_pada(nak, pada)
    if rasi is not None and rasi != r:
        raise MatchingError(f"nakshatra {D.NAKSHATRAS[nak - 1]} pada {pada} lies in {D.SIGNS[r]}, not {D.SIGNS[rasi]}")
    return Moon(int(nak), int(pada), r, None, label)


def count_stars(frm: int, to: int) -> int:
    """Inclusive nakshatra count from `frm` to `to` (same star = 1), 1..27."""
    return (to - frm) % 27 + 1


def count_rasis(frm: int, to: int) -> int:
    return (to - frm) % 12 + 1


def _class_of(table: dict[str, list[int]], nak: int) -> str:
    for k, v in table.items():
        if nak in v:
            return k
    raise MatchingError(f"nakshatra {nak} not classified")


def gana_of(nak: int) -> str:
    return _class_of(D.GANA, nak)


def nadi_of(nak: int) -> str:
    return _class_of(D.NADI, nak)


def rajju_of(nak: int) -> str:
    return _class_of(D.RAJJU, nak)


# ------------------------------------------------------------------ planetary friendship
def view(a: str, b: str) -> str:
    """How planet `a` regards planet `b`: same / friend / neutral / enemy."""
    if a == b:
        return "same"
    for rel in ("friend", "neutral", "enemy"):
        if b in D.FRIENDS[a][rel]:
            return rel
    raise MatchingError(f"no friendship entry for {a}->{b}")


def maitri_points(a: str, b: str) -> float:
    """Graha Maitri points for sign lords a (bride) and b (groom)."""
    ra, rb = view(a, b), view(b, a)
    if ra == "same":
        return 5.0
    pair = sorted([ra, rb])
    return {("friend", "friend"): 5.0, ("friend", "neutral"): 4.0, ("neutral", "neutral"): 3.0, ("enemy", "friend"): 1.0,
            ("enemy", "neutral"): 0.5, ("enemy", "enemy"): 0.0}[tuple(pair)]


def lords_friendly(a: str, b: str) -> bool:
    """Convention used for the cancellation rules: same lord, mutual friends, or friend + neutral (Graha Maitri 4 or 5)."""
    return maitri_points(a, b) >= 4.0


# ------------------------------------------------------------------ the eight kootas
def varna(bride: Moon, groom: Moon) -> dict[str, Any]:
    b, g = D.VARNA_OF_SIGN[bride.rasi], D.VARNA_OF_SIGN[groom.rasi]
    pts = 1 if g <= b else 0  # groom's varna equal to or higher (lower rank number) than the bride's
    return {"koota": "Varna", "score": pts, "max": 1, "bride": D.VARNA_NAMES[b], "groom": D.VARNA_NAMES[g],
            "rule": "1 point when the groom's varna (from his Moon sign) is the same as or higher than the bride's; else 0."}


def vashya_group(m: Moon) -> dict[str, Any]:
    """Vashya group of a Moon; Sagittarius and Capricorn are split at 15 degrees (needs the longitude, else the pada decides)."""
    if m.rasi in D.VASHYA_OF_SIGN:
        return {"group": D.VASHYA_OF_SIGN[m.rasi], "ambiguous": False, "alt": None}
    first_half_group, second_half_group = (1, 0) if m.rasi == 8 else (0, 2)  # Sag: Manava / Chatushpada;  Cap: Chatushpada / Jalachara
    if m.lon is not None:
        return {"group": first_half_group if (m.lon % 30.0) < 15.0 else second_half_group, "ambiguous": False, "alt": None}
    start = (m.nak - 1) * NAK_SPAN + (m.pada - 1) * PADA_SPAN - m.rasi * 30.0  # degrees inside the sign
    end = start + PADA_SPAN
    if end <= 15.0 + 1e-9:
        return {"group": first_half_group, "ambiguous": False, "alt": None}
    if start >= 15.0 - 1e-9:
        return {"group": second_half_group, "ambiguous": False, "alt": None}
    return {"group": first_half_group, "ambiguous": True, "alt": second_half_group}  # this pada straddles the 15 degree line


def vashya(bride: Moon, groom: Moon, table: str = "common") -> dict[str, Any]:
    if table not in D.VASHYA_TABLES:
        raise MatchingError(f"vashya table must be one of {list(D.VASHYA_TABLES)}")
    t = D.VASHYA_TABLES[table]
    bg, gg = vashya_group(bride), vashya_group(groom)
    pts = t[bg["group"]][gg["group"]]
    out = {"koota": "Vashya", "score": pts, "max": 2, "bride_group": D.VASHYA_GROUPS[bg["group"]], "groom_group": D.VASHYA_GROUPS[gg["group"]],
           "table": table, "rule": "Moon-sign groups (Chatushpada, Manava, Jalachara, Vanachara, Keeta) looked up in a 5x5 table, 0 to 2."}
    if bg["ambiguous"] or gg["ambiguous"]:
        alts = []
        for bb in ([bg["group"]] + ([bg["alt"]] if bg["ambiguous"] else [])):
            for gg2 in ([gg["group"]] + ([gg["alt"]] if gg["ambiguous"] else [])):
                alts.append(t[bb][gg2])
        out["ambiguous"] = True
        out["possible_scores"] = sorted(set(alts))
        out["note"] = ("A Moon pada straddles the 15 degree line of Sagittarius/Capricorn, so the half-sign group is uncertain without the Moon's "
                       "longitude. Score shown uses the pada's start; give birth data or moon_longitude to settle it.")
    return out


def tara(bride: Moon, groom: Moon) -> dict[str, Any]:
    names = {1: "Janma", 2: "Sampat", 3: "Vipat", 4: "Kshema", 5: "Pratyari", 6: "Sadhaka", 7: "Vadha", 8: "Mitra", 0: "Parama Mitra"}
    c1, c2 = count_stars(bride.nak, groom.nak), count_stars(groom.nak, bride.nak)
    r1, r2 = c1 % 9, c2 % 9
    bad = {3, 5, 7}
    good_n = int(r1 not in bad) + int(r2 not in bad)
    return {"koota": "Tara", "score": 1.5 * good_n, "max": 3, "count_bride_to_groom": c1, "count_groom_to_bride": c2,
            "tara_bride_to_groom": names[r1], "tara_groom_to_bride": names[r2], "inauspicious": [names[r] for r in (r1, r2) if r in bad],
            "rule": "Count each way (inclusive) and take the remainder mod 9; 3 Vipat, 5 Pratyari and 7 Vadha are inauspicious. 1.5 per auspicious direction."}


def yoni(bride: Moon, groom: Moon) -> dict[str, Any]:
    (ba, bs), (ga, gs) = D.YONI_OF[bride.nak], D.YONI_OF[groom.nak]
    pts = D.YONI_MATRIX[ba][ga]
    label = {4: "same", 3: "friendly", 2: "neutral", 1: "inimical", 0: "sworn enemy"}[pts]
    return {"koota": "Yoni", "score": pts, "max": 4, "bride_yoni": D.YONI_ANIMALS[ba], "groom_yoni": D.YONI_ANIMALS[ga], "relation": label,
            "bride_sex": bs, "groom_sex": gs,
            "rule": "14x14 animal table: 4 same, 3 friendly, 2 neutral, 1 inimical, 0 sworn enemy (Horse-Buffalo, Elephant-Lion, Sheep-Monkey, Serpent-Mongoose, Dog-Deer, Cat-Rat, Cow-Tiger)."}


def graha_maitri(bride: Moon, groom: Moon) -> dict[str, Any]:
    a, b = bride.lord, groom.lord
    return {"koota": "Graha Maitri", "score": maitri_points(a, b), "max": 5, "bride_lord": a, "groom_lord": b,
            "bride_regards_groom_lord": view(a, b), "groom_regards_bride_lord": view(b, a),
            "rule": "Moon-sign lords: same or mutual friends 5, friend+neutral 4, both neutral 3, friend+enemy 1, neutral+enemy 0.5, mutual enemies 0."}


def gana(bride: Moon, groom: Moon, table: str = "classical") -> dict[str, Any]:
    if table not in D.GANA_TABLES:
        raise MatchingError(f"gana table must be one of {list(D.GANA_TABLES)}")
    bg, gg = gana_of(bride.nak), gana_of(groom.nak)
    pts = D.GANA_TABLES[table][D.GANA_ORDER.index(bg)][D.GANA_ORDER.index(gg)]
    return {"koota": "Gana", "score": pts, "max": 6, "bride_gana": bg, "groom_gana": gg, "table": table,
            "rule": "Deva / Manushya / Rakshasa of the birth star; same gana 6. Cross pairs vary by table (classical = bride row, groom column)."}


def bhakoot(bride: Moon, groom: Moon) -> dict[str, Any]:
    d = count_rasis(bride.rasi, groom.rasi)
    d_back = count_rasis(groom.rasi, bride.rasi)
    pair = f"{min(d, d_back)}/{max(d, d_back)}" if d != 1 else "1/1"
    if d in (1, 7, 3, 11, 4, 10):
        pts, kind = 7, {1: "same sign", 7: "7/7 (opposite signs)", 3: "3/11", 11: "3/11", 4: "4/10", 10: "4/10"}[d]
    else:
        pts, kind = 0, {2: "2/12", 12: "2/12", 5: "5/9", 9: "5/9", 6: "6/8", 8: "6/8"}[d]
    return {"koota": "Bhakoot", "score": pts, "max": 7, "bride_sign": bride.sign_name, "groom_sign": groom.sign_name, "count_bride_to_groom": d,
            "count_groom_to_bride": d_back, "relation": kind, "dosha": pts == 0,
            "rule": "Moon-sign distance: 1/1, 1/7, 3/11, 4/10 give 7; 2/12, 5/9 and 6/8 give 0 (Bhakoot dosha)."}


def nadi(bride: Moon, groom: Moon) -> dict[str, Any]:
    bn, gn = nadi_of(bride.nak), nadi_of(groom.nak)
    pts = 0 if bn == gn else 8
    return {"koota": "Nadi", "score": pts, "max": 8, "bride_nadi": bn, "groom_nadi": gn, "dosha": pts == 0,
            "rule": "Aadi / Madhya / Antya by birth star. Different nadis 8; the same nadi 0 (Nadi dosha)."}


# ------------------------------------------------------------------ dosha cancellations
def _rule(rid: str, text: str, tier: str, applies: bool) -> dict[str, Any]:
    return {"id": rid, "applies": applies, "rule": text, "tier": tier}


def nadi_cancellations(bride: Moon, groom: Moon) -> list[dict[str, Any]]:
    same_rasi, same_nak = bride.rasi == groom.rasi, bride.nak == groom.nak
    return [
        _rule("N1", "Same Moon sign but different nakshatras.", "widely cited (Jyotirnibandha, Muhurta Chintamani)", same_rasi and not same_nak),
        _rule("N2", "Same nakshatra but different Moon signs.", "widely cited", same_nak and not same_rasi),
        _rule("N3", "Same nakshatra and sign but different padas.", "cited by many modern authors; some classical sources forbid same-pada pairs (padavedha)",
              same_nak and same_rasi and bride.pada != groom.pada),
        _rule("N4", "Moon-sign lords are the same or friendly (Graha Maitri 4 or 5).", "cited (Vasishtha Samhita, as quoted by modern authors)",
              lords_friendly(bride.lord, groom.lord)),
    ]


def bhakoot_cancellations(bride: Moon, groom: Moon) -> list[dict[str, Any]]:
    same_lord = bride.lord == groom.lord
    return [
        _rule("B1", "Both Moon signs have the same lord (e.g. Taurus/Libra, Aries/Scorpio).", "widely cited", same_lord),
        _rule("B2", "The two sign lords are friends (Graha Maitri 4 or 5).", "widely cited; some authors restrict 6/8 to mutual friends", lords_friendly(bride.lord, groom.lord)),
    ]


def gana_cancellations(bride: Moon, groom: Moon, scores: dict[str, float]) -> list[dict[str, Any]]:
    same_rasi, same_nak = bride.rasi == groom.rasi, bride.nak == groom.nak
    return [
        _rule("G1", "Moon-sign lords are friendly (Graha Maitri 4 or 5).", "widely cited", lords_friendly(bride.lord, groom.lord)),
        _rule("G2", "Same Moon sign with different nakshatras, or same nakshatra with different signs.", "cited (Jyotirnibandha)", same_rasi != same_nak),
        _rule("G3", "Bhakoot is 7, Yoni is 3 or more and Graha Maitri is 4 or more.", "cited by some modern authors; thresholds here are this server's reading",
              scores["Bhakoot"] == 7 and scores["Yoni"] >= 3 and scores["Graha Maitri"] >= 4),
    ]


# ------------------------------------------------------------------ the whole 36-point table
def ashtakoota(bride: Moon, groom: Moon, vashya_table: str = "common", gana_table: str = "classical") -> dict[str, Any]:
    parts = [varna(bride, groom), vashya(bride, groom, vashya_table), tara(bride, groom), yoni(bride, groom), graha_maitri(bride, groom),
             gana(bride, groom, gana_table), bhakoot(bride, groom), nadi(bride, groom)]
    scores = {p["koota"]: p["score"] for p in parts}
    raw = sum(scores.values())

    doshas: dict[str, Any] = {}
    restored = 0.0
    if parts[7]["dosha"]:
        rules = nadi_cancellations(bride, groom)
        doshas["nadi"] = {"present": True, "cancellation_rules": rules, "any_rule_applies": any(r["applies"] for r in rules)}
        restored += 8 if doshas["nadi"]["any_rule_applies"] else 0
    else:
        doshas["nadi"] = {"present": False}
    if parts[6]["dosha"]:
        rules = bhakoot_cancellations(bride, groom)
        doshas["bhakoot"] = {"present": True, "type": parts[6]["relation"], "cancellation_rules": rules, "any_rule_applies": any(r["applies"] for r in rules)}
        restored += 7 if doshas["bhakoot"]["any_rule_applies"] else 0
    else:
        doshas["bhakoot"] = {"present": False}
    if scores["Gana"] <= 1:
        rules = gana_cancellations(bride, groom, scores)
        doshas["gana"] = {"present": True, "bride_gana": parts[5]["bride_gana"], "groom_gana": parts[5]["groom_gana"], "cancellation_rules": rules,
                          "any_rule_applies": any(r["applies"] for r in rules)}
        restored += (6 - scores["Gana"]) if doshas["gana"]["any_rule_applies"] else 0
    else:
        doshas["gana"] = {"present": False}
    return {"kootas": parts, "total": raw, "max": TOTAL_MAX, "doshas": doshas,
            "total_if_applicable_cancellations_restore_full_points": raw + restored,
            "tables_used": {"vashya": vashya_table, "gana": gana_table}}
