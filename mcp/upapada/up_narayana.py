"""Narayana dasa (P.V.R. Narasimha Rao / Sanjay Rath) with marriage-window scoring.

Rules (PVR, 'Narayana Dasa Resources' and Vedic Astrology: An Integrated Approach 18; Rath, Narayana Dasa; Jaimini Sutras 2.4):
  Start      : the stronger of the lagna and its 7th (varga dasas: the stronger of the sign the lord of the n-th house occupies in the varga, and its 7th).
  Direction  : zodiacal if the 9th from the start sign is odd-footed (Ar Ta Ge Li Sc Sg), else anti-zodiacal.
  Progression: movable start -> consecutive signs; fixed -> every 6th sign; dual -> trines (5th, 9th) then the next set.
  Exceptions : Saturn in the start sign -> plain zodiacal order; Ketu in it -> direction reversed (Ketu takes precedence if both).
  Years      : count to the lord (forward for odd-footed signs, backward for even-footed) minus one; lord in sign = 12; +1 exalted, -1 debilitated
               (Mercury in Virgo counts as own sign); may be 0. Scorpio/Aquarius: stronger co-lord, using the dasa-specific rules.
  Cycles     : second cycle gives each sign 12 minus its first-cycle years (0 -> 12).
  Sub-periods: 12 equal parts. Start sign = sign occupied by the lord of the stronger of (dasa sign, its 7th). Direction: PVR - parity of that
               start sign (odd sign forward); Rath - parity of the dasa sign itself. Saturn (forward) / Ketu (reverse) exceptions are tested in the
               stronger of dasa-sign/7th (PVR) or the dasa sign (Rath). Order is consecutive signs.
  Time       : 1 year = 360 degrees of the Sun's motion (default 'solar') or 365.25 days ('mean').
The strength comparison between two signs follows PVR's list as implemented in PyJHora: more planets; more of Mercury/Jupiter/dispositor in or
aspecting; an exalted planet; lord in a sign of different oddity; dual > fixed > movable; lord more advanced in its sign.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import swisseph as swe

import up_astro as A
import up_core as c
import up_dasa as D

ODD_FOOTED = c.ODD_FOOTED_SIGNS
ODD_SIGNS = {0, 2, 4, 6, 8, 10}
CONVENTIONS = ("pvr", "rath")
TIME_BASES = ("solar", "mean")


def _lord_for(chart: c.Chart, sign: int, lordship: str, override: Optional[dict[str, str]] = None) -> str:
    ov = (override or {}).get(c.SIGNS_EN[sign]) or (override or {}).get(c.SIGNS_SA[sign])
    return c.resolve_lord(chart, sign, lordship, ov, during_dasa=True)["lord"]


def _rasi_scores(chart: c.Chart, sign: int, lordship: str, override: Optional[dict[str, str]]) -> dict[str, Any]:
    n_planets = len(chart.in_sign(sign))
    colords = c.CO_LORD.get(sign)
    disp = c.CLASSICAL_LORD[sign]
    factors = ["Mercury", "Jupiter"]
    count = 0
    for f in factors:
        fs = chart.sign_of(f)
        count += int(fs == sign) + int(c.rasi_aspects(fs, sign))
    # third factor: the dispositor (for Scorpio/Aquarius an aspect/occupation by either co-lord counts - PVR resource 1.5.2)
    lords = list(colords) if colords else [disp]
    third = 0
    for lw in lords:
        ls = chart.sign_of(lw)
        if ls == sign or c.rasi_aspects(ls, sign):
            third = 1
            break
    count += third
    exalted = sum(1 for p in chart.in_sign(sign) if c.dignity(p, sign) == "exalted" and sign not in c.OWN[p])
    lord = _lord_for(chart, sign, lordship, override)
    lsign = chart.sign_of(lord)
    oddity = int((sign in ODD_SIGNS) != (lsign in ODD_SIGNS))
    return {"sign": sign, "planets": n_planets, "factors": count, "exalted": 1 if exalted else 0, "oddity": oddity,
            "modality": {c.DUAL: 3, c.FIXED: 2, c.MOVABLE: 1}[c.modality(sign)], "advancement": c.advancement(chart, lord), "lord": lord}


def stronger_sign(chart: c.Chart, a: int, b: int, lordship: str = "stronger_colord", override: Optional[dict[str, str]] = None) -> dict[str, Any]:
    """Stronger of two signs (used for lagna vs 7th, and dasa sign vs its 7th)."""
    sa, sb = _rasi_scores(chart, a, lordship, override), _rasi_scores(chart, b, lordship, override)
    trace = []
    for key, label in (("planets", "more planets in the sign"), ("factors", "more of Mercury, Jupiter and the dispositor in/aspecting it"),
                       ("exalted", "contains an exalted planet while the other does not"), ("oddity", "lord in a sign of different oddity"),
                       ("modality", "dual > fixed > movable")):
        if sa[key] == sb[key]:
            trace.append(f"{label}: tie ({sa[key]})")
            continue
        win = a if sa[key] > sb[key] else b
        trace.append(f"{label}: {c.SIGNS_EN[a]}={sa[key]} vs {c.SIGNS_EN[b]}={sb[key]} -> {c.SIGNS_EN[win]}")
        return {"winner": win, "trace": trace}
    win = a if sa["advancement"] > sb["advancement"] else b  # PyJHora: a tie goes to the second sign
    trace.append(f"lord more advanced in its sign: {sa['advancement']:.3f} vs {sb['advancement']:.3f} -> {c.SIGNS_EN[win]}")
    return {"winner": win, "trace": trace}


def stronger_of_1_7(chart: c.Chart, sign: int, lordship: str = "stronger_colord", override: Optional[dict[str, str]] = None) -> dict[str, Any]:
    return stronger_sign(chart, sign, (sign + 6) % 12, lordship, override)


def seed_sign(chart: c.Chart, lordship: str = "stronger_colord", override: Optional[dict[str, str]] = None) -> dict[str, Any]:
    r = stronger_of_1_7(chart, chart.lagna, lordship, override)
    return {"seed": r["winner"], "trace": [f"stronger of lagna {c.SIGNS_EN[chart.lagna]} and 7th {c.SIGNS_EN[(chart.lagna + 6) % 12]}"] + r["trace"]}


def varga_seed_sign(rasi: c.Chart, varga: c.Chart, factor: int, lordship: str = "stronger_colord", override: Optional[dict[str, str]] = None) -> dict[str, Any]:
    """Divisional-chart Narayana seed: the sign the lord of the (factor)-th house of the RASI chart occupies in the varga, or its 7th if stronger
    there (PVR: Navamsa dasa starts from the D9 sign of the 9th lord of the rasi chart)."""
    house = (rasi.lagna + factor - 1) % 12
    lord = _lord_for(rasi, house, lordship, override)
    cand = varga.sign_of(lord)
    r = stronger_of_1_7(varga, cand, lordship)
    return {"seed": r["winner"], "trace": [f"house {factor} from rasi lagna = {c.SIGNS_EN[house]}, lord {lord} occupies {c.SIGNS_EN[cand]} in the varga"] + r["trace"]}


def _progression(seed: int, forward: bool, kind: str) -> list[int]:
    d = 1 if forward else -1
    if kind == c.MOVABLE:
        return [(seed + d * i) % 12 for i in range(12)]
    if kind == c.FIXED:
        return [(seed + 5 * d * i) % 12 for i in range(12)]
    out: list[int] = []
    cur = seed
    for _ in range(4):
        out += [cur % 12, (cur + 4 * d) % 12, (cur + 8 * d) % 12]
        cur = cur + 8 * d + d
    return out


def mahadasa_sequence(chart: c.Chart, seed: int) -> dict[str, Any]:
    base_forward = ((seed + 8) % 12) in ODD_FOOTED
    notes = [f"9th from {c.SIGNS_EN[seed]} is {c.SIGNS_EN[(seed + 8) % 12]} ({'odd' if base_forward else 'even'}-footed): {'zodiacal' if base_forward else 'anti-zodiacal'}"]
    kind = c.modality(seed)
    if chart.sign_of("Ketu") == seed:
        notes.append("Ketu in the start sign: direction reversed")
        return {"sequence": _progression(seed, not base_forward, kind), "notes": notes, "pattern": kind}
    if chart.sign_of("Saturn") == seed:
        notes.append("Saturn in the start sign: plain zodiacal order")
        return {"sequence": [(seed + i) % 12 for i in range(12)], "notes": notes, "pattern": "regular (Saturn)"}
    notes.append(f"{kind} sign: " + {"movable": "consecutive signs", "fixed": "every 6th sign", "dual": "trines (5th, 9th) then the next set"}[kind])
    return {"sequence": _progression(seed, base_forward, kind), "notes": notes, "pattern": kind}


def antardasha_order(chart: c.Chart, dasa_sign: int, convention: str = "pvr", lordship: str = "stronger_colord",
                     override: Optional[dict[str, str]] = None) -> dict[str, Any]:
    if convention not in CONVENTIONS:
        raise c.UpapadaError(f"convention must be one of {CONVENTIONS}")
    seed = stronger_of_1_7(chart, dasa_sign, lordship, override)["winner"]
    lord = _lord_for(chart, seed, lordship, override)
    start = chart.sign_of(lord)
    exc_sign = seed if convention == "pvr" else dasa_sign
    parity_sign = start if convention == "pvr" else dasa_sign
    direction = 1 if parity_sign in ODD_SIGNS else -1
    notes = [f"stronger of {c.SIGNS_EN[dasa_sign]}/{c.SIGNS_EN[(dasa_sign + 6) % 12]} = {c.SIGNS_EN[seed]}; its lord {lord} sits in {c.SIGNS_EN[start]}"]
    if chart.sign_of("Saturn") == exc_sign:
        direction = 1
        notes.append("Saturn exception: forward")
    if chart.sign_of("Ketu") == exc_sign:
        direction *= -1
        notes.append("Ketu exception: reversed")
    return {"order": [(start + direction * i) % 12 for i in range(12)], "notes": notes, "start": start}


def sign_years(chart: c.Chart, sign: int, lordship: str = "stronger_colord", override: Optional[dict[str, str]] = None) -> int:
    return c.narayana_years_for(chart, sign, _lord_for(chart, sign, lordship, override))


def narayana_dasha(rasi: c.Chart, birth_utc: Optional[datetime] = None, chart_kind: str = "rasi", convention: str = "pvr", lordship: str = "stronger_colord",
                   override: Optional[dict[str, str]] = None, cycles: int = 2, with_antardashas: bool = True, time_basis: str = "solar",
                   ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    if convention not in CONVENTIONS:
        raise c.UpapadaError(f"convention must be one of {CONVENTIONS}")
    if time_basis not in TIME_BASES:
        raise c.UpapadaError(f"time_basis must be one of {TIME_BASES}")
    if cycles not in (1, 2):
        raise c.UpapadaError("cycles must be 1 or 2")
    if chart_kind not in ("rasi", "navamsa"):
        raise c.UpapadaError("chart must be 'rasi' or 'navamsa'")
    ch = rasi if chart_kind == "rasi" else c.navamsa_chart(rasi)
    if chart_kind == "rasi":
        sd = seed_sign(ch, lordship, override)
    else:
        sd = varga_seed_sign(rasi, ch, 9, lordship, override)
    seed = sd["seed"]
    seq = mahadasa_sequence(ch, seed)
    first = {s: sign_years(ch, s, lordship, override) for s in seq["sequence"]}
    anchor = None
    if birth_utc is not None and time_basis == "solar":
        jd_b = A.julian_day_ut(birth_utc)
        anchor = (jd_b, A.sun_sidereal_longitude(jd_b, ayanamsa))

    def when(offset_years: float) -> str:
        if birth_utc is None:
            return ""
        if anchor is not None:
            jd = A.solar_time_jd(anchor[0], anchor[1], offset_years, ayanamsa)
            y, m, d, _ = swe.revjul(jd)
            return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
        return (birth_utc + timedelta(days=offset_years * 365.25)).date().isoformat()

    periods = []
    t = 0.0
    for cyc in (1, 2)[:cycles]:
        for s in seq["sequence"]:
            yrs = first[s] if cyc == 1 else (12 - first[s])
            p: dict[str, Any] = {"cycle": cyc, "sign": c.SIGNS_EN[s], "sign_index": s, "years": yrs, "start_offset_years": round(t, 6), "end_offset_years": round(t + yrs, 6)}
            if birth_utc is not None:
                p["start"], p["end"] = when(t), when(t + yrs)
            if with_antardashas and yrs > 0:
                ao = antardasha_order(ch, s, convention, lordship, override)
                subs, st = [], t
                for ss in ao["order"]:
                    dd = yrs / 12.0
                    sub = {"sign": c.SIGNS_EN[ss], "sign_index": ss, "start_offset_years": round(st, 6), "end_offset_years": round(st + dd, 6)}
                    if birth_utc is not None:
                        sub["start"], sub["end"] = when(st), when(st + dd)
                    subs.append(sub)
                    st += dd
                p["antardasha_notes"] = ao["notes"]
                p["antardashas"] = subs
            periods.append(p)
            t += yrs
    return {"chart": chart_kind, "convention": convention, "seed": c.SIGNS_EN[seed], "seed_selection": sd["trace"], "direction_notes": seq["notes"],
            "sequence": [c.SIGNS_EN[s] for s in seq["sequence"]], "years_first_cycle": {c.SIGNS_EN[s]: first[s] for s in seq["sequence"]},
            "time_basis": time_basis, "cycles": cycles, "lordship": lordship, "periods": periods}


def narayana_marriage_windows(rasi: c.Chart, ul: int, a7: int, dk: str, birth_utc: datetime, start: datetime, end: datetime, chart_kind: str = "navamsa",
                              convention: str = "pvr", lordship: str = "stronger_colord", override: Optional[dict[str, str]] = None, cycles: int = 2,
                              time_basis: str = "solar", ayanamsa: str = "LAHIRI", min_antardasha_score: int = 2, max_rows: int = 40) -> dict[str, Any]:
    """Narayana antardashas in [start, end] whose sign connects to K.N. Rao's marriage points (the same checklist as the Chara scorer), while the
    mahadasha sign connects to at least one. Rath/PVR time marriage chiefly with the Navamsa Narayana dasa (default chart_kind='navamsa')."""
    if end <= start:
        raise c.UpapadaError("end must be after start")
    if not 1 <= min_antardasha_score <= 8:
        raise c.UpapadaError("min_antardasha_score must be 1-8")
    d = narayana_dasha(rasi, birth_utc, chart_kind, convention, lordship, override, cycles, True, time_basis, ayanamsa)
    pts = D.marriage_points(rasi, ul, a7, dk, lordship, override)
    s0, e0 = start.date().isoformat(), end.date().isoformat()
    rows = []
    for p in d["periods"]:
        if p["years"] == 0 or p["end"] < s0 or p["start"] > e0:
            continue
        md = D.sign_connections(p["sign_index"], pts, ul)
        for a in p["antardashas"]:
            if a["end"] < s0 or a["start"] > e0:
                continue
            ad = D.sign_connections(a["sign_index"], pts, ul)
            if len(ad) >= min_antardasha_score and len(md) >= 1:
                rows.append({"from": a["start"], "to": a["end"], "mahadasha": p["sign"], "antardasha": a["sign"], "antardasha_score": len(ad),
                             "mahadasha_score": len(md), "antardasha_connections": ad, "mahadasha_connections": md})
    rows.sort(key=lambda r: (-(r["antardasha_score"] * 2 + r["mahadasha_score"]), r["from"]))
    top = sorted(rows[:max_rows], key=lambda r: r["from"])
    return {"chart": chart_kind, "convention": convention, "seed": d["seed"], "sequence": d["sequence"], "time_basis": time_basis,
            "marriage_points": {k: {"sign": c.SIGNS_EN[v["sign"]], "tier": v["tier"], "source": v["source"]} for k, v in pts.items()},
            "candidates": top, "total_candidates_found": len(rows),
            "method_note": ("Heuristic checklist (K.N. Rao's marriage connections applied to Narayana periods). Dasa signs of the Navamsa chart are compared "
                            "with the rasi-chart marriage points by sign name. It over-generates by design: narrow with transit windows and Vimshottari.")}
