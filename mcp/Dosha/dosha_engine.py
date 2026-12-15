"""Dosha detection engine. Every function takes a core.Chart and returns a plain dict.

Principles (same as the other MCPs in this repo): rules and facts, never verdicts or probabilities; every rule row carries an evidence tier;
where schools disagree the choice is an option and the result says which option was used.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Optional

import dosha_astro as A
import dosha_core as c
from dosha_core import DoshaError, rule

MANGAL_HOUSES = {"five": (1, 4, 7, 8, 12), "six": (1, 2, 4, 7, 8, 12)}
KALA_SARPA_TYPES = ["Anant", "Kulik", "Vasuki", "Shankhapal", "Padma", "Mahapadma", "Takshak", "Karkotak", "Shankhachur", "Ghatak", "Vishdhar", "Sheshnag"]
SS_PHASES = {12: "sade_sati_rising", 1: "sade_sati_peak", 2: "sade_sati_setting"}
OTHER_PHASES = {4: "dhaiya_4th_kantaka", 8: "ashtama_8th"}


def _sg(ch: c.Chart, n: str) -> str:
    return c.SIGNS_EN[ch.planets[n].sign]


def _status(present: bool, cancels: list[dict[str, Any]]) -> str:
    if not present:
        return "absent"
    return "present_with_cancellation_conditions" if any(r["applies"] for r in cancels) else "present_uncancelled"


def _warn_degrees(ch: c.Chart, needed: bool) -> list[str]:
    if needed and not ch.degrees_given:
        return ["Manual chart without degrees (15 deg assumed): the degree-dependent part of this result is not reliable."]
    return []


# ------------------------------------------------------------------ Mangal / Kuja
def mangal_dosha(ch: c.Chart, houses: str = "six", references: tuple[str, ...] = ("lagna", "moon", "venus")) -> dict[str, Any]:
    """Mars in the dosha houses counted from lagna / Moon / Venus, with each cancellation condition evaluated separately."""
    if houses not in MANGAL_HOUSES:
        raise DoshaError("houses must be 'five' (1,4,7,8,12; North Indian count) or 'six' (adds the 2nd; South Indian count)")
    refs = {"lagna": ch.lagna, "moon": ch.sign("Moon"), "venus": ch.sign("Venus")}
    for r in references:
        if r not in refs:
            raise DoshaError(f"reference must be one of {list(refs)}")
    ms = ch.sign("Mars")
    mars = ch.planets["Mars"]
    dosha_houses = MANGAL_HOUSES[houses]
    nav_mars = c.navamsa_sign(ms, mars.deg)
    nav_lagna = c.navamsa_sign(ch.lagna, ch.lagna_deg)
    rows = []
    for ref in references:
        h = c.house_from(ms, refs[ref])
        trig = h in dosha_houses
        row: dict[str, Any] = {"reference": ref, "mars_house_from_reference": h, "in_dosha_houses": trig,
                               "only_via_second_house": bool(trig and h == 2)}
        if trig:
            cancels = [
                rule("own_or_exalted", "Mars in its own sign (Aries, Scorpio) or exaltation (Capricorn)", "tradition", ms in (0, 7, 9)),
                rule("movable_sign", "Mars in a movable sign (Aries, Cancer, Libra, Capricorn); cited to Jataka Chandrika by secondary sources, attribution unverified",
                     "tradition", ms in (0, 3, 6, 9)),
                rule("house_specific_sign", "Sign-by-house exemptions from a Kuja-dosha mitigation compilation: 2nd in Gemini/Virgo; 4th in Aries/Scorpio/Taurus/Libra; "
                     "7th in Aries/Cancer/Scorpio/Capricorn; 12th in Mercury/Venus signs (rules for 1st and 8th not verified)", "tradition",
                     (h == 2 and ms in (2, 5)) or (h == 4 and ms in (0, 7, 1, 6)) or (h == 7 and ms in (0, 3, 7, 9)) or (h == 12 and ms in (2, 5, 1, 6))),
                rule("jupiter_conjunct_or_aspect", "Jupiter conjunct or aspecting Mars (verse cited as Jataka Parijata, unverified)", "tradition",
                     ch.sign("Jupiter") == ms or c.aspects_sign("Jupiter", ch.sign("Jupiter"), ms)),
                rule("mercury_conjunct_or_aspect", "Mercury conjunct or aspecting Mars (same cited verse)", "tradition",
                     ch.sign("Mercury") == ms or c.aspects_sign("Mercury", ch.sign("Mercury"), ms)),
                rule("lagna_sun_or_moon_sign", "Lagna in Leo or Cancer (signs of Sun/Moon)", "tradition", ch.lagna in (3, 4)),
                rule("venus_or_moon_with_mars", "Venus or Moon in the same sign as Mars", "popular", ch.sign("Venus") == ms or ch.sign("Moon") == ms),
                rule("benefic_in_lagna", "Jupiter or Venus in the lagna", "popular", ch.sign("Jupiter") == ch.lagna or ch.sign("Venus") == ch.lagna),
                rule("aquarius_lagna_4_8", "Aquarius lagna with Mars in the 4th or 8th", "popular", ch.lagna == 10 and c.house_from(ms, ch.lagna) in (4, 8)),
                rule("navamsa_mars_not_in_dosha_house", "Mars not in a dosha house counted from the Navamsa lagna", "popular",
                     ch.degrees_given and c.house_from(nav_mars, nav_lagna) not in dosha_houses),
            ]
            row["cancellations"] = cancels
            row["status"] = _status(True, cancels)
        rows.append(row)
    trig_refs = [r["reference"] for r in rows if r["in_dosha_houses"]]
    primary = next((r for r in rows if r["reference"] == "lagna"), None)
    primary_trig = bool(primary and primary["in_dosha_houses"])
    lead = primary if primary_trig else next((r for r in rows if r["in_dosha_houses"]), None)
    by_tier: dict[str, int] = {}
    if lead:
        for r in lead["cancellations"]:
            if r["applies"]:
                by_tier[r["tier"]] = by_tier.get(r["tier"], 0) + 1
    return {
        "dosha": "mangal", "houses_school": houses, "dosha_houses": list(dosha_houses), "mars": {"sign": _sg(ch, "Mars"), "degree": round(mars.deg, 3)},
        "present": bool(trig_refs), "triggered_from": trig_refs, "primary_reference_triggered": primary_trig,
        "status": _status(bool(trig_refs), lead["cancellations"] if lead else []), "cancellation_conditions_met_by_tier": by_tier,
        "references": rows, "definition_tier": "tradition",
        "warnings": _warn_degrees(ch, True) + ["The 'age 28' relaxation and 'both partners Manglik' balancing (dosha samya) are not computed per chart: see compare_mangal and the knowledge topic."],
        "note": "Facts about a placement, not a prediction. Schools differ on 5 vs 6 houses, on Moon/Venus as references, and on every cancellation; "
                "the tiers say how well each rule is sourced. No severity percentage is given because none has a classical basis.",
    }


# ------------------------------------------------------------------ Kala Sarpa
def kala_sarpa(ch: c.Chart, method: str = "degree") -> dict[str, Any]:
    if method not in ("degree", "sign"):
        raise DoshaError("method must be 'degree' (exact arc Rahu->Ketu) or 'sign' (whole-sign hemming)")
    warn = []
    if method == "degree" and not ch.degrees_given:
        method = "sign"
        warn.append("Manual chart without degrees: switched to the 'sign' method.")
    rahu, ketu = ch.planets["Rahu"], ch.planets["Ketu"]
    rk, kr, amb = [], [], []
    for p in c.SEVEN:
        pp = ch.planets[p]
        if method == "degree":
            (rk if (pp.lon - rahu.lon) % 360.0 < 180.0 else kr).append(p)
        elif pp.sign in (rahu.sign, ketu.sign):
            amb.append(p)
        else:
            (rk if (pp.sign - rahu.sign) % 12 < 6 else kr).append(p)
    complete = (not kr or not rk)
    partial = (not complete) and min(len(rk), len(kr)) == 1
    side = "rahu_to_ketu" if not kr else "ketu_to_rahu" if not rk else None
    outside = (kr if len(rk) > len(kr) else rk) if partial else []
    rahu_house = ch.house("Rahu")
    status = "complete" if complete else "partial" if partial else "absent"
    return {
        "dosha": "kala_sarpa", "present": status != "absent", "status": status, "method": method,
        "type_by_rahu_house": KALA_SARPA_TYPES[rahu_house - 1] if status != "absent" else None, "rahu_house": rahu_house, "ketu_house": ch.house("Ketu"),
        "side": side, "planets_between_rahu_and_ketu": rk, "planets_between_ketu_and_rahu": kr, "planets_sharing_a_node_sign": amb or [
            p for p in c.SEVEN if ch.planets[p].sign in (rahu.sign, ketu.sign)],
        "planet_outside_if_partial": outside, "definition_tier": "popular",
        "mitigation_notes_popular": ["Partial form is described as milder, especially when the outside planet is Jupiter or Venus (popular tier).",
                                     "A planet conjunct Rahu or Ketu breaks the 'hemming' for many authors; others still count it (use method='sign' to see both)."],
        "warnings": warn,
        "note": "Kala Sarpa is NOT described in BPHS, Phaladeepika, Jataka Parijata, Saravali or Brihat Jataka. It is a later construct (20th-century popularisation, "
                "with Puranic serpent names); the twelve names and their effects vary by author. 'Side' naming (udit/anudit) also varies, so only the geometry is reported.",
    }


# ------------------------------------------------------------------ pair doshas (conjunction based)
def _pair(ch: c.Chart, a: str, b: str, method: str, orb: float) -> dict[str, Any]:
    pa, pb = ch.planets[a], ch.planets[b]
    same = pa.sign == pb.sign
    sep = round(c.angular_sep(pa.lon, pb.lon), 3) if ch.degrees_given else None
    use_orb = method == "orb" and ch.degrees_given
    present = (sep is not None and sep <= orb) if use_orb else same
    return {"a": a, "b": b, "same_sign": same, "separation_deg": sep, "present": present, "house": ch.house(a) if same else None,
            "signs": [c.SIGNS_EN[pa.sign], c.SIGNS_EN[pb.sign]]}


def conjunction_doshas(ch: c.Chart, method: str = "sign", orb_deg: float = 10.0, include_ketu: bool = False) -> dict[str, Any]:
    """Guru Chandal, Shrapit, Angarak, Grahan (Surya/Chandra) and Vish, all popular/tradition-tier conjunction patterns."""
    if method not in ("sign", "orb"):
        raise DoshaError("method must be 'sign' (same sign) or 'orb' (within orb_deg)")
    nodes = ["Rahu"] + (["Ketu"] if include_ketu else [])
    out: list[dict[str, Any]] = []

    def add(did: str, name: str, a: str, bs: list[str], tier: str, text: str) -> None:
        hits = [_pair(ch, a, b, method, orb_deg) for b in bs]
        out.append({"id": did, "name": name, "tier": tier, "pattern": text, "present": any(h["present"] for h in hits), "pairs": hits})

    add("guru_chandal", "Guru Chandal", "Jupiter", nodes, "popular", "Jupiter with Rahu (Ketu only if include_ketu)")
    add("shrapit", "Shrapit", "Saturn", ["Rahu"], "popular", "Saturn with Rahu")
    add("angarak", "Angarak", "Mars", ["Rahu"], "popular", "Mars with Rahu")
    add("surya_grahan", "Surya Grahan (Sun-node)", "Sun", ["Rahu", "Ketu"], "popular", "Sun with Rahu or Ketu")
    add("chandra_grahan", "Chandra Grahan (Moon-node)", "Moon", ["Rahu", "Ketu"], "popular", "Moon with Rahu or Ketu")
    vp = _pair(ch, "Saturn", "Moon", method, orb_deg)
    mutual7 = c.house_from(ch.sign("Moon"), ch.sign("Saturn")) == 7
    sat_aspects_moon = c.aspects_sign("Saturn", ch.sign("Saturn"), ch.sign("Moon"))
    out.append({"id": "vish", "name": "Vish (Saturn-Moon)", "tier": "popular", "pattern": "Saturn conjunct Moon, or Saturn and Moon in mutual 7th (Punarphoo is a related name)",
                "present": vp["present"] or mutual7, "conjunction": vp, "mutual_7th": mutual7, "saturn_aspects_moon_any": sat_aspects_moon,
                "note": "Saturn's 3rd/10th aspect on the Moon is reported but does not by itself count here."})
    return {"dosha": "conjunction_doshas", "method": method, "orb_deg": orb_deg if method == "orb" else None, "include_ketu": include_ketu,
            "items": out, "present_ids": [o["id"] for o in out if o["present"]],
            "warnings": _warn_degrees(ch, method == "orb"),
            "note": "Names and exact definitions are modern/regional; the placements are facts. Several authors also require the node to be strong or the sign to be a particular one."}


# ------------------------------------------------------------------ Pitra
def pitra_dosha(ch: c.Chart) -> dict[str, Any]:
    nine_sign = (ch.lagna + 8) % 12
    nine_lord = c.SIGN_LORD[nine_sign]
    nl = ch.planets[nine_lord]
    node_signs = {ch.sign("Rahu"), ch.sign("Ketu")}
    sun = ch.planets["Sun"]
    inds = [
        rule("sun_with_node", "Sun in the same sign as Rahu or Ketu", "popular", sun.sign in node_signs),
        rule("node_in_9th", "Rahu or Ketu in the 9th house", "popular", ch.house("Rahu") == 9 or ch.house("Ketu") == 9),
        rule("ninth_lord_with_node", "9th lord in the same sign as Rahu or Ketu", "popular", nl.sign in node_signs and nine_lord not in ("Rahu", "Ketu")),
        rule("ninth_lord_in_dusthana", "9th lord in the 6th, 8th or 12th house", "popular", ch.house(nine_lord) in (6, 8, 12)),
        rule("sun_in_9th_with_malefic", "Sun in the 9th with Saturn, Mars, Rahu or Ketu", "popular",
             ch.house("Sun") == 9 and any(ch.sign(m) == sun.sign for m in ("Saturn", "Mars", "Rahu", "Ketu"))),
        rule("saturn_aspects_sun", "Saturn in the same sign as, or aspecting, the Sun", "popular", ch.sign("Saturn") == sun.sign or c.aspects_sign("Saturn", ch.sign("Saturn"), sun.sign)),
    ]
    n = sum(1 for i in inds if i["applies"])
    return {"dosha": "pitra", "present": n > 0, "indicators_found": n, "status": "indicators_present" if n else "absent", "ninth_lord": nine_lord,
            "ninth_lord_house": ch.house(nine_lord) if nine_lord not in ("Rahu", "Ketu") else None, "indicators": inds, "definition_tier": "popular",
            "note": "Pitra dosha has no single classical definition; these are the commonly listed indicators and they are counted, not weighed. "
                    "Classical texts do discuss pitr-shapa (ancestral curse) yogas of the 5th house and Sun/Saturn/Rahu, which is a different, textual topic: see the knowledge base."}


# ------------------------------------------------------------------ Kemadruma
def kemadruma(ch: c.Chart, count_nodes: bool = False, sun_counts: bool = False) -> dict[str, Any]:
    ms = ch.sign("Moon")
    cons = [p for p in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")] + (["Sun"] if sun_counts else []) + (["Rahu", "Ketu"] if count_nodes else [])
    second, twelfth = (ms + 1) % 12, (ms - 1) % 12
    flanks = {"with_moon": [p for p in cons if ch.sign(p) == ms], "second_from_moon": [p for p in cons if ch.sign(p) == second],
              "twelfth_from_moon": [p for p in cons if ch.sign(p) == twelfth]}
    formed = not any(flanks.values())
    kend_moon = [p for p in cons if c.house_from(ch.sign(p), ms) in (4, 7, 10)]
    kend_lagna = [p for p in cons if c.house_from(ch.sign(p), ch.lagna) in (1, 4, 7, 10)]
    moon_kendra = c.house_from(ms, ch.lagna) in (1, 4, 7, 10)
    asp_by = [p for p in ("Mercury", "Venus", "Jupiter") if c.aspects_sign(p, ch.sign(p), ms)]
    cancels = [
        rule("planet_in_kendra_from_moon", "A planet (Sun and nodes excluded unless options say otherwise) in a kendra from the Moon", "classical", bool(kend_moon), planets=kend_moon),
        rule("planet_in_kendra_from_lagna", "A planet in a kendra from the lagna (BPHS wording 'in an angle from the Ascendant')", "classical", bool(kend_lagna), planets=kend_lagna),
        rule("moon_in_kendra_aspected_by_benefic", "Moon in a kendra from lagna and aspected by Mercury, Venus or Jupiter", "classical", moon_kendra and bool(asp_by), aspected_by=asp_by),
        rule("moon_in_kendra", "Moon in a kendra from the lagna (alone)", "tradition", moon_kendra),
        rule("moon_strong_sign", "Moon in its own or exaltation sign (Cancer, Taurus)", "popular", ms in (3, 1)),
        rule("jupiter_or_venus_aspects_moon", "Jupiter or Venus aspecting the Moon", "popular", any(c.aspects_sign(p, ch.sign(p), ms) for p in ("Jupiter", "Venus"))),
    ]
    return {"dosha": "kemadruma", "present": formed, "formed_by_definition": formed, "status": _status(formed, cancels), "moon_sign": c.SIGNS_EN[ms],
            "flanks_checked": flanks, "planets_counted": cons, "options": {"count_nodes": count_nodes, "sun_counts": sun_counts},
            "cancellations": cancels, "definition_tier": "classical",
            "note": "Definition follows BPHS as published in English translation (Sun excluded; nodes conventionally not counted; verse number not verified in this build). "
                    "Most charts that meet the bare definition also meet a cancellation; classical texts describe poverty and isolation for the uncancelled yoga, "
                    "which is a textual claim and is not endorsed here."}


# ------------------------------------------------------------------ Gandmool & Gandanta
# Per-pada results by Moon nakshatra. variant_a follows the Santhanam/Rath-style list; variant_b a second published compilation. None = not available in either.
GANDMOOL_PADA: dict[int, dict[str, Any]] = {
    0: {"a": ["danger to father", "happiness", "ministerial status", "kingly status"], "b": None},
    8: {"a": ["no dosha", "loss of wealth", "danger to mother", "danger to father"],
        "b": ["some loss of wealth", "harm to brother, some wealth loss to parents", "harm to mother and father", "harm to father"]},
    9: {"a": ["danger to mother", "danger to father", "happiness", "gain of wealth and knowledge"],
        "b": ["harm to mother and father", "harm to mother", "loss of wealth", "mixed: comforts and some wealth loss"]},
    17: {"a": ["danger to elder brother", "danger to younger brother", "danger to mother", "danger to father"], "b": None},
    18: {"a": ["danger to father", "danger to mother", "loss of wealth", "auspicious"], "b": None},
    26: {"a": ["kingly status", "ministerial status", "gain of wealth and happiness", "many adversities"], "b": None},
}
GANDMOOL_NOTES = {
    18: "Moola list is the commonly printed one but was not cross-verified against a primary text in this build.",
    8: "Ashlesha, Magha, Jyeshtha: variant lists differ; one author (Rath) gives different results for some padas, which are not reproduced.",
}
JUNCTIONS = [(0.0, "Revati/Ashwini (Pisces-Aries)"), (120.0, "Ashlesha/Magha (Cancer-Leo)"), (240.0, "Jyeshtha/Moola (Scorpio-Sagittarius)")]
# (before, after) in degrees from the junction point
GANDANTA_WIDTH = {"wide": (10.0 / 3.0, 10.0 / 3.0), "narrow": (5.0 / 60.0 * 40.0 / 3.0, 3.0 / 60.0 * 40.0 / 3.0), "nakshatra": (2.0 / 60.0 * 40.0 / 3.0, 2.0 / 60.0 * 40.0 / 3.0)}


def gandanta_of_longitude(lon: float) -> dict[str, Any]:
    """Which Gandanta level (wide pada-based 3deg20', narrow 5+3 ghatikas, nakshatra 2+2 ghatikas) a sidereal longitude falls in."""
    lon %= 360.0
    best = None
    for j, name in JUNCTIONS:
        d = ((lon - j + 180.0) % 360.0) - 180.0  # signed distance from the junction point (negative = before)
        if best is None or abs(d) < abs(best[0]):
            best = (d, name)
    d, name = best  # type: ignore[misc]
    levels = {k: (-b <= d < 0) or (0 <= d < a) for k, (b, a) in GANDANTA_WIDTH.items()}
    return {"in_gandanta": levels["wide"], "levels": levels, "junction": name, "signed_distance_deg": round(d, 4),
            "side": "before_junction (water sign end)" if d < 0 else "after_junction (fire sign start)"}


def gandmool(ch: c.Chart) -> dict[str, Any]:
    warn = _warn_degrees(ch, True)
    moon = ch.planets["Moon"]
    ni = c.nak_info(moon.lon)
    idx = ni["index"]
    is_gm = idx in c.GANDMOOL_NAKS
    g = gandanta_of_longitude(moon.lon)
    tbl = GANDMOOL_PADA.get(idx)
    out: dict[str, Any] = {"dosha": "gandmool", "present": is_gm, "status": "moon_in_gandmool_nakshatra" if is_gm else "absent", "moon": {"longitude": round(moon.lon, 4), **ni},
                           "gandanta_of_moon": g, "definition_tier": "tradition", "warnings": warn}
    if is_gm and tbl:
        out["pada_results"] = {"variant_a": tbl["a"][ni["pada"] - 1], "variant_b": tbl["b"][ni["pada"] - 1] if tbl["b"] else None,
                               "all_padas_variant_a": tbl["a"], "note": GANDMOOL_NOTES.get(idx)}
    out["note"] = ("Gandmool = Moon in Ashwini, Ashlesha, Magha, Jyeshtha, Moola or Revati. Results are listed per pada from published compilations that disagree; "
                   "they are textual statements about family members and are not predictions. Gandanta (the junction itself) is checked separately and at three widths.")
    return out


def gandanta_scan(ch: c.Chart) -> dict[str, Any]:
    """Gandanta check for lagna and all nine grahas, at wide / narrow / nakshatra width."""
    rows = []
    lagna_lon = ch.lagna * 30 + ch.lagna_deg
    for name, lon in [("Lagna", lagna_lon)] + [(p, ch.planets[p].lon) for p in c.PLANETS]:
        g = gandanta_of_longitude(lon)
        if g["in_gandanta"]:
            rows.append({"body": name, "longitude": round(lon % 360, 4), "sign": c.SIGNS_EN[int(lon % 360 // 30)], **g})
    return {"dosha": "gandanta", "bodies_in_gandanta": rows, "present": bool(rows), "widths_deg": {k: [round(v[0], 4), round(v[1], 4)] for k, v in GANDANTA_WIDTH.items()},
            "definition_tier": "tradition", "warnings": _warn_degrees(ch, True),
            "note": "wide = last/first 3deg20' (one pada) of the three water-to-fire junctions; narrow = last 5 ghatikas before and first 3 after the junction (about 1deg07' + 0deg40'); "
                    "nakshatra = 2 ghatikas on each side. Lagna Gandanta is very time-sensitive."}


# ------------------------------------------------------------------ Sade Sati / Dhaiya
def _phase(moon_sign: int, saturn_sign: int) -> Optional[str]:
    h = c.house_from(saturn_sign, moon_sign)
    return SS_PHASES.get(h) or OTHER_PHASES.get(h)


def sade_sati_status(moon_sign: int, on: date, ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    sat = A.saturn_sign_series(on, on, ayanamsa)[0][1]
    ph = _phase(moon_sign, sat)
    nxt = None
    horizon = min(on + timedelta(days=366 * 8), date(A.MAX_YEAR, 12, 31))
    series = A.saturn_sign_series(on + timedelta(days=1), horizon, ayanamsa) if on < horizon else []
    for d, s in series:
        if _phase(moon_sign, s) != ph:
            nxt = {"date": d.isoformat(), "saturn_sign": c.SIGNS_EN[s], "phase_then": _phase(moon_sign, s)}
            break
    return {"dosha": "sade_sati", "date": on.isoformat(), "moon_sign": c.SIGNS_EN[moon_sign], "saturn_sign": c.SIGNS_EN[sat], "saturn_house_from_moon": c.house_from(sat, moon_sign),
            "phase": ph, "in_sade_sati": ph in SS_PHASES.values() if ph else False, "next_phase_change_within_8y": nxt, "definition_tier": "tradition",
            "note": "Saturn transiting the 12th, 1st and 2nd signs from the natal Moon (about 7.5 years); the 4th and 8th are called Dhaiya/Kantaka and Ashtama Shani (about 2.5 years each). "
                    "Dates are sign ingress by whole-sign Saturn, so retrograde re-entries are real and are shown."}


def sade_sati_timeline(moon_sign: int, start: date, end: date, ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    if end < start:
        raise DoshaError("end must be on or after start")
    if (end - start).days > 366 * 100:
        raise DoshaError("range too long: max 100 years")
    series = A.saturn_sign_series(start, end, ayanamsa)
    periods: list[dict[str, Any]] = []
    for d, s in series:
        ph = _phase(moon_sign, s)
        if periods and periods[-1]["phase"] == ph and periods[-1]["saturn_sign_idx"] == s:
            periods[-1]["end"] = d
        else:
            periods.append({"phase": ph, "saturn_sign_idx": s, "start": d, "end": d})
    cycles: list[dict[str, Any]] = []
    for p in periods:
        if p["phase"] in SS_PHASES.values():
            if cycles and (p["start"] - cycles[-1]["_end"]).days <= 730:
                cycles[-1]["_end"] = p["end"]
                cycles[-1]["periods"].append(p)
            else:
                cycles.append({"_start": p["start"], "_end": p["end"], "periods": [p]})

    def fmt(p: dict[str, Any]) -> dict[str, Any]:
        return {"phase": p["phase"], "saturn_sign": c.SIGNS_EN[p["saturn_sign_idx"]], "start": p["start"].isoformat(), "end": p["end"].isoformat()}

    return {"dosha": "sade_sati_timeline", "moon_sign": c.SIGNS_EN[moon_sign], "range": [start.isoformat(), end.isoformat()],
            "cycles": [{"start": cy["_start"].isoformat(), "end": cy["_end"].isoformat(), "years": round((cy["_end"] - cy["_start"]).days / 365.25, 2),
                        "periods": [fmt(p) for p in cy["periods"]]} for cy in cycles],
            "dhaiya_and_ashtama": [fmt(p) for p in periods if p["phase"] in OTHER_PHASES.values()],
            "notes": ["First/last cycles can be cut off by the requested range.", "A cycle merges re-entries separated by less than 2 years (retrograde dips back out of the 12th sign)."],
            "definition_tier": "tradition"}


# ------------------------------------------------------------------ Mangal comparison (two charts)
def compare_mangal(a: c.Chart, b: c.Chart, houses: str = "six", references: tuple[str, ...] = ("lagna", "moon", "venus")) -> dict[str, Any]:
    ma, mb = mangal_dosha(a, houses, references), mangal_dosha(b, houses, references)
    both = ma["present"] and mb["present"]
    return {"dosha": "mangal_comparison", "a": {"present": ma["present"], "status": ma["status"], "triggered_from": ma["triggered_from"]},
            "b": {"present": mb["present"], "status": mb["status"], "triggered_from": mb["triggered_from"]},
            "both_have_dosha": both, "only_one_has_dosha": ma["present"] != mb["present"], "neither_has_dosha": not (ma["present"] or mb["present"]),
            "dosha_samya_rule": {"tier": "tradition", "text": "When both horoscopes carry comparable Kuja dosha the two are traditionally said to balance (dosha-samya); "
                                 "'comparable' is not defined consistently: some require the same house, some the same strength, some only both present.",
                                 "same_dosha_houses_from_lagna": ma["references"][0]["mars_house_from_reference"] == mb["references"][0]["mars_house_from_reference"] if "lagna" in references else None},
            "details": {"a": ma, "b": mb},
            "note": "Ashtakoota doshas (Nadi, Bhakoot, Gana) are handled by the Matching MCP and are not computed here."}


# ------------------------------------------------------------------ scan
def scan_doshas(ch: c.Chart, mangal_houses: str = "six", ks_method: str = "degree", conj_method: str = "sign", orb_deg: float = 10.0) -> dict[str, Any]:
    m = mangal_dosha(ch, mangal_houses)
    k = kala_sarpa(ch, ks_method)
    cd = conjunction_doshas(ch, conj_method, orb_deg)
    p = pitra_dosha(ch)
    ke = kemadruma(ch)
    g = gandmool(ch)
    gs = gandanta_scan(ch)
    summary = [
        {"id": "mangal", "status": m["status"], "tier": m["definition_tier"], "detail": f"Mars triggers from {m['triggered_from']}" if m["present"] else None},
        {"id": "kala_sarpa", "status": k["status"], "tier": k["definition_tier"], "detail": k["type_by_rahu_house"]},
        *[{"id": i["id"], "status": "present" if i["present"] else "absent", "tier": i["tier"], "detail": None} for i in cd["items"]],
        {"id": "pitra_indicators", "status": p["status"], "tier": p["definition_tier"], "detail": f"{p['indicators_found']} indicator(s)" if p["present"] else None},
        {"id": "kemadruma", "status": ke["status"], "tier": ke["definition_tier"], "detail": None},
        {"id": "gandmool", "status": g["status"], "tier": g["definition_tier"], "detail": g["moon"]["name"] if g["present"] else None},
        {"id": "gandanta", "status": "present" if gs["present"] else "absent", "tier": gs["definition_tier"], "detail": [r["body"] for r in gs["bodies_in_gandanta"]] or None},
    ]
    return {"summary": summary, "present_ids": [s["id"] for s in summary if s["status"] != "absent"],
            "details": {"mangal": m, "kala_sarpa": k, "conjunction_doshas": cd, "pitra": p, "kemadruma": ke, "gandmool": g, "gandanta": gs},
            "warnings": _warn_degrees(ch, True) + ([ch.meta["warning"]] if ch.meta.get("warning") else []),
            "note": "A present dosha is a placement fact with a tiered source, not a prediction. Sade Sati is date-dependent: use sade_sati_status. Remedies live in the remedies MCP; Ashtakoota in the Matching MCP."}


def sensitivity(state: A.ChartState, window_minutes: int = 30, step_minutes: int = 5) -> dict[str, Any]:
    if state.is_manual:
        raise DoshaError("birth_time_sensitivity needs birth data, not a manual chart")
    if not (1 <= step_minutes <= window_minutes <= 240):
        raise DoshaError("need 1 <= step_minutes <= window_minutes <= 240")
    base = {s["id"]: s["status"] for s in scan_doshas(A.build_chart(state))["summary"]}
    flips: dict[str, list[dict[str, Any]]] = {}
    shift = -window_minutes
    while shift <= window_minutes:
        if shift != 0:
            cur = {s["id"]: s["status"] for s in scan_doshas(A.build_chart(state, shift))["summary"]}
            for k, v in cur.items():
                if v != base[k]:
                    flips.setdefault(k, []).append({"shift_minutes": shift, "status": v})
        shift += step_minutes
    return {"window_minutes": window_minutes, "step_minutes": step_minutes, "base_status": base, "changes": flips,
            "stable_ids": [k for k in base if k not in flips],
            "note": "Doshas listed under 'changes' flip within the birth-time uncertainty: treat them as unconfirmed until the birth time is rectified."}
