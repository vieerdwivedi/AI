"""Rule checks on positions the USER supplies (zodiac signs 1-12 or sidereal longitudes 0-360).

The Remedies server has no ephemeris and never computes a chart. These functions only apply the rules recorded in rm_doshas / rm_research
to given positions, report every variant of a rule that sources disagree on, and say which cancellations were and were not tested.
Pure functions: no MCP dependency, no I/O.
"""

from __future__ import annotations

from typing import Any

import rm_doshas as D
import rm_grahas as G
import rm_research as RS
from rm_util import slug

# ------------------------------------------------------------------ input parsing
_POINT_EXTRA = {"northnode": "rahu", "southnode": "ketu", "dragonshead": "rahu", "dragonstail": "ketu",
                "lagna": "lagna", "ascendant": "lagna", "asc": "lagna", "lagnam": "lagna", "ascendent": "lagna"}
ACCEPTED_POINTS = "lagna (ascendant), surya (sun), candra (moon), mangala (mars), budha (mercury), guru (jupiter), sukra (venus), sani (saturn), rahu, ketu"

_SIGN_BY_SLUG: dict[str, int] = {}
for _i, _n in enumerate(D.SIGNS):
    _SIGN_BY_SLUG[slug(_n)] = _i + 1
for _k, _v in D.SIGN_ALIASES.items():
    _SIGN_BY_SLUG[slug(_k)] = _v
_SIGN_BY_SLUG.update({slug(k): v for k, v in {"mesa": 1, "vrishabh": 2, "mithun": 3, "kark": 4, "sinh": 5, "kanya": 6, "vrischik": 8, "vrishchik": 8, "makar": 10, "kumb": 11, "meen": 12}.items()})


def canon_point(name: str) -> str:
    """'Saturn', 'Shani', 'sani' -> 'sani'; 'ascendant' -> 'lagna'. Raises ValueError for anything else."""
    s = slug(str(name))
    if s in _POINT_EXTRA:
        return _POINT_EXTRA[s]
    if s in G.GRAHA_BY_ID:
        return s
    raise ValueError(f"unknown point {name!r}; accepted: {ACCEPTED_POINTS}")


def parse_sign(value: Any) -> int:
    """1-12, '7', 'Libra', 'tula', 'Lib' -> 1..12."""
    if isinstance(value, bool):
        raise ValueError(f"not a sign: {value!r}")
    if isinstance(value, (int, float)) and float(value).is_integer() and 1 <= int(value) <= 12:
        return int(value)
    if isinstance(value, str):
        t = value.strip()
        if t.isdigit() and 1 <= int(t) <= 12:
            return int(t)
        s = slug(t)
        if s in _SIGN_BY_SLUG:
            return _SIGN_BY_SLUG[s]
        low = t.lower()
        if len(low) >= 3:
            hits = {i + 1 for i, n in enumerate(D.SIGNS) if n.lower().startswith(low)}
            if len(hits) == 1:
                return hits.pop()
    raise ValueError(f"not a zodiac sign: {value!r} (use 1-12 with 1 = Aries / Mesha, or an English or Sanskrit sign name)")


def parse_longitude(value: Any) -> float:
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"not a longitude: {value!r}") from None
    if not (0.0 <= x < 360.0):
        raise ValueError(f"longitude must be in [0, 360): {value!r}")
    return x


