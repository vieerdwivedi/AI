"""Founding charts of nations (a small curated set) plus transits and returns to any mundane chart.

IMPORTANT: founding moments are contested. Each entry carries a `reliability` note explaining what the time is based on.
There is no consensus 'correct' chart for most countries; treat these as conventions used by some astrologers, not as facts.
"""

from __future__ import annotations

from typing import Any, Optional

import md_astro as A
import md_events as E
from md_astro import MundaneError

WORLD_CHARTS: dict[str, dict[str, Any]] = {
    "india_independence": {
        "name": "India - Independence (midnight 14/15 Aug 1947)", "when": "1947-08-15T00:00:00", "tz": "+05:30",
        "place": "New Delhi, India", "lat": 28.6139, "lng": 77.2090,
        "reliability": "medium",
        "basis": "Midnight of the Constituent Assembly session and the transfer of power; the most used chart in Indian mundane astrology. "
                 "Some astrologers prefer the 8:30 a.m. flag-hoisting or other moments.",
    },
    "india_republic": {
        "name": "India - Republic (26 Jan 1950)", "when": "1950-01-26T10:18:00", "tz": "+05:30",
        "place": "New Delhi, India", "lat": 28.6139, "lng": 77.2090,
        "reliability": "medium-low",
        "basis": "Commonly quoted time of the proclamation of the Republic; the constitution took effect that day. Sources differ on the minute.",
    },
    "usa_sibly": {
        "name": "USA - Sibly chart (4 July 1776, 5:10 p.m. LMT)", "when": "1776-07-04T17:10:00", "tz": "-5.011",
        "place": "Philadelphia, Pennsylvania", "lat": 39.9526, "lng": -75.1652,
        "reliability": "low-medium",
        "basis": "Published by Ebenezer Sibly in 1787 (late afternoon, Philadelphia); the most used US chart but the time is not documented, and rival charts "
                 "(other times on 4 July, 2 July vote, 1788 Constitution) exist. Local Mean Time, here a fixed offset of -5h00m40s.",
    },
    "prc_1949": {
        "name": "China - People's Republic (1 Oct 1949, 3:15 p.m.)", "when": "1949-10-01T15:15:00", "tz": "+08:00",
        "place": "Beijing, China", "lat": 39.9042, "lng": 116.4074,
        "reliability": "medium-low",
        "basis": "Time of the proclamation at Tiananmen as usually quoted in astrological collections; reports differ by some minutes.",
    },
    "uk_1801": {
        "name": "United Kingdom - Act of Union (1 Jan 1801, 00:00 LMT)", "when": "1801-01-01T00:00:00", "tz": "-0.0085",
        "place": "London, England", "lat": 51.5074, "lng": -0.1278,
        "reliability": "low",
        "basis": "Convention: the United Kingdom of Great Britain and Ireland began at the first moment of 1801. The time is a conventional start of the day, not a documented event. "
                 "Other charts (1066, 1707, 1927) are also used.",
    },
    "israel_1948": {
        "name": "Israel - Declaration (14 May 1948, 4:00 p.m.)", "when": "1948-05-14T16:00:00", "tz": "+02:00",
        "place": "Tel Aviv, Israel", "lat": 32.0853, "lng": 34.7818,
        "reliability": "medium-high",
        "basis": "The declaration of the State was read in the late afternoon of 14 May 1948; 4:00 p.m. is the commonly cited start of the ceremony.",
    },
    "germany_1990": {
        "name": "Germany - Reunification (3 Oct 1990, 00:00)", "when": "1990-10-03T00:00:00", "tz": "+01:00",
        "place": "Berlin, Germany", "lat": 52.5200, "lng": 13.4050,
        "reliability": "medium",
        "basis": "The Unification Treaty took effect at midnight beginning 3 October 1990. Other German charts (1871, 1949, 1945) are used for earlier states.",
    },
}

DEFAULT_TRANSITERS = ["Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto", "Rahu", "Ketu"]


def list_world_charts() -> dict[str, Any]:
    rows = [{"id": k, "name": v["name"], "date": v["when"], "place": v["place"], "reliability": v["reliability"], "basis": v["basis"]}
            for k, v in WORLD_CHARTS.items()]
    return {"charts": rows,
            "warning": ("Founding charts of nations are conventions. Even the best-documented ones depend on a chosen event (declaration, treaty, "
                        "proclamation, coronation) and a chosen minute. Nick Campion's Book of World Horoscopes catalogues many alternatives per country. "
                        "You can also pass your own date, time, timezone and place to the chart tools.")}


