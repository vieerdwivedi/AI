"""Lal Kitab engine: chart casting (Swiss Ephemeris), dignity, debts (rin), masnui planets, sleeping planets, 35-year cycle.

Pure functions over a `placements` mapping {planet: house 1..12}. Casting from birth data is only needed to BUILD placements; every analysis
works on manual placements too (so it is testable without an ephemeris). All rules cite their tier (see lk_data).
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from typing import Any, Optional
from zoneinfo import ZoneInfo

import lk_data as D


class LalKitabError(ValueError):
    """User-facing input or calculation error."""


# ------------------------------------------------------------------ placements
_CANON = {p.lower(): p for p in D.PLANETS}
_CANON.update({v.lower(): k for k, v in D.HINDI.items()})
_CANON.update({"surya": "Sun", "chandra": "Moon", "mangal": "Mars", "budh": "Mercury", "guru": "Jupiter", "brihaspati": "Jupiter",
               "shukra": "Venus", "shani": "Saturn"})


def canon_planet(name: str) -> str:
    key = str(name).strip().lower()
    if key not in _CANON:
        raise LalKitabError("unknown planet %r; use one of %s" % (name, ", ".join(D.PLANETS)))
    return _CANON[key]


def normalize_placements(placements: dict) -> dict:
    """{planet: house} -> canonical names, houses as ints 1..12. Missing planets are allowed (a partial teva), but at least one is needed."""
    if not isinstance(placements, dict) or not placements:
        raise LalKitabError("placements must be a non-empty object like {\"Sun\": 1, \"Moon\": 4}")
    out = {}
    for k, v in placements.items():
        p = canon_planet(k)
        try:
            h = int(v)
        except (TypeError, ValueError) as exc:
            raise LalKitabError("house for %s must be an integer 1..12, got %r" % (k, v)) from exc
        if not 1 <= h <= 12:
            raise LalKitabError("house for %s must be 1..12, got %r" % (k, v))
        if p in out:
            raise LalKitabError("planet %s given twice" % p)
        out[p] = h
    return out


def houses_view(placements: dict) -> dict:
    """{1: [planets...], ..., 12: [...]} in canonical planet order."""
    view = {h: [] for h in range(1, 13)}
    for p in D.PLANETS:
        if p in placements:
            view[placements[p]].append(p)
    return view


def teva_text(placements: dict) -> str:
    view = houses_view(placements)
    return " | ".join("H%d: %s" % (h, ",".join(view[h]) if view[h] else "-") for h in range(1, 13))


# ------------------------------------------------------------------ dignity
def owners(house: int) -> list:
    """Planets at home in a house in the Kaal Purush frame: sign lord(s) + planets whose pakka ghar it is."""
    out = list(D.HOUSE_LORD[house])
    for p, hs in D.PAKKA_GHAR.items():
        if house in hs and p not in out:
            out.append(p)
    return out


def relation(a: str, b: str) -> str:
    """How planet `a` regards planet `b` (Lesson 2 table; one-sided entries are respected)."""
    if a == b:
        return "self"
    row = D.FRIENDSHIP[a]
    if b in row["friends"]:
        return "friend"
    if b in row["enemies"]:
        return "enemy"
    return "neutral"


def dignity(planet: str, house: int) -> dict:
    tags = []
    if house in D.PAKKA_GHAR[planet]:
        tags.append("pakka_ghar")
    if house in D.EXALTED[planet]:
        tags.append("exalted")
    elif house in D.EXALTED_ALT.get(planet, []):
        tags.append("exalted_variant")
    if house in D.DEBILITATED[planet]:
        tags.append("debilitated")
    if planet in D.HOUSE_LORD[house]:
        tags.append("own_house")
    own = [o for o in owners(house) if o != planet]
    friends = [o for o in own if relation(planet, o) == "friend"]
    enemies = [o for o in own if relation(planet, o) == "enemy"]
    if friends and not enemies:
        tags.append("friend_house")
    elif enemies and not friends:
        tags.append("enemy_house")
    strong = {"pakka_ghar", "exalted", "own_house"} & set(tags)
    weak = "debilitated" in tags
    if strong and weak:
        tone = "mixed (sources conflict: pakka/own and debilitated together)"
    elif weak:
        tone = "weak"
    elif {"pakka_ghar", "exalted"} & set(tags):
        tone = "strong"
    elif "own_house" in tags or "friend_house" in tags:
        tone = "supportive"
    elif "enemy_house" in tags:
        tone = "challenged"
    else:
        tone = "mixed"
    note = None
    if planet in ("Mercury", "Moon") and house in (2, 4) and "enemy_house" in tags:
        note = "Lesson 2: Mercury or Moon in house 2 or 4 never acts against Jupiter."
    return {"planet": planet, "house": house, "sign_in_teva": D.HOUSE_SIGN[house], "house_owners": owners(house),
            "tags": tags, "tone": tone, "house_themes": D.HOUSE_THEMES[house], "note": note}


# ------------------------------------------------------------------ analysis pieces
def teva_type(placements: dict) -> dict:
    view = houses_view(placements)
    occupied = {h: view[h] for h in D.KENDRA}
    allp = [p for h in D.KENDRA for p in view[h]]
    if not allp:
        return {"type": "nabalig", "why": "houses 1, 4, 7 and 10 are all empty", "tier": "C"}
    if all(p in ("Rahu", "Ketu", "Saturn") for p in allp):
        return {"type": "minor (nabalig-like)", "why": "houses 1, 4, 7, 10 hold only Rahu, Ketu or Saturn: %s" % occupied, "tier": "C"}
    return {"type": "ordinary", "why": "at least one kendra (1, 4, 7, 10) holds a planet other than Rahu, Ketu, Saturn", "tier": "C"}


def check_rin(placements: dict) -> dict:
    found, clear = [], []
    for rule in D.RIN_RULES:
        hits = [{"planet": p, "house": placements[p]} for p in rule["trigger"] if p in placements and placements[p] in rule["houses"]]
        item = {"id": rule["id"], "name": rule["name"], "owner_planet": rule["planet"], "tier": rule["tier"],
                "checked": {"planets": rule["trigger"], "houses": rule["houses"]}, "theme": rule["theme"], "variants": rule["variants"]}
        if hits:
            item["matched"] = hits
            found.append(item)
        else:
            clear.append(rule["id"])
    return {"debts_pattern_found": found, "no_pattern": clear, "remedy_note": D.RIN_REMEDY_NOTE,
            "note": "A pattern match under one author's rule; not a finding about anyone's family or past. Variants are listed per rule."}


def find_masnui(placements: dict) -> dict:
    view = houses_view(placements)
    out = []
    for h, plist in view.items():
        for m in D.MASNUI:
            a, b = m["pair"]
            if a in plist and b in plist:
                out.append({"house": h, "pair": m["pair"], "makes": m["makes"], "note": m["note"]})
    return {"masnui": out, "source_note": D.MASNUI_NOTE}


def co_tenants(placements: dict) -> list:
    view = houses_view(placements)
    out = []
    for h, plist in view.items():
        if len(plist) < 2:
            continue
        pairs = []
        for i, a in enumerate(plist):
            for b in plist[i + 1:]:
                pairs.append({"pair": [a, b], "a_to_b": relation(a, b), "b_to_a": relation(b, a)})
        out.append({"house": h, "planets": plist, "relations": pairs,
                    "note": "Lal Kitab: enemies in one house do not behave as enemies, friends help each other (astrosage principles 2-3)."})
    return out


def sleeping(placements: dict) -> dict:
    view = houses_view(placements)
    planets, unevaluated = [], []
    for p in D.PLANETS:
        if p not in placements:
            continue
        h = placements[p]
        targets = D.SLEEP_TARGETS.get(h)
        if targets is None:
            unevaluated.append({"planet": p, "house": h, "why": "no documented aspect target for house %d" % h})
            continue
        empty = [t for t in targets if not view[t]]
        asleep = len(empty) == len(targets)
        item = {"planet": p, "house": h, "targets": targets, "empty_targets": empty, "asleep": asleep}
        if asleep:
            item["wakes_by"] = "own cycle age %d (or event/remedy)" % D.FRUITION_AGES[p][0]
        if h == 2 and all(not view[x] for x in (7, 8, 9, 10, 11)):
            item["completely_asleep"] = True
        planets.append(item)
    aspected = set()
    for row in D.DRISHTI_ROWS:
        if view[row["from"]]:
            aspected.update(row["to"])
    houses = []
    for h in range(1, 13):
        if view[h]:
            continue
        houses.append({"house": h, "awakening_planet": D.AWAKENING_PLANET[h], "aspected_by_documented_rows": h in aspected,
                       "sleeping_candidate": h not in aspected})
    return {"planets": planets, "unevaluated": unevaluated, "empty_houses": houses, "rule_note": D.SLEEP_SOURCE_NOTE, "drishti_note": D.DRISHTI_NOTE}


def cycle_slot(running_age: int) -> dict:
    """35-year cycle slot for a running age (1 = first year of life, until the first birthday)."""
    if running_age < 1:
        raise LalKitabError("running age must be >= 1")
    idx = (running_age - 1) % 35
    start = 0
    for planet, years in D.CYCLE_35:
        if idx < start + years:
            cycle_no = (running_age - 1) // 35 + 1
            first = (cycle_no - 1) * 35 + start + 1
            return {"running_age": running_age, "cycle_number": cycle_no, "planet": planet, "years": years,
                    "age_from": first, "age_to": first + years - 1, "year_in_period": idx - start + 1}
        start += years
    raise AssertionError("unreachable")


def cycle_table() -> list:
    out, start = [], 0
    for planet, years in D.CYCLE_35:
        out.append({"planet": planet, "years": years, "ages_cycle_1": "%d-%d" % (start + 1, start + years)})
        start += years
    return out


def running_age(birth_date: date, on_date: date) -> int:
    if on_date < birth_date:
        raise LalKitabError("on_date is before the birth date")
    completed = on_date.year - birth_date.year - ((on_date.month, on_date.day) < (birth_date.month, birth_date.day))
    return completed + 1


def cycle_for_planets(placements: dict, age: Optional[int] = None) -> dict:
    out = {"table": cycle_table(), "note": D.CYCLE_NOTE, "fruition_ages": {p: list(v) for p, v in D.FRUITION_AGES.items()}, "fruition_note": D.FRUITION_NOTE}
    if age is not None:
        slot = cycle_slot(age)
        out["current"] = slot
        if slot["planet"] in placements:
            out["current_planet_in_teva"] = dignity(slot["planet"], placements[slot["planet"]])
    return out


def remedy_overview(placements: dict) -> dict:
    """Planets that are weak or challenged by the dignity rules, with the traditional remedy themes for each. Not a prescription."""
    from lk_knowledge import REMEDY_THEMES, REMEDY_DISCLAIMER
    out = []
    for p in D.PLANETS:
        if p not in placements:
            continue
        d = dignity(p, placements[p])
        if d["tone"] in ("weak", "challenged") or d["tone"].startswith("mixed ("):
            out.append({"planet": p, "house": placements[p], "tone": d["tone"], "tags": d["tags"],
                        "themes": [{"theme": t, "origin": o} for t, o in REMEDY_THEMES[p]]})
    return {"planets_to_consider": out, "disclaimer": REMEDY_DISCLAIMER,
            "rule": "Lal Kitab remedies are applied to the troubled planet; a remedy for the wrong planet can backfire (Lesson 6: remedies act on rashiphal results only)."}


def analyze(placements: dict, age: Optional[int] = None) -> dict:
    view = houses_view(placements)
    planets = [dignity(p, placements[p]) for p in D.PLANETS if p in placements]
    empty = [h for h in range(1, 13) if not view[h]]
    return {"teva": {str(h): view[h] for h in range(1, 13)}, "teva_text": teva_text(placements), "planets": planets,
            "empty_houses": empty, "teva_type": teva_type(placements), "co_tenants": co_tenants(placements),
            "debts": check_rin(placements), "masnui": find_masnui(placements), "sleeping": sleeping(placements),
            "house_links": D.HOUSE_LINKS, "cycle": cycle_for_planets(placements, age), "remedies": remedy_overview(placements),
            "limits": ["Pattern analysis under the stated rules, not prediction.", "Annual chart (varshphal) not included."]}


# ------------------------------------------------------------------ casting (needs pyswisseph)
AYANAMSAS = {"LAHIRI": "SIDM_LAHIRI", "RAMAN": "SIDM_RAMAN", "KP": "SIDM_KRISHNAMURTI", "KRISHNAMURTI": "SIDM_KRISHNAMURTI",
             "FAGAN_BRADLEY": "SIDM_FAGAN_BRADLEY", "TRUE_CITRA": "SIDM_TRUE_CITRA"}


def _to_utc(local: datetime, tz_name: Optional[str], utc_offset_hours: Optional[float]):
    warnings = []
    if (tz_name is None) == (utc_offset_hours is None):
        raise LalKitabError("give exactly one of timezone (IANA name) or utc_offset_hours")
    if tz_name is None:
        return local - timedelta(seconds=round(float(utc_offset_hours) * 3600)), warnings
    try:
        tz = ZoneInfo(tz_name)
    except Exception as exc:
        raise LalKitabError("unknown timezone %r" % tz_name) from exc
    o0 = local.replace(tzinfo=tz, fold=0).utcoffset()
    o1 = local.replace(tzinfo=tz, fold=1).utcoffset()
    if o0 != o1:
        warnings.append("ambiguous or nonexistent local time (clock change); used the earlier offset")
    return local - o0, warnings


def parse_local(s: str) -> datetime:
    try:
        return datetime.fromisoformat(str(s).strip().replace("Z", ""))
    except ValueError as exc:
        raise LalKitabError("birth_datetime must look like 1990-05-15T10:30[:00]; got %r" % (s,)) from exc


def cast_teva(birth_datetime: str, latitude: float, longitude: float, timezone: Optional[str] = None,
              utc_offset_hours: Optional[float] = None, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict:
    import swisseph as swe
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise LalKitabError("latitude must be -90..90 and longitude -180..180 (east positive)")
    key = ayanamsa.strip().upper().replace(" ", "_")
    if key not in AYANAMSAS:
        raise LalKitabError("unknown ayanamsa %r; options: %s" % (ayanamsa, ", ".join(AYANAMSAS)))
    if node not in ("mean", "true"):
        raise LalKitabError("node must be 'mean' or 'true'")
    local = parse_local(birth_datetime)
    utc, warnings = _to_utc(local, timezone, utc_offset_hours)
    jd = swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600, swe.GREG_CAL)
    swe.set_sid_mode(getattr(swe, AYANAMSAS[key]))
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
    ids = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN}
    pos = {}
    for name, pid in ids.items():
        r, _ = swe.calc_ut(jd, pid, flags)
        pos[name] = (r[0] % 360.0, r[3] < 0)
    swe.set_sid_mode(getattr(swe, AYANAMSAS[key]))
    ayan = swe.get_ayanamsa_ut(jd)
    if node == "mean":
        r, _ = swe.calc_ut(jd, swe.MEAN_NODE, flags)
        rahu = r[0] % 360.0
    else:
        r, _ = swe.calc_ut(jd, swe.TRUE_NODE, swe.FLG_SWIEPH | swe.FLG_SPEED)
        rahu = (r[0] - ayan) % 360.0
    pos["Rahu"] = (rahu, True)
    pos["Ketu"] = ((rahu + 180.0) % 360.0, True)
    _, ascmc = swe.houses_ex(jd, latitude, longitude, b"W", swe.FLG_SIDEREAL)
    asc = ascmc[0] % 360.0
    asc_sign = int(asc // 30)
    planets, placements = {}, {}
    for name in D.PLANETS:
        lon, retro = pos[name]
        sign = int(lon // 30)
        house = (sign - asc_sign) % 12 + 1
        placements[name] = house
        planets[name] = {"longitude": round(lon, 4), "sign": D.SIGNS[sign], "degree_in_sign": round(lon % 30, 4), "retrograde": retro, "house": house}
    if abs((asc % 30) - 0) < 0.05 or abs((asc % 30) - 30) < 0.05:
        warnings.append("Ascendant is within 3 arc-minutes of a sign boundary: a small birth-time error changes every house number")
    return {"utc": utc.isoformat(), "julian_day_ut": round(jd, 6), "ayanamsa": key, "ayanamsa_value": round(ayan, 5), "node": node,
            "ascendant": {"longitude": round(asc, 4), "sign": D.SIGNS[asc_sign], "degree_in_sign": round(asc % 30, 4)},
            "planets": planets, "placements": placements, "teva_text": teva_text(placements), "warnings": warnings}