def positions(signs: dict | None, longitudes: dict | None) -> tuple[dict[str, int], dict[str, float]]:
    """Merge sign and longitude inputs into {point: sign} and {point: longitude}. Longitudes win and must agree with any sign given."""
    sg: dict[str, int] = {}
    lon: dict[str, float] = {}
    for k, v in (signs or {}).items():
        sg[canon_point(k)] = parse_sign(v)
    for k, v in (longitudes or {}).items():
        key = canon_point(k)
        x = parse_longitude(v)
        s = int(x // 30) + 1
        if key in sg and sg[key] != s:
            raise ValueError(f"{k}: sign {D.SIGNS[sg[key] - 1]} contradicts longitude {x} (which is in {D.SIGNS[s - 1]})")
        lon[key] = x
        sg[key] = s
    return sg, lon


def house_from(ref_sign: int, sign: int) -> int:
    return (sign - ref_sign) % 12 + 1


def sign_name(n: int) -> str:
    return D.SIGNS[n - 1]


def _ord(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def ang_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def _missing(sg: dict, need: list[str], any_of: list[str] | None = None) -> dict | None:
    miss = [n for n in need if n not in sg]
    if any_of and not any(n in sg for n in any_of):
        miss.append("one of: " + ", ".join(any_of))
    if miss:
        return {"error": "missing positions: " + "; ".join(miss), "needs": need + (["one of: " + ", ".join(any_of)] if any_of else []), "accepted_points": ACCEPTED_POINTS}
    return None


def _named(sg: dict) -> dict:
    return {k: sign_name(v) for k, v in sg.items()}


# ------------------------------------------------------------------ Mangala dosha
_MARS_JUPITER_SIGNS = {9, 12}       # Sagittarius, Pisces
_MERCURY_SIGNS = {3, 6}             # Gemini, Virgo
_JUP_ASPECT_OFFSETS = {4, 6, 8}     # 5th, 7th, 9th sign from Jupiter (whole-sign aspect)


def eval_mangala(sg: dict, lon: dict, partner_is_manglik: bool | None = None, **_: Any) -> dict:
    err = _missing(sg, ["mangala"], any_of=["lagna", "candra", "sukra"])
    if err:
        return err
    mars = sg["mangala"]
    per_ref: dict[str, dict] = {}
    for ref in ("lagna", "candra", "sukra"):
        if ref in sg:
            h = house_from(sg[ref], mars)
            per_ref[ref] = {"reference_sign": sign_name(sg[ref]), "mars_house": h,
                            "in_five_house_set_1_4_7_8_12": h in D.MANGAL_HOUSES_STRICT, "in_six_house_set_1_2_4_7_8_12": h in D.MANGAL_HOUSES_EXTENDED}

    def met(refs: tuple[str, ...], key: str):
        have = [r for r in refs if r in per_ref]
        return any(per_ref[r][key] for r in have) if have else None

    five, six = "in_five_house_set_1_4_7_8_12", "in_six_house_set_1_2_4_7_8_12"
    variants = {
        "Lagna only, five houses (North Indian count)": met(("lagna",), five),
        "Lagna only, six houses (South Indian count)": met(("lagna",), six),
        "Lagna and Moon, six houses": met(("lagna", "candra"), six),
        "Lagna, Moon and Venus, six houses (widest popular rule; the main result)": met(("lagna", "candra", "sukra"), six),
    }
    main = met(("lagna", "candra", "sukra"), six)

    canc: list[dict] = []
    canc.append({"condition": "Mars in its own sign (Aries, Scorpio) or exalted (Capricorn)", "met": mars in D.MARS_OWN_OR_EXALTED_SIGNS, "mars_sign": sign_name(mars)})
    canc.append({"condition": "Mars in a sign of Jupiter (Sagittarius, Pisces)", "met": mars in _MARS_JUPITER_SIGNS, "mars_sign": sign_name(mars)})
    if "guru" in sg:
        off = (mars - sg["guru"]) % 12
        canc.append({"condition": "Mars conjunct Jupiter, or aspected by Jupiter (sign-based: Jupiter's 5th, 7th, 9th sign)",
                     "met": off == 0 or off in _JUP_ASPECT_OFFSETS, "detail": "same sign" if off == 0 else f"Mars is in the {_ord(off + 1)} sign from Jupiter"})
    else:
        canc.append({"condition": "Mars conjunct Jupiter, or aspected by Jupiter", "met": None, "detail": "not tested: Jupiter not supplied"})
    if "lagna" in sg:
        h = per_ref["lagna"]["mars_house"]
        canc.append({"condition": "Mars in the 2nd house from the Lagna in Gemini or Virgo", "met": h == 2 and mars in _MERCURY_SIGNS})
    else:
        canc.append({"condition": "Mars in the 2nd house from the Lagna in Gemini or Virgo", "met": None, "detail": "not tested: Lagna not supplied"})
    if partner_is_manglik is None:
        canc.append({"condition": "Both partners have the dosha", "met": None, "detail": "not tested: pass partner_is_manglik=true/false after checking the partner's chart the same way"})
    else:
        canc.append({"condition": "Both partners have the dosha", "met": bool(partner_is_manglik)})
    tested_met = [c["condition"] for c in canc if c["met"] is True]
    untested = [c["condition"] for c in canc if c["met"] is None]

    if main is None:
        verdict = "inputs_incomplete"
    elif not main:
        verdict = "rule_not_met"
    elif tested_met:
        verdict = "rule_met_but_a_tested_cancellation_applies"
    else:
        verdict = "rule_met_no_tested_cancellation_found"
    plain = {
        "rule_not_met": "Mars is not in a dosha house from any reference you supplied, under the widest popular rule. Nothing further to test for this label.",
        "rule_met_but_a_tested_cancellation_applies": "The popular rule is met, but at least one recognised cancellation also applies (" + "; ".join(tested_met) + "). Many practitioners would not treat this as an operative dosha.",
        "rule_met_no_tested_cancellation_found": "The popular rule is met and none of the cancellations this server can test applies. Other cancellations exist that it cannot test (see cancellations_not_tested_by_this_server); a finding is incomplete until they are checked.",
        "inputs_incomplete": "Not enough references supplied.",
    }[verdict]
    return {"rule": D.DOSHA_BY_ID["mangala-dosha"]["rule"], "per_reference": per_ref, "rule_met_by_variant": variants, "main_result_rule_met": main,
            "cancellations_tested": canc, "cancellations_met": tested_met, "cancellations_untested_for_lack_of_input": untested,
            "cancellations_not_tested_by_this_server": ["7th lord in a kendra", "Chandra-Maṅgala yoga in a good house", "strong 7th lord with a strong Venus", "further house/sign-specific exceptions", "age rule (disputed)"],
            "verdict": verdict, "plain_language": plain,
            "note": "References not supplied (Lagna, Moon, Venus) are simply left out, so the result can only become 'met' with more references, never 'less met'. Supply all three for the widest rule."}


# ------------------------------------------------------------------ Kala-sarpa
_KS_PLANETS = ["surya", "candra", "mangala", "budha", "guru", "sukra", "sani"]


def eval_kala_sarpa(sg: dict, lon: dict, **_: Any) -> dict:
    err = _missing(sg, _KS_PLANETS + ["rahu"])
    if err:
        return err
    rs = sg["rahu"]
    ks = (rs - 1 + 6) % 12 + 1
    warnings: list[str] = []
    if "ketu" in sg and sg["ketu"] != ks:
        warnings.append(f"Ketu was given in {sign_name(sg['ketu'])} but must be opposite Rahu ({sign_name(ks)}); Rahu was used and Ketu ignored.")
    use_lon = all(p in lon for p in _KS_PLANETS + ["rahu"])
    in_node_sign = [p for p in _KS_PLANETS if sg[p] in (rs, ks)]
    out: dict[str, Any] = {"rule": D.DOSHA_BY_ID["kala-sarpa-dosha"]["rule"], "mode": "longitude" if use_lon else "sign_only",
                           "rahu_sign": sign_name(rs), "ketu_sign": sign_name(ks), "planets_in_a_node_sign": in_node_sign}
    status: str
    direction: str | None = None
    ambiguous: list[str] = []
    if use_lon:
        rahu = lon["rahu"]
        ketu = (rahu + 180.0) % 360.0
        fwd = [p for p in _KS_PLANETS if (lon[p] - rahu) % 360.0 <= 180.0]
        rev = [p for p in _KS_PLANETS if (lon[p] - ketu) % 360.0 <= 180.0]
        out["planets_between_rahu_and_ketu_forward"] = fwd
        out["planets_between_ketu_and_rahu_forward"] = rev
        if len(fwd) == 7:
            direction = "Rahu to Ketu (the usual Kāla-sarpa direction)"
        elif len(rev) == 7:
            direction = "Ketu to Rahu (called Kāla-amṛta on one site)"
        if direction:
            status = "full" if not in_node_sign else "partial_planet_conjunct_a_node_sign"
        else:
            best = max(len(fwd), len(rev))
            if best == 6:
                outside = [p for p in _KS_PLANETS if p not in (fwd if len(fwd) == 6 else rev)]
                out["planet_outside"] = outside
                status = "near_miss_one_planet_outside"
            else:
                status = "not_met"
    else:
        offs = {p: (sg[p] - rs) % 12 for p in _KS_PLANETS}
        n_fwd = sum(1 for o in offs.values() if 1 <= o <= 5)
        n_rev = sum(1 for o in offs.values() if 7 <= o <= 11)
        n_node = sum(1 for o in offs.values() if o in (0, 6))
        if n_fwd and n_rev:
            if min(n_fwd, n_rev) == 1 and n_fwd + n_rev + n_node == 7:
                status = "near_miss_one_planet_outside"
                out["planet_outside"] = [p for p, o in offs.items() if (1 <= o <= 5 if n_fwd == 1 else 7 <= o <= 11)]
            else:
                status = "not_met"
        elif n_node:
            status = "undetermined_needs_degrees"
            ambiguous = in_node_sign
            if n_fwd or n_rev:
                direction = "Rahu to Ketu (if the node-sign planets sit inside)" if n_fwd else "Ketu to Rahu (if the node-sign planets sit inside)"
        else:
            status = "full"
            direction = "Rahu to Ketu (the usual Kāla-sarpa direction)" if n_fwd else "Ketu to Rahu (called Kāla-amṛta on one site)"
    out["status"] = status
    out["direction"] = direction
    if ambiguous:
        out["needs_degrees_for"] = ambiguous
    if "lagna" in sg:
        h = house_from(sg["lagna"], rs)
        out["rahu_house_from_lagna"] = h
        out["modern_named_type_if_the_rule_holds"] = D.KALA_SARPA_TYPES[h] + " (a modern convention keyed to Rahu's house)"
        out["lagna_inside_the_span"] = None if not use_lon else (0 <= (lon["lagna"] - lon["rahu"]) % 360.0 <= 180.0 if "lagna" in lon else None)
    plain = {"full": "All seven planets lie between the nodes with none sharing a node's sign: the full (poorṇa) form under the usual rule.",
             "partial_planet_conjunct_a_node_sign": "All seven lie between the nodes, but at least one shares Rahu's or Ketu's sign: the partial (aṃśika) form, which some practitioners treat as broken or cancelled and others still count.",
             "near_miss_one_planet_outside": "Six of seven planets lie in one half and one sits just outside. Strict readers say 'not met'; some accept this as a partial form.",
             "not_met": "The planets lie on both sides of the Rahu-Ketu axis. The rule is not met.",
             "undetermined_needs_degrees": "A planet shares a node's sign, so its exact degree decides whether it is inside or outside. Pass longitudes (sidereal degrees) to settle this."}[status]
    out["plain_language"] = plain
    if warnings:
        out["warnings"] = warnings
    out["note"] = ("Classical basis is weak or absent (see get_dosha). Whether the 'reverse' half counts, and whether a node-conjunct planet breaks it, vary by source; both are reported rather than decided. "
                   "Cancellations such as a strong benefic aspecting the axis are NOT tested.")
    return out


# ------------------------------------------------------------------ Sade-sati / Dhaiya
def eval_sade_sati(sg: dict, lon: dict, **_: Any) -> dict:
    err = _missing(sg, ["candra", "sani"])
    if err:
        return err
    m, s = sg["candra"], sg["sani"]
    off = (s - m) % 12
    table = {11: ("sade_sati_rising", "Saturn in the 12th from the Moon: the first of three Sāḍhe-sātī phases (about 2.5 years)"),
             0: ("sade_sati_peak", "Saturn in the Moon sign: the middle phase of Sāḍhe-sātī (about 2.5 years)"),
             1: ("sade_sati_setting", "Saturn in the 2nd from the Moon: the last Sāḍhe-sātī phase (about 2.5 years)"),
             3: ("dhaiya_4th", "Saturn in the 4th from the Moon: Dhaiyā (Ardhāṣṭama / Kaṇṭaka Śani), about 2.5 years"),
             7: ("dhaiya_8th", "Saturn in the 8th from the Moon: Dhaiyā (Aṣṭama Śani), about 2.5 years")}
    if off in table:
        status, text = table[off]
    elif off == 9:
        status, text = "listed_by_one_source_only_10th", "Saturn in the 10th from the Moon: not part of the core rule; one practitioner page lists it as a further 'kaṇṭaka' position."
    else:
        status, text = "none", "Saturn is not in the 12th, 1st, 2nd, 4th or 8th sign from the Moon: neither Sāḍhe-sātī nor Dhaiyā applies on the core rule."
    nm = lambda o: sign_name((m - 1 + o) % 12 + 1)  # noqa: E731
    out = {"rule": D.DOSHA_BY_ID["sade-sati"]["rule"], "moon_sign": sign_name(m), "saturn_sign": sign_name(s), "saturn_sign_counted_from_moon": off + 1,
           "status": status, "plain_language": text,
           "signs_for_this_moon": {"sade_sati_rising_12th": nm(11), "sade_sati_peak_1st": nm(0), "sade_sati_setting_2nd": nm(1), "dhaiya_4th": nm(3), "dhaiya_8th": nm(7), "extra_10th_one_source": nm(9)},
           "context": "Saturn's circuit takes about 29.5 years, so Sāḍhe-sātī (7.5 years) covers roughly a quarter of any life and recurs about once per circuit. It happens to everyone.",
           "note": "Saturn's retrograde motion can carry it back into a sign, splitting a phase in two. Use the transit server (mcp/transit) for Saturn's actual sign and ingress dates; this server only applies the rule to the signs you give."}
    return out


# ------------------------------------------------------------------ Guru-Chandala and Grahan
def _orb(lon: dict, a: str, b: str) -> float | None:
    return round(ang_diff(lon[a], lon[b]), 2) if a in lon and b in lon else None


def eval_guru_chandala(sg: dict, lon: dict, orb_degrees: float = 10.0, **_: Any) -> dict:
    err = _missing(sg, ["guru", "rahu"])
    if err:
        return err
    g, r = sg["guru"], sg["rahu"]
    k = (r - 1 + 6) % 12 + 1
    conj_r = g == r
    out = {"rule": D.DOSHA_BY_ID["guru-chandala"]["rule"], "jupiter_sign": sign_name(g), "rahu_sign": sign_name(r),
           "jupiter_conjunct_rahu_same_sign": conj_r, "orb_degrees": _orb(lon, "guru", "rahu"),
           "variants": {"Jupiter conjunct Ketu (same sign)": g == k, "Jupiter aspects Rahu by sign (5th/7th/9th)": ((r - g) % 12) in _JUP_ASPECT_OFFSETS}}
    if out["orb_degrees"] is not None and conj_r:
        out["orb_note"] = f"within the {orb_degrees}° orb you chose" if out["orb_degrees"] <= orb_degrees else f"same sign but wider than the {orb_degrees}° orb you chose"
    out["status"] = "rule_met" if conj_r else "rule_not_met"
    out["plain_language"] = ("Jupiter and Rahu share a sign: the simple rule is met." if conj_r else "Jupiter and Rahu are in different signs: the simple rule is not met (see the variants for the Ketu and aspect readings).")
    out["note"] = "A name for a planetary combination, not a judgement of character; classical basis is low (see get_dosha)."
    return out


def eval_grahan(sg: dict, lon: dict, orb_degrees: float = 10.0, **_: Any) -> dict:
    err = _missing(sg, ["rahu"], any_of=["surya", "candra"])
    if err:
        return err
    r = sg["rahu"]
    k = (r - 1 + 6) % 12 + 1
    hits = []
    for lum in ("surya", "candra"):
        if lum in sg:
            for node, nsign in (("rahu", r), ("ketu", k)):
                if sg[lum] == nsign:
                    ent = {"luminary": lum, "node": node, "sign": sign_name(nsign)}
                    if lum in lon and "rahu" in lon:
                        nl = lon["rahu"] if node == "rahu" else (lon["rahu"] + 180.0) % 360.0
                        ent["orb_degrees"] = round(ang_diff(lon[lum], nl), 2)
                        ent["within_chosen_orb"] = ent["orb_degrees"] <= orb_degrees
                    hits.append(ent)
    out = {"rule": D.DOSHA_BY_ID["grahan-dosha"]["rule"], "conjunctions": hits, "status": "rule_met" if hits else "rule_not_met",
           "plain_language": ("The Sun or Moon shares a sign with a node: the simple rule is met." if hits else "Neither luminary shares a sign with Rahu or Ketu: the simple rule is not met."),
           "note": "A chart combination, not a birth during an actual eclipse (that is a separate BPHS category; see evaluate_birth_shanti)."}
    return out


def eval_pitra(sg: dict, lon: dict, **_: Any) -> dict:
    return {"evaluable": False, "plain_language": "No single agreed rule exists for Pitṛ doṣa, so this server does not test it. See get_dosha('pitra-dosha') for the formulations and what is traditionally prescribed.",
            "formulations_seen": D.DOSHA_BY_ID["pitra-dosha"]["rule"]}


EVALUATORS = {"mangala-dosha": eval_mangala, "kala-sarpa-dosha": eval_kala_sarpa, "sade-sati": eval_sade_sati, "guru-chandala": eval_guru_chandala,
              "grahan-dosha": eval_grahan, "pitra-dosha": eval_pitra}

DOSHA_INPUTS = {
    "mangala-dosha": {"needs": ["mangala (Mars)", "at least one of: lagna, candra (Moon), sukra (Venus)"], "optional": ["guru (Jupiter)", "partner_is_manglik (true/false)"],
                      "example": {"dosha": "mangala-dosha", "signs": {"lagna": "Gemini", "mangala": 8, "candra": "Leo", "sukra": 2, "guru": "Cancer"}}},
    "kala-sarpa-dosha": {"needs": ["surya", "candra", "mangala", "budha", "guru", "sukra", "sani", "rahu (Ketu is derived)"], "optional": ["lagna (for the named type)", "longitudes instead of signs for an exact answer"],
                         "example": {"dosha": "kala-sarpa-dosha", "longitudes": {"rahu": 10.5, "surya": 40.0, "candra": 75.2, "mangala": 100.0, "budha": 52.0, "guru": 120.4, "sukra": 33.3, "sani": 150.0}}},
    "sade-sati": {"needs": ["candra (natal Moon sign)", "sani (Saturn's sign now, from your transit source)"], "optional": [], "example": {"dosha": "sade-sati", "signs": {"candra": "Capricorn", "sani": "Aquarius"}}},
    "guru-chandala": {"needs": ["guru", "rahu"], "optional": ["longitudes for the orb", "orb_degrees"], "example": {"dosha": "guru-chandala", "signs": {"guru": "Libra", "rahu": "Libra"}}},
    "grahan-dosha": {"needs": ["rahu", "at least one of: surya, candra"], "optional": ["longitudes for the orb"], "example": {"dosha": "grahan-dosha", "signs": {"surya": 5, "candra": 9, "rahu": 5}}},
    "pitra-dosha": {"needs": [], "optional": [], "example": None},
}


# ------------------------------------------------------------------ birth-time śānti checks
_JUNCTION_BY_LON = {j["longitude"]: j for j in RS.GANDANTA_JUNCTIONS}


def _inside(lon_deg: float, junction: float, before_gh: float, after_gh: float) -> tuple[bool, float]:
    """Signed distance d (degrees) from the junction, and whether it lies within [-before, +after] ghatikas."""
    d = ((lon_deg - junction + 180.0) % 360.0) - 180.0
    return (-before_gh * RS.GHATIKA_DEG <= d <= after_gh * RS.GHATIKA_DEG), d


def eval_birth_shanti(moon_longitude: float, is_daytime: bool | None = None, tithi: int | None = None, bhadra_karana: bool | None = None,
                      sankranti: bool | None = None, eclipse: bool | None = None, shanti_rows: list[dict] | None = None) -> dict:
    lon = parse_longitude(moon_longitude)
    idx = int(lon // RS.NAKSHATRA_SPAN_DEG)
    into = lon - idx * RS.NAKSHATRA_SPAN_DEG
    nak = RS.NAKSHATRAS[idx]
    out: dict[str, Any] = {"moon_longitude_sidereal": round(lon, 4), "moon_sign": sign_name(int(lon // 30) + 1),
                           "nakshatra": {"index": idx + 1, "name": nak, "pada": int(into // (RS.NAKSHATRA_SPAN_DEG / 4)) + 1, "degrees_into_nakshatra": round(into, 4)}}
    gm = nak in RS.GANDA_MULA_NAKSHATRAS
    out["ganda_mula_nakshatra"] = gm
    # gandanta at the three junctions
    gand: dict[str, Any] = {}
    nearest = min(RS.GANDANTA_JUNCTIONS, key=lambda j: abs(((lon - j["longitude"] + 180.0) % 360.0) - 180.0))
    nd = ((lon - nearest["longitude"] + 180.0) % 360.0) - 180.0
    any_gand = False
    any_gand_before_240 = False
    for label, (b, a) in RS.GANDANTA_SPAN_VARIANTS.items():
        hits = []
        for j in RS.GANDANTA_JUNCTIONS:
            ok, d = _inside(lon, j["longitude"], b, a)
            if ok:
                hits.append({"junction": j["name"], "arc_minutes_from_junction": round(d * 60, 1), "side": "water-sign nakshatra end" if d < 0 else "fire-sign nakshatra start"})
                any_gand = True
                if j["longitude"] == 240.0 and d < 0:
                    any_gand_before_240 = True
        gand[label] = {"inside": bool(hits), "span_arc_minutes": [-round(b * RS.GHATIKA_DEG * 60, 1), round(a * RS.GHATIKA_DEG * 60, 1)], "where": hits}
    out["gandanta"] = {"by_span_variant": gand, "nearest_junction": nearest["name"], "signed_distance_arc_minutes": round(nd * 60, 1),
                       "classification_note": nearest["classification"], "day_night_note": (None if is_daytime is None else ("daytime birth: Pitṛ-gaṇḍānta in one classification" if is_daytime else "night birth: Mātṛ-gaṇḍānta in one classification"))}
    # abhukta-mula
    am: dict[str, Any] = {}
    any_am = False
    for label, (b, a) in RS.ABHUKTA_MULA_SPAN_VARIANTS.items():
        ok, d = _inside(lon, 240.0, b, a)
        am[label] = {"inside": ok, "span_arc_minutes": [-round(b * RS.GHATIKA_DEG * 60, 1), round(a * RS.GHATIKA_DEG * 60, 1)]}
        any_am = any_am or ok
    out["abhukta_mula"] = {"by_span_variant": am, "signed_distance_from_Jyeshtha_Mula_junction_arc_minutes": round((((lon - 240.0 + 180.0) % 360.0) - 180.0) * 60, 1),
                           "inside_all_counts": all(v["inside"] for v in am.values()), "inside_some_counts": any_am}
    # tithi and boolean facts the user knows
    cats: list[str] = []
    notes: list[str] = []
    if tithi is not None:
        if not isinstance(tithi, int) or not (1 <= tithi <= 30):
            raise ValueError("tithi must be an integer 1-30 (1-15 waxing, 16-30 waning; 30 = Amāvasyā, 29 = Kṛṣṇa-caturdaśī)")
        if tithi == 30:
            cats.append("amavasya")
        if tithi == 29:
            cats.append("krishna-chaturdashi")
    if bhadra_karana:
        cats.append("bhadra")
    if sankranti:
        cats.append("sankranti")
    if eclipse:
        cats.append("eclipse")
    if gm:
        cats.append("nakshatra")
    if any_gand:
        cats.append("gandanta")
    if any_gand_before_240:
        cats.append("jyeshtha-gandanta")
    if any_am:
        cats.append("abhukta-mula")
    rows = {r["id"]: r for r in (shanti_rows or [])}
    out["matching_bphs_categories"] = [{"id": c, "title": rows[c]["title"], "bphs_ch_santhanam": rows[c]["bphs_ch_santhanam"], "bphs_ch_sharma": rows[c]["bphs_ch_sharma"]} if c in rows else {"id": c} for c in cats]
    if abs(nd) <= 1.5:
        notes.append(f"The Moon is {abs(nd):.2f}° from a junction. A different ayanāṃśa shifts sidereal longitudes by up to about a degree, and the Moon moves roughly half a degree per hour, so a birth-time error of 25 minutes moves it about 0.2°. A result this close to an edge is sensitive to both.")
    if gm and not any_gand and not any_am:
        notes.append("The Moon is in a Gaṇḍa-mūla nakṣatra but outside every gaṇḍānta and abhukta-mūla span: the nakṣatra category applies, the junction categories do not.")
    notes.append("These are category matches against rules sources disagree on, not a finding about anyone's fortune. None of the sources seen provides evidence that such a birth endangers a child or parent, and some categories encode old social prejudices.")
    out["notes"] = notes
    return out