def resolve(chart_id: Optional[str], when: Optional[str], tz: Optional[str], lat: Optional[float], lng: Optional[float]) -> dict[str, Any]:
    if chart_id:
        key = chart_id.strip().lower()
        if key not in WORLD_CHARTS:
            raise MundaneError(f"Unknown chart_id '{chart_id}'. Known: {', '.join(WORLD_CHARTS)}")
        c = WORLD_CHARTS[key]
        jd = A.when_to_jd(c["when"], c["tz"])
        return {"id": key, "name": c["name"], "jd": jd, "lat": c["lat"], "lng": c["lng"], "tz": c["tz"], "meta": c}
    if when is None or lat is None or lng is None:
        raise MundaneError("give a chart_id, or when (local ISO time) with tz, latitude and longitude")
    jd = A.when_to_jd(when, tz or "UTC")
    return {"id": None, "name": f"Custom chart {when}", "jd": jd, "lat": lat, "lng": lng, "tz": tz or "UTC", "meta": None}


def world_chart(chart_id: Optional[str], when: Optional[str], tz: Optional[str], lat: Optional[float], lng: Optional[float],
                zodiac: str, ayanamsa: str, house_system: str, display_tz: Optional[str] = None) -> dict[str, Any]:
    r = resolve(chart_id, when, tz, lat, lng)
    chart = E.cast_chart(r["jd"], r["lat"], r["lng"], zodiac, ayanamsa, house_system, display_tz or r["tz"], label=r["name"])
    if r["meta"]:
        chart["chart_source"] = {"id": r["id"], "reliability": r["meta"]["reliability"], "basis": r["meta"]["basis"], "place": r["meta"]["place"]}
    return chart


def transits_to_chart(chart_id: Optional[str], when: Optional[str], tz: Optional[str], lat: Optional[float], lng: Optional[float],
                      on_date: Optional[str], zodiac: str, ayanamsa: str, house_system: str, transiting: Optional[list[str]],
                      orb: float, display_tz: Optional[str]) -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    r = resolve(chart_id, when, tz, lat, lng)
    now = A.when_to_jd(on_date, display_tz or "UTC") if on_date else A.dt_to_jd(A.parse_when(None, "UTC"))
    if not 0.2 <= orb <= 10:
        raise MundaneError("orb must be between 0.2 and 10 degrees")
    h = A.houses(r["jd"], r["lat"], r["lng"], zodiac, ayanamsa, house_system)
    natal = {p: A.lon(p, r["jd"], zodiac, ayanamsa) for p in A.ALL_PLANETS}
    natal["Ascendant"], natal["Midheaven"] = h["ascendant"], h["mc"]
    names = [A.check_planet(p) for p in transiting] if transiting else DEFAULT_TRANSITERS
    trans = {p: A.lon(p, now, zodiac, ayanamsa) for p in names}
    orbs = {k: min(v, orb) for k, v in A.ASPECT_ORBS.items()}
    hits = A.aspects_between(trans, natal, orbs)
    hits = [{"transiting": x["a"], "natal": x["b"], "aspect": x["aspect"], "orb_deg": x["orb"],
             "transit_position": A.describe_lon(trans[x["a"]], zodiac)["position"], "natal_position": A.describe_lon(natal[x["b"]], zodiac)["position"]}
            for x in hits]
    houses_now = {p: A.house_of(trans[p], h["cusps"]) for p in names}
    return {"chart": r["name"], "natal_time": E.stamp(r["jd"], display_tz or r["tz"]), "as_of": E.stamp(now, display_tz), "zodiac": zodiac,
            "transiting_planet_in_natal_house": houses_now, "contacts": hits,
            "note": ("Aspect orbs are capped at the requested orb. A nation's chart is read through transits to its angles and planets; "
                     "there is no controlled evidence that such contacts predict national events.")}


def planetary_returns(chart_id: Optional[str], when: Optional[str], tz: Optional[str], lat: Optional[float], lng: Optional[float],
                      planet: str, start: Optional[str], end: Optional[str], zodiac: str, ayanamsa: str, display_tz: Optional[str]) -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    p = A.check_planet(planet)
    r = resolve(chart_id, when, tz, lat, lng)
    a, b = E.window(start, end, display_tz or "UTC", default_years=A.PERIOD_YEARS.get(p, 1.0) * 1.1 if p in A.PERIOD_YEARS else 1.0, max_years=400)
    natal = A.lon(p, r["jd"], zodiac, ayanamsa)
    step = {"Moon": 0.25, "Sun": 1.0, "Mercury": 1.0, "Venus": 1.0, "Mars": 2.0}.get(p, 5.0)
    g = lambda j: A.wrap180(A.lon(p, j, zodiac, ayanamsa) - natal)
    times = A.scan_crossings(g, a, b, step)
    rows = []
    n = 0
    last = None
    for t in times:
        n = n + 1 if last is not None and t - last < 430 else 1
        last = t
        rows.append({"pass_in_cluster": n, **E.stamp(t, display_tz), "age_years": round((t - r["jd"]) / 365.2422, 2),
                     "retrograde": A.speed(p, t) < 0})
    return {"chart": r["name"], "planet": p, "natal_position": A.describe_lon(natal, zodiac), "returns": rows,
            "note": "Slow planets usually cross the natal degree three times (direct, retrograde, direct) around each return; 'pass_in_cluster' counts them."}
