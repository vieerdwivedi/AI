"""Personal Vastu-Jyotish engine: birth profile, direction affinity, entrance/room/facing advice, 4th-house analysis, household merge, timing.

Everything here is a transparent rule synthesis of classical correspondences (BPHS sign directions, Dikpala planets, digbala, dignity, house lordship).
It is NOT a single classical algorithm and makes no predictions. Every contribution is returned with its reason so it can be audited.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import vastu_chart as CH
import vastu_data as D
import vastu_geometry as G
import vastu_knowledge as K
from vastu_geometry import VastuError

HOME_BASELINE = {"N": 2.0, "NE": 2.0, "E": 2.0, "W": 0.5, "NW": 0.0, "SE": -0.5, "S": -0.5, "SW": -1.5}
BASELINE_NOTE = ("Classical entrance baseline: N/NE/E favoured, W moderate, NW neutral, S/SE discouraged, SW most discouraged "
                 "(then refined by the 32-pada table).")

FOCUS_WEIGHTS = {
    "home": {"lagna_sign": 3, "lagna_lord": 2, "h4_sign": 2, "h4_lord": 1.5, "moon_sign": 3, "moon_lord": 1.5, "moon_nak_lord": 1, "strong": 1, "weak": -1, "digbala": 1},
    "work": {"lagna_sign": 1, "h10_sign": 3, "h10_lord": 2, "h11_lord": 1, "moon_sign": 0.5, "strong": 1, "weak": -1, "digbala": 1},
    "study": {"h5_sign": 2, "h5_lord": 2, "h4_sign": 1, "moon_sign": 1, "merc_strong": 1, "jup_strong": 1, "strong": 0.5, "weak": -0.5},
    "puja": {"h9_sign": 3, "h9_lord": 2, "h5_sign": 1, "jup_strong": 1, "moon_sign": 0.5, "strong": 0.5, "weak": -0.5},
}


# --------------------------------------------------------------------------------------------------------------------
# chart facts
# --------------------------------------------------------------------------------------------------------------------
def _ref(ch: CH.Chart) -> Tuple[float, str]:
    if ch.has_lagna:
        return ch.lon["Lagna"], "Lagna"
    return ch.lon["Moon"], "Moon (Chandra lagna, because no Lagna was supplied)"


def dignity(p: str, sign: int) -> str:
    if p not in D.EXALT_SIGN:
        return "n/a"
    if sign == D.EXALT_SIGN[p]:
        return "exalted"
    if sign == D.DEBIL_SIGN[p]:
        return "debilitated"
    if sign in D.OWN_SIGNS[p]:
        return "own sign"
    return "neutral"


def planet_table(ch: CH.Chart) -> Dict[str, Dict[str, Any]]:
    ref, _ = _ref(ch)
    sun = ch.lon["Sun"]
    rows: Dict[str, Dict[str, Any]] = {}
    for p in D.PLANETS:
        lon = ch.lon[p]
        sg = CH.sign_of(lon)
        nk, pada = CH.nakshatra_of(lon)
        house = CH.house_of(lon, ref)
        dg = dignity(p, sg)
        diff = abs((lon - sun + 180.0) % 360.0 - 180.0)
        comb = p in D.COMBUST_ORB and diff < D.COMBUST_ORB[p]
        strong = dg in ("exalted", "own sign") and not comb
        weak = (dg == "debilitated") or comb
        rows[p] = {"longitude": round(lon, 3), "position": CH.dms(lon), "sign": D.SIGNS[sg], "sign_index": sg, "house": house, "dignity": dg,
                   "retrograde": bool(ch.retro.get(p, False)), "combust": comb, "nakshatra": D.NAKSHATRAS[nk], "pada": pada, "strong": strong,
                   "weak": weak, "digbala": D.DIGBALA_HOUSE.get(p) == house, "dikpala_direction": D.PLANET_DIR[p]}
    return rows


def house_sign(ch: CH.Chart, h: int) -> int:
    ref, _ = _ref(ch)
    return (CH.sign_of(ref) + h - 1) % 12


def house_lord(ch: CH.Chart, h: int) -> str:
    return D.SIGN_LORDS[house_sign(ch, h)]


def birth_profile(ch: CH.Chart) -> Dict[str, Any]:
    pt = planet_table(ch)
    ref, ref_name = _ref(ch)
    mo_n, mo_p = CH.nakshatra_of(ch.lon["Moon"])
    msign = CH.sign_of(ch.lon["Moon"])
    out: Dict[str, Any] = {
        "name": ch.name, "source": ch.source, "ayanamsa": ch.ayanamsa, "utc": ch.utc, "house_reference": ref_name,
        "lagna": ({"sign": D.SIGNS[CH.sign_of(ch.lon["Lagna"])], "sanskrit": D.SIGNS_SA[CH.sign_of(ch.lon["Lagna"])], "position": CH.dms(ch.lon["Lagna"]),
                   "lord": D.SIGN_LORDS[CH.sign_of(ch.lon["Lagna"])], "sign_direction": D.SIGN_DIR[CH.sign_of(ch.lon["Lagna"])]} if ch.has_lagna else None),
        "moon": {"sign": D.SIGNS[msign], "sanskrit": D.SIGNS_SA[msign], "nakshatra": D.NAKSHATRAS[mo_n], "pada": mo_p, "nakshatra_lord": D.NAK_LORD[mo_n],
                 "sign_lord": D.SIGN_LORDS[msign], "sign_direction": D.SIGN_DIR[msign]},
        "planets": pt, "notes": ch.notes,
    }
    out["houses"] = {str(h): {"sign": D.SIGNS[house_sign(ch, h)], "lord": house_lord(ch, h), "occupants": [p for p in D.PLANETS if pt[p]["house"] == h]} for h in range(1, 13)}
    return out


# --------------------------------------------------------------------------------------------------------------------
# direction scoring
# --------------------------------------------------------------------------------------------------------------------
class _Scorer:
    def __init__(self) -> None:
        self.s = {d: 0.0 for d in D.DIRS8}
        self.why: Dict[str, List[Dict[str, Any]]] = {d: [] for d in D.DIRS8}

    def add(self, d: str, pts: float, reason: str, basis: str) -> None:
        if pts == 0:
            return
        self.s[d] += pts
        self.why[d].append({"points": pts, "reason": reason, "basis": basis})


def direction_scores(ch: CH.Chart, focus: str = "home") -> Dict[str, Any]:
    if focus not in FOCUS_WEIGHTS:
        raise VastuError(f"focus must be one of {list(FOCUS_WEIGHTS)}")
    w = FOCUS_WEIGHTS[focus]
    pt = planet_table(ch)
    ref, ref_name = _ref(ch)
    sc = _Scorer()
    msign = CH.sign_of(ch.lon["Moon"])
    mo_n, _ = CH.nakshatra_of(ch.lon["Moon"])

    def sign_dir(label: str, key: str, sign: int, basis: str = "BPHS sign direction") -> None:
        if key in w:
            sc.add(D.SIGN_DIR[sign], w[key], f"{label} {D.SIGNS[sign]} faces {D.SIGN_DIR[sign]}", basis)

    def lord_dir(label: str, key: str, planet: str) -> None:
        if key in w:
            sc.add(D.PLANET_DIR[planet], w[key], f"{label} {planet} is the Dikpala planet of {D.PLANET_DIR[planet]}", "Dikpala-planet pairing")

    if ch.has_lagna:
        sign_dir("Lagna", "lagna_sign", CH.sign_of(ch.lon["Lagna"]))
        if "lagna_lord" in w:
            lord_dir("Lagna lord", "lagna_lord", D.SIGN_LORDS[CH.sign_of(ch.lon["Lagna"])])
    sign_dir("Moon sign", "moon_sign", msign)
    lord_dir("Moon-sign lord", "moon_lord", D.SIGN_LORDS[msign])
    lord_dir("Moon-nakshatra lord", "moon_nak_lord", D.NAK_LORD[mo_n])
    for h, k_sign, k_lord in ((4, "h4_sign", "h4_lord"), (5, "h5_sign", None), (9, "h9_sign", None), (10, "h10_sign", "h10_lord"), (11, None, "h11_lord")):
        if k_sign:
            sign_dir(f"{h}th house sign", k_sign, house_sign(ch, h))
        lk = k_lord or (f"h{h}_lord" if f"h{h}_lord" in w else None)
        if lk and lk in w:
            lord_dir(f"{h}th lord", lk, house_lord(ch, h))
    for p in D.SEVEN:
        r = pt[p]
        d = D.PLANET_DIR[p]
        if r["strong"] and "strong" in w:
            sc.add(d, w["strong"], f"{p} is strong ({r['dignity']}, not combust): its direction {d} is supported", "dignity")
        if r["weak"] and "weak" in w:
            why = "combust" if r["combust"] else "debilitated"
            sc.add(d, w["weak"], f"{p} is {why}: its direction {d} needs care", "dignity")
        if r["digbala"] and "digbala" in w:
            sc.add(D.DIGBALA_DIR[p], w["digbala"], f"{p} has digbala in house {r['house']} (strong toward {D.DIGBALA_DIR[p]})", "BPHS digbala")
    if "merc_strong" in w and pt["Mercury"]["strong"]:
        sc.add("N", w["merc_strong"], "Mercury (learning) is strong: North supported", "dignity")
    if "jup_strong" in w and pt["Jupiter"]["strong"]:
        sc.add("NE", w["jup_strong"], "Jupiter (wisdom) is strong: North-East supported", "dignity")
    mx = max((abs(v) for v in sc.s.values()), default=0.0) or 1.0
    rows = []
    for d in D.DIRS8:
        rows.append({"direction": d, "name": D.DIR_NAME[d], "deity": D.DIKPALA[d]["deity"], "planet": D.DIKPALA[d]["planet"],
                     "raw_score": round(sc.s[d], 2), "normalized": round(sc.s[d] / mx * 3.0, 2), "contributions": sc.why[d]})
    rows.sort(key=lambda r: -r["raw_score"])
    top = [r["direction"] for r in rows if r["raw_score"] > 0][:3]
    low = [r["direction"] for r in rows if r["raw_score"] < 0]
    return {"focus": focus, "house_reference": ref_name, "ranking": rows, "supportive_directions": top, "caution_directions": low,
            "method": ("Additive, auditable heuristic: sign directions (BPHS), Dikpala planets, digbala, dignity and house lordship; "
                       "normalized to +-3 for combining with classical baselines. Not predictive.")}


def _norm_map(res: Dict[str, Any]) -> Dict[str, float]:
    return {r["direction"]: r["normalized"] for r in res["ranking"]}


def nearest_auspicious_padas(bearing: float, n: int = 3, max_gap: float = 70.0) -> List[Dict[str, Any]]:
    cands = []
    for g, (side, i) in enumerate(D.PADA_ORDER):
        name, effect, val = D.PADAS[side][i]
        if val != "A":
            continue
        centre = (315.0 + (g + 0.5) * G.PADA_ARC) % 360.0
        gap = abs((centre - bearing + 180.0) % 360.0 - 180.0)
        if gap <= max_gap:
            cands.append((gap, f"{side}{i + 1} {name} ({effect})"))
    cands.sort()
    return [{"pada": c[1], "degrees_from_direction": round(c[0], 1)} for c in cands[:n]]


def recommend_entrance(ch: CH.Chart) -> Dict[str, Any]:
    res = direction_scores(ch, "home")
    nm = _norm_map(res)
    rows = []
    for d in D.DIRS8:
        total = HOME_BASELINE[d] + nm[d]
        rows.append({"direction": d, "name": D.DIR_NAME[d], "classical_baseline": HOME_BASELINE[d], "personal_normalized": nm[d], "total": round(total, 2),
                     "nearest_auspicious_padas": nearest_auspicious_padas(D.DIR_BEARING[d]),
                     "personal_reasons": [c["reason"] for c in next(r for r in res["ranking"] if r["direction"] == d)["contributions"]][:4]})
    rows.sort(key=lambda r: -r["total"])
    best = rows[0]
    cautions = []
    if best["direction"] in ("S", "SW", "SE"):
        cautions.append("Even when the chart favours this direction, classical texts discourage S/SW/SE entrances; use only an auspicious pada (S4 Grihakshata).")
    cautions.append("Modern 'NE entrance is best' conflicts with Brihat Samhita's effects at the NE-corner padas (Diti, Shikhi); the nearest auspicious padas (N5 Soma, E3 Jayanta) are listed.")
    return {"ranking": rows, "recommended_direction": best["direction"], "second_choice": rows[1]["direction"],
            "avoid_if_possible": [r["direction"] for r in rows[-2:]], "baseline_note": BASELINE_NOTE, "cautions": cautions,
            "how_to_use": "Pick the direction the plot allows; then place the door on one of its listed auspicious padas (check_entrance)."}


def _facing(ch: CH.Chart, focus: str, base: Dict[str, float], label: str) -> Dict[str, Any]:
    res = direction_scores(ch, focus)
    nm = _norm_map(res)
    rows = [{"direction": d, "classical_baseline": b, "personal_normalized": nm[d], "total": round(b + nm[d], 2),
             "reasons": [c["reason"] for c in next(r for r in res["ranking"] if r["direction"] == d)["contributions"]][:3]} for d, b in base.items()]
    rows.sort(key=lambda r: -r["total"])
    return {"purpose": label, "ranking": rows, "recommended": rows[0]["direction"], "house_reference": res["house_reference"]}


def recommend_sleeping(ch: CH.Chart) -> Dict[str, Any]:
    out = _facing(ch, "home", {"S": 2.0, "E": 1.8, "W": 0.5, "N": -2.0}, "Direction the HEAD points to while sleeping")
    out["classical_note"] = "Head to South (best) or East; West acceptable; North is avoided in classical advice."
    return out


def recommend_work_facing(ch: CH.Chart) -> Dict[str, Any]:
    out = _facing(ch, "work", {"N": 2.0, "NE": 2.0, "E": 2.0, "W": 0.5}, "Direction to FACE while working (10th-house focus)")
    out["classical_note"] = "Face North, East or North-East while working; sit with a solid wall behind."
    return out


def recommend_study_facing(ch: CH.Chart) -> Dict[str, Any]:
    out = _facing(ch, "study", {"N": 2.0, "NE": 2.0, "E": 2.0}, "Direction to FACE while studying (5th-house focus)")
    out["classical_note"] = "Face East or North (NE best)."
    return out


def recommend_puja_facing(ch: CH.Chart) -> Dict[str, Any]:
    out = _facing(ch, "puja", {"E": 2.0, "N": 1.5, "NE": 2.0}, "Direction the worshipper FACES (9th-house focus)")
    out["classical_note"] = "Worshipper faces East or North; the shrine itself belongs in the NE of the house."
    return out


_ROOM_FOCUS = {"study_room": "study", "home_office": "work", "pooja_room": "puja", "meditation_room": "puja"}


def recommend_rooms(ch: CH.Chart, rooms: List[str]) -> Dict[str, Any]:
    cache: Dict[str, Dict[str, float]] = {}
    out = []
    for r in rooms:
        k = K.norm_room(r)
        focus = _ROOM_FOCUS.get(k, "home")
        if focus not in cache:
            cache[focus] = _norm_map(direction_scores(ch, focus))
        nm = cache[focus]
        cands = []
        for z in K.ROOMS[k]["ideal"] + K.ROOMS[k]["acceptable"]:
            if z == "CENTER":
                continue
            base = 3.0 if z in K.ROOMS[k]["ideal"] else 1.0
            cands.append({"zone": z, "classical": "ideal" if base == 3.0 else "acceptable", "personal_normalized": nm[z], "total": round(base + 0.5 * nm[z], 2)})
        cands.sort(key=lambda c: -c["total"])
        out.append({"room": k, "personal_focus": focus, "recommended_zone": cands[0]["zone"], "options": cands, "avoid": K.ROOMS[k]["avoid"], "notes": K.ROOMS[k]["notes"]})
    return {"rooms": out, "method": "Classical placement (ideal +3, acceptable +1) plus half the personal normalized score for the room's focus. Never overrides the 'avoid' zones."}


# --------------------------------------------------------------------------------------------------------------------
# 4th house
# --------------------------------------------------------------------------------------------------------------------
_ASPECTS = {"Sun": [7], "Moon": [7], "Mercury": [7], "Venus": [7], "Mars": [4, 7, 8], "Jupiter": [5, 7, 9], "Saturn": [3, 7, 10], "Rahu": [5, 7, 9], "Ketu": [5, 7, 9]}
BENEFICS = {"Jupiter", "Venus", "Mercury"}
MALEFICS = {"Saturn", "Mars", "Rahu", "Ketu", "Sun"}


def fourth_house(ch: CH.Chart) -> Dict[str, Any]:
    pt = planet_table(ch)
    s4 = house_sign(ch, 4)
    lord = house_lord(ch, 4)
    lr = pt[lord]
    occ = [p for p in D.PLANETS if pt[p]["house"] == 4]
    asp = []
    for p in D.PLANETS:
        h = pt[p]["house"]
        for a in _ASPECTS[p]:
            if (h + a - 2) % 12 + 1 == 4 and p not in occ:
                asp.append(p)
                break
    ind: List[Dict[str, str]] = []

    def add(rule: str, tone: str, text: str) -> None:
        ind.append({"rule": rule, "tone": tone, "indication": text})

    if lr["house"] in (1, 4, 5, 7, 9, 10) or lr["dignity"] in ("exalted", "own sign"):
        add("R1", "supportive", f"4th lord {lord} sits in house {lr['house']} ({lr['dignity']}): classically supportive for owning/holding a home.")
    if lr["house"] in (6, 8, 12):
        add("R2", "caution", f"4th lord {lord} is in house {lr['house']} (dusthana): friction, delay or expense around property/home.")
    if lr["weak"]:
        add("R3", "caution", f"4th lord {lord} is {'combust' if lr['combust'] else 'debilitated'}: domestic peace/property matters need extra care.")
    for p in occ + asp:
        rel = "in" if p in occ else "aspecting"
        if p in BENEFICS:
            add("R4", "supportive", f"Benefic {p} {rel} the 4th: supports comfort and domestic stability.")
        if p in MALEFICS:
            add("R5", "caution", f"{p} {rel} the 4th: classically linked to delay, heat, disputes or detachment at home.")
    if pt["Moon"]["house"] == 4 and (pt["Moon"]["dignity"] in ("exalted", "own sign")):
        add("R6", "supportive", "Moon is strong in the 4th: emotional comfort of the home.")
    mars = pt["Mars"]
    if mars["strong"] and mars["house"] in (1, 4, 7, 10):
        add("R7", "supportive", "Mars (bhumi karaka) is strong in a kendra: capacity for land/construction.")
    if mars["house"] == 4:
        add("R8", "caution", "Mars in the 4th: land-oriented but often associated with heat/conflict at home (Kuja-type placement); South-zone care.")
    if pt["Saturn"]["house"] == 4:
        add("R9", "caution", "Saturn in the 4th: property may come later in life or be old/inherited; patience-oriented placement.")
    if "Rahu" in occ:
        add("R10", "mixed", "Rahu in the 4th: restlessness about residence, unusual/foreign or unconventional homes.")
    if "Ketu" in occ:
        add("R11", "mixed", "Ketu in the 4th: detachment from the home, or an unsettled sense of belonging.")
    if mars["dignity"] == "debilitated" or mars["combust"]:
        add("R12", "caution", "Mars (land) is weak: land/construction matters call for careful documentation and patience.")
    sup = sum(1 for i in ind if i["tone"] == "supportive")
    cau = sum(1 for i in ind if i["tone"] == "caution")
    return {"fourth_house": {"sign": D.SIGNS[s4], "element": D.SIGN_ELEMENT[s4], "sign_direction": D.SIGN_DIR[s4], "lord": lord,
                             "lord_position": f"{lr['sign']} (house {lr['house']}, {lr['dignity']}{', combust' if lr['combust'] else ''})",
                             "occupants": occ, "aspected_by": asp},
            "mars_bhumi_karaka": {"sign": mars["sign"], "house": mars["house"], "dignity": mars["dignity"], "combust": mars["combust"]},
            "indications": ind, "supportive_count": sup, "caution_count": cau,
            "reading": ("balanced" if sup == cau else "more supportive than cautionary" if sup > cau else "more cautionary than supportive"),
            "house_reference": _ref(ch)[1],
            "note": "Classical significations, not predictions; read with dasha timing and the whole chart."}


def planetary_zone_care(ch: CH.Chart) -> Dict[str, Any]:
    pt = planet_table(ch)
    care, strong = [], []
    for p in D.PLANETS:
        r = pt[p]
        flags = []
        if r["dignity"] == "debilitated":
            flags.append("debilitated")
        if r["combust"]:
            flags.append("combust")
        if r["house"] in (6, 8, 12) and p in D.SEVEN:
            flags.append(f"in dusthana house {r['house']}")
        if p in ("Rahu", "Ketu") and r["house"] in (1, 4, 7, 10):
            flags.append(f"node in kendra (house {r['house']})")
        z = D.PLANET_DIR[p]
        if flags:
            care.append({"planet": p, "zone": z, "flags": flags, "advice": K.PLANET_ZONE_CARE[p]})
        elif r["strong"]:
            strong.append({"planet": p, "zone": z, "why": r["dignity"], "use": f"{z} zone is naturally supported: a good place for its themes ({D.DIKPALA[z]['themes']})."})
    return {"zones_needing_care": care, "supported_zones": strong, "house_reference": _ref(ch)[1],
            "principle": "Keep flagged zones clean, light and correctly used; structural correctness first, symbolic items are optional and traditional."}


# --------------------------------------------------------------------------------------------------------------------
# household
# --------------------------------------------------------------------------------------------------------------------
ROLE_WEIGHT = {"head": 2.0, "spouse": 1.5, "adult": 1.0, "elder": 1.0, "child": 0.5}


def household(members: List[Tuple[CH.Chart, str]]) -> Dict[str, Any]:
    if not members:
        raise VastuError("Provide at least one member")
    total = {d: 0.0 for d in D.DIRS8}
    per = []
    for ch, role in members:
        role = role.lower()
        if role not in ROLE_WEIGHT:
            raise VastuError(f"role must be one of {list(ROLE_WEIGHT)}")
        res = direction_scores(ch, "home")
        nm = _norm_map(res)
        for d in D.DIRS8:
            total[d] += ROLE_WEIGHT[role] * nm[d]
        label = ch.name or f"member{len(per) + 1}"
        bed_cands = {"head": ["SW", "S", "W"], "spouse": ["SW", "S", "W"], "elder": ["SW", "S", "W"], "adult": ["W", "NW", "S", "SW"], "child": ["W", "NW", "N", "E"]}[role]
        bed = max(bed_cands, key=lambda z: nm[z] + (1.0 if z == bed_cands[0] else 0.0))
        per.append({"member": label, "role": role, "weight": ROLE_WEIGHT[role], "top_directions": res["supportive_directions"], "caution_directions": res["caution_directions"],
                    "suggested_bedroom_zone": bed, "bedroom_candidates": bed_cands})
    wsum = sum(ROLE_WEIGHT[r.lower()] for _, r in members)
    rows = [{"direction": d, "weighted_personal": round(total[d] / wsum, 2), "classical_baseline": HOME_BASELINE[d], "combined": round(HOME_BASELINE[d] + total[d] / wsum, 2),
             "nearest_auspicious_padas": nearest_auspicious_padas(D.DIR_BEARING[d])} for d in D.DIRS8]
    rows.sort(key=lambda r: -r["combined"])
    return {"members": per, "household_entrance_ranking": rows, "recommended_direction": rows[0]["direction"],
            "method": "Role-weighted average of each member's normalized home scores (head 2, spouse 1.5, adult/elder 1, child 0.5) + classical baseline. Where members disagree, the classical baseline and the head of household dominate."}


# --------------------------------------------------------------------------------------------------------------------
# name-based fallback
# --------------------------------------------------------------------------------------------------------------------
_SYL: List[Tuple[str, str, int]] = []
for _nk, _syls in D.NAME_SYLLABLES.items():
    for _i, _s in enumerate(_syls):
        _SYL.append((_s.lower(), _nk, _i + 1))
for _nk, _syls in D.NAME_SYLLABLE_VARIANTS.items():
    for _i, _s in enumerate(_syls):
        _SYL.append((_s.lower(), _nk, _i + 1))
_SYL.sort(key=lambda t: -len(t[0]))


def vastu_by_name(name: str) -> Dict[str, Any]:
    n = "".join(c for c in name.strip().lower() if c.isalpha())
    if not n:
        raise VastuError("Provide a name")
    best_len = 0
    cands = []
    for syl, nk, pada in _SYL:
        if n.startswith(syl) and len(syl) >= best_len:
            best_len = len(syl)
            cands.append((syl, nk, pada))
    cands = [c for c in cands if len(c[0]) == best_len]
    if not cands:
        raise VastuError("Could not match the name's first syllable to a nakshatra syllable table")
    out = []
    for syl, nk, pada in cands:
        ni = D.NAKSHATRAS.index(nk)
        sign = (ni * 4 + (pada - 1)) // 9
        scores = {d: 0.0 for d in D.DIRS8}
        scores[D.SIGN_DIR[sign]] += 3
        scores[D.PLANET_DIR[D.SIGN_LORDS[sign]]] += 1.5
        scores[D.PLANET_DIR[D.NAK_LORD[ni]]] += 1
        rank = sorted(D.DIRS8, key=lambda d: -scores[d])
        out.append({"syllable": syl.capitalize(), "nakshatra": nk, "pada": pada, "rashi": D.SIGNS[sign], "rashi_sanskrit": D.SIGNS_SA[sign],
                    "sign_direction": D.SIGN_DIR[sign], "sign_lord": D.SIGN_LORDS[sign], "supportive_directions": [d for d in rank if scores[d] > 0],
                    "scores": {d: scores[d] for d in D.DIRS8 if scores[d]}})
    return {"name": name, "matched_syllable_length": best_len, "candidates": out, "confidence": "low",
            "warning": ("Naam-nakshatra is a fallback when the birth time is unknown. English spellings are ambiguous; regional syllable tables differ; "
                        "the birth-chart tools are far more reliable.")}


# --------------------------------------------------------------------------------------------------------------------
# timing: vimshottari + property windows
# --------------------------------------------------------------------------------------------------------------------
YEAR_DAYS = 365.25


def vimshottari(moon_lon: float, birth_utc: datetime) -> List[Dict[str, Any]]:
    birth = birth_utc.replace(tzinfo=None)
    n, _ = CH.nakshatra_of(moon_lon)
    frac = (moon_lon % (360.0 / 27)) / (360.0 / 27)
    lord = D.NAK_LORD[n]
    idx = D.VIMSHOTTARI_ORDER.index(lord)
    t = birth - timedelta(days=D.VIMSHOTTARI_YEARS[lord] * frac * YEAR_DAYS)
    periods = []
    for i in range(9):
        ml = D.VIMSHOTTARI_ORDER[(idx + i) % 9]
        yrs = D.VIMSHOTTARI_YEARS[ml]
        end = t + timedelta(days=yrs * YEAR_DAYS)
        ads = []
        at = t
        mi = D.VIMSHOTTARI_ORDER.index(ml)
        for j in range(9):
            al = D.VIMSHOTTARI_ORDER[(mi + j) % 9]
            ae = at + timedelta(days=yrs * D.VIMSHOTTARI_YEARS[al] / 120.0 * YEAR_DAYS)
            ads.append({"lord": al, "start": at, "end": ae})
            at = ae
        periods.append({"lord": ml, "start": t, "end": end, "antardashas": ads})
        t = end
    return periods


def _jupiter_sign(jd: float, ay: str) -> int:
    s = CH.swe()
    with CH.lock():
        s.set_sid_mode(getattr(s, CH.AYANAMSAS[ay]))
        return CH.sign_of(s.calc_ut(jd, 5, s.FLG_SWIEPH | s.FLG_SIDEREAL)[0][0])


def property_timing(ch: CH.Chart, from_year: int, to_year: int) -> Dict[str, Any]:
    if ch.utc_dt is None:
        raise VastuError("property timing needs birth date/time/place (manual_longitudes has no birth moment)")
    if to_year < from_year or to_year - from_year > 30:
        raise VastuError("Use from_year <= to_year, at most 30 years apart")
    pt = planet_table(ch)
    l4 = house_lord(ch, 4)
    occ4 = [p for p in D.PLANETS if pt[p]["house"] == 4]
    primary = {l4, *occ4}
    secondary = {"Mars", house_lord(ch, 11)} - primary
    win_a, win_b = datetime(from_year, 1, 1), datetime(to_year, 12, 31, 23, 59)
    windows = []
    for md in vimshottari(ch.lon["Moon"], ch.utc_dt):
        if md["end"] < win_a or md["start"] > win_b:
            continue
        for ad in md["antardashas"]:
            if ad["end"] < win_a or ad["start"] > win_b:
                continue
            pts = (2 if md["lord"] in primary else 1 if md["lord"] in secondary else 0) + (2 if ad["lord"] in primary else 1 if ad["lord"] in secondary else 0)
            if pts >= 3 or (pts == 2 and ad["lord"] in primary):
                windows.append({"mahadasha": md["lord"], "antardasha": ad["lord"], "start": ad["start"].strftime("%Y-%m-%d"), "end": ad["end"].strftime("%Y-%m-%d"),
                                "strength": "strong" if pts == 4 else "supportive" if pts == 3 else "mild",
                                "why": f"MD {md['lord']} ({'4th lord/occupant' if md['lord'] in primary else 'Mars/11th lord' if md['lord'] in secondary else 'unrelated'}), "
                                       f"AD {ad['lord']} ({'4th lord/occupant' if ad['lord'] in primary else 'Mars/11th lord' if ad['lord'] in secondary else 'unrelated'})",
                                "_s": ad["start"], "_e": ad["end"]})
    # Jupiter activation of the 4th house (occupying it or aspecting 5/7/9) sampled weekly
    s4 = house_sign(ch, 4)
    jwin: List[Dict[str, Any]] = []
    cur_start: Optional[datetime] = None
    t = win_a
    prev_active = False
    while t <= win_b + timedelta(days=7):
        jd = CH.julday_utc(t.replace(tzinfo=None) if t.tzinfo is None else t)
        js = _jupiter_sign(jd, ch.ayanamsa)
        active = (s4 - js) % 12 in (0, 4, 6, 8)
        if active and not prev_active:
            cur_start = t
        if not active and prev_active and cur_start is not None:
            jwin.append({"start": cur_start, "end": t})
            cur_start = None
        prev_active = active
        t += timedelta(days=7)
    if prev_active and cur_start is not None:
        jwin.append({"start": cur_start, "end": min(t, win_b)})
    overlaps = []
    for w in windows:
        for j in jwin:
            a, b = max(w["_s"], j["start"]), min(w["_e"], j["end"])
            if a < b:
                overlaps.append({"from": a.strftime("%Y-%m-%d"), "to": b.strftime("%Y-%m-%d"), "dasha": f"{w['mahadasha']}-{w['antardasha']} ({w['strength']})"})
    for w in windows:
        w.pop("_s"), w.pop("_e")
    return {"fourth_lord": l4, "fourth_occupants": occ4, "primary_significators": sorted(primary), "secondary_significators": sorted(secondary),
            "dasha_windows": windows,
            "jupiter_supports_4th": [{"start": j["start"].strftime("%Y-%m-%d"), "end": j["end"].strftime("%Y-%m-%d")} for j in jwin],
            "strongest_overlaps": overlaps,
            "notes": ["Vimshottari dasha from the Moon's nakshatra with a 365.25-day year (other year lengths shift dates by weeks).",
                      "Jupiter 'supports' the 4th when it occupies the 4th sign or aspects it by 5th/7th/9th; sampled weekly, so edges are approximate to about a week.",
                      "Timing indicates periods when property matters are classically more active, not guaranteed outcomes."]}
