"""Mundane Astrology MCP server (Swiss Ephemeris + sourced knowledge base).

Run as a script (NOT `python -m`), so the folder name `mcp` does not shadow the official `mcp` SDK:

    python mcp/mundane/main.py --http     # streamable-http on 127.0.0.1:8090/mcp
    python mcp/mundane/main.py            # stdio

Every tool returns plain JSON. Astronomy is exact; interpretation is tradition: see get_evidence_and_limits.
"""

from __future__ import annotations

import functools
import os
import sys
from typing import Any, Callable, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.fastmcp import FastMCP  # noqa: E402

import md_astro as A  # noqa: E402
import md_charts as C  # noqa: E402
import md_events as E  # noqa: E402
import md_knowledge as K  # noqa: E402
import md_vedic as V  # noqa: E402

INSTRUCTIONS = """\
Mundane astrology (astrology of nations, world events, seasons and cycles), Western and Vedic (Jyotisha Samhita).

How to use well:
- Calculation tools are exact astronomy (Swiss Ephemeris). Interpretation tools return traditional meanings with their sources. Keep the two apart in answers.
- Every calculation takes zodiac='tropical' (Western) or 'sidereal' (Jyotisha, with ayanamsa, default LAHIRI). Never mix zodiacs in one answer.
- Times: pass local ISO times with `tz` (IANA name like Asia/Kolkata, or a UTC offset in hours like 5.5). Results give UTC and, when tz is given, local time.
- Good starting points: get_mundane_snapshot (what is happening now), get_ingress_chart (Aries ingress for a capital), list_eclipses, get_great_conjunctions,
  get_cycle_state, get_nava_nayaka (Indian new-year offices), search_knowledge for concepts.
- Founding charts of nations are contested conventions; each carries a reliability note. Report disagreements between authorities.
- Mundane astrology has no demonstrated predictive validity (get_evidence_and_limits). Do not give dated forecasts of wars, deaths, disasters, markets or elections as facts,
  and do not recommend financial, medical or safety decisions on this basis.
"""

mcp = FastMCP("mundane", instructions=INSTRUCTIONS)

TZ_HELP = "IANA timezone (Asia/Kolkata) or UTC offset in hours (5.5). Default UTC."


def tool(fn: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except A.MundaneError as exc:
            raise ValueError(str(exc)) from exc

    return mcp.tool()(wrapper)


# ---------------------------------------------------------------------------------------------
# knowledge
# ---------------------------------------------------------------------------------------------
@tool
def mundane_overview() -> dict[str, Any]:
    """What this server does, the topic list, mean synodic periods of the outer-planet pairs, how to use it, and the evidence caveat."""
    return K.overview()


@tool
def list_topics() -> dict[str, Any]:
    """Index of knowledge topics (ingress charts, eclipses, great conjunctions, Barbault index, national charts, Kurma Chakra, Nava Nayaka, ...)."""
    return K.list_topics()


@tool
def get_topic(topic: str) -> dict[str, Any]:
    """One knowledge topic with summary, points, related tools and source details. Ids come from list_topics (e.g. 'eclipses', 'kurma_chakra', 'workflow')."""
    return K.get_topic(topic)


@tool
def get_mundane_houses() -> dict[str, Any]:
    """The twelve houses with common mundane meanings (nation, finance, communications, land, ... prisons and hidden enemies). Conventions vary by author."""
    return K.get_houses()


@tool
def get_mundane_planets() -> dict[str, Any]:
    """Traditional mundane significations of the planets (ruler, people, trade, military, law, authority, revolution, ...)."""
    return K.get_planets()


@tool
def get_glossary(term: Optional[str] = None) -> dict[str, Any]:
    """Glossary of mundane terms (ingress, sankranti, saros, samvatsara, nava nayaka, ...). Optionally filter by a term."""
    return K.glossary(term)


@tool
def get_sources() -> dict[str, Any]:
    """Primary and secondary sources behind the knowledge base, each marked verified or recalled."""
    return K.sources()


@tool
def get_evidence_and_limits() -> dict[str, Any]:
    """What science says about astrology, why mundane claims are retrospective, and how to use this material responsibly. Include it in forecast-like answers."""
    return K.evidence()


@tool
def search_knowledge(query: str, limit: int = 8) -> dict[str, Any]:
    """Free-text search across topics, houses, planets, glossary, sources and the evidence entry."""
    return K.search(query, limit)


# ---------------------------------------------------------------------------------------------
# positions and charts
# ---------------------------------------------------------------------------------------------
@tool
def get_planet_positions(when: Optional[str] = None, tz: str = "UTC", zodiac: str = "tropical", ayanamsa: str = "LAHIRI",
                         planets: Optional[list[str]] = None) -> dict[str, Any]:
    """Planet positions (sign, degree, nakshatra for sidereal, speed, retrograde, ecliptic latitude) at a moment (default now).
    when: local YYYY-MM-DD or YYYY-MM-DDTHH:MM[:SS]. planets: any of Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto, Rahu, Ketu."""
    return E.positions(A.when_to_jd(when, tz), zodiac, ayanamsa, planets, tz)


@tool
def cast_chart(when: str, latitude: float, longitude: float, tz: str = "UTC", zodiac: str = "tropical", ayanamsa: str = "LAHIRI",
               house_system: str = "placidus", label: str = "") -> dict[str, Any]:
    """Cast a full chart for any event (a founding, a treaty, an election day): Ascendant, Midheaven, 12 houses, planets with houses, aspects, lunar phase,
    element and mode balance. house_system: placidus, whole_sign, equal, porphyry, koch, regiomontanus, campanus. For old dates use tz as an LMT offset (e.g. -5.011)."""
    return E.cast_chart(A.when_to_jd(when, tz), latitude, longitude, zodiac, ayanamsa, house_system, tz, label=label or f"Chart {when}")


@tool
def list_solar_ingresses(year: int, zodiac: str = "tropical", ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """All twelve Sun sign-ingress moments of a year. Tropical: equinoxes and solstices plus the in-between signs. Sidereal: the twelve Sankrantis."""
    return E.list_solar_ingresses(year, zodiac, ayanamsa, tz)


@tool
def get_ingress_chart(year: int, ingress: str, latitude: float, longitude: float, tz: str = "UTC", zodiac: str = "tropical",
                      ayanamsa: str = "LAHIRI", house_system: str = "placidus") -> dict[str, Any]:
    """Chart for the exact moment of a Sun ingress at a place (usually a capital). ingress: aries, cancer, libra, capricorn (the four cardinal ingresses) or any sign
    name. Includes the preceding new moon. Sidereal + aries gives the Mesha Sankranti chart. Example: Aries ingress 2026 for New Delhi: year=2026, ingress='aries',
    latitude=28.61, longitude=77.21, tz='Asia/Kolkata'."""
    return E.ingress_chart(year, ingress, latitude, longitude, tz, zodiac, ayanamsa, house_system)


@tool
def find_lunations(start: str, end: str, kind: str = "both", zodiac: str = "tropical", ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """New and/or full moons between two dates (kind: new, full, both; window up to 3 years), with Sun and Moon position and an eclipse flag."""
    a, b = E.window(start, end, tz, 1.0, 3.0)
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    ecl = E.eclipses_between(a - 1, b + 1, zodiac, ayanamsa, tz)
    rows = []
    for t, k in E.lunations_between(a, b, kind):
        flag = next((e for e in ecl if abs(e["jd_ut"] - t) < 0.6), None)
        rows.append({"type": "new moon" if k == "new" else "full moon", **E.stamp(t, tz), "sun": E.point("Sun", t, zodiac, ayanamsa),
                     "moon": E.point("Moon", t, zodiac, ayanamsa), "eclipse": (f"{flag['body']} ({flag['type']})" if flag else None)})
    return {"lunations": rows[:200]}


@tool
def list_eclipses(start: Optional[str] = None, end: Optional[str] = None, kind: str = "both", zodiac: str = "tropical", ayanamsa: str = "LAHIRI",
                  tz: str = "UTC", latitude: Optional[float] = None, longitude: Optional[float] = None) -> dict[str, Any]:
    """Solar and lunar eclipses in a window (default now to +2 years; max 30 years): type, maximum time, sign/degree of Sun and Moon (sidereal adds nakshatra),
    nodes, same-Saros previous/next date. With latitude/longitude it adds local visibility, magnitude, contact times and the traditional (Ptolemy) effect duration
    (hours of eclipse read as years for solar, months for lunar). kind: solar, lunar, both."""
    a, b = E.window(start, end, tz, 2.0, 30.0)
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    if kind not in ("solar", "lunar", "both"):
        raise A.MundaneError("kind must be solar, lunar or both")
    rows = E.eclipses_between(a, b, zodiac, ayanamsa, tz, latitude, longitude, kind)
    for r in rows:
        r.pop("jd_ut", None)
    return {"zodiac": zodiac, "eclipses": rows, "ephemeris": A.ephemeris_in_use(),
            "note": "Eclipse times are geocentric maxima. Traditional eclipse readings use the sign/house and visibility; see get_topic('eclipses')."}


@tool
def get_eclipse_chart(near: str, latitude: float, longitude: float, kind: str = "both", tz: str = "UTC", zodiac: str = "tropical",
                      ayanamsa: str = "LAHIRI", house_system: str = "placidus") -> dict[str, Any]:
    """Chart cast for the moment of maximum of the eclipse nearest after a date (kind: solar, lunar, both), at a place; includes local circumstances."""
    a = A.when_to_jd(near, tz)
    rows = E.eclipses_between(a, a + 200.0, zodiac, ayanamsa, tz, latitude, longitude, kind)
    if not rows:
        raise A.MundaneError("no eclipse found in the next 200 days")
    r = rows[0]
    chart = E.cast_chart(r["jd_ut"], latitude, longitude, zodiac, ayanamsa, house_system, tz, label=f"{r['body']} ({r['type']})")
    chart["eclipse"] = {k: v for k, v in r.items() if k not in ("sun", "moon", "jd_ut")}
    return chart


# ---------------------------------------------------------------------------------------------
# cycles
# ---------------------------------------------------------------------------------------------
@tool
def find_planet_aspects(planet_a: str = "Jupiter", planet_b: str = "Saturn", aspects: Optional[list[str]] = None, start: Optional[str] = None,
                        end: Optional[str] = None, zodiac: str = "tropical", ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """Exact dates when two planets form conjunction/opposition/square/trine/sextile (default conjunction and opposition). Window default now to +20 years
    (max 500 for two slow planets; 20 for fast ones). 'pass_in_cluster' counts repeat hits caused by retrograde motion."""
    p1, p2 = A.check_planet(planet_a), A.check_planet(planet_b)
    both_slow = p1 in A.SLOW and p2 in A.SLOW
    a, b = E.window(start, end, tz, 20.0 if both_slow else 3.0, 500.0 if both_slow else 20.0)
    rows = E.aspect_events(p1, p2, aspects or ["conjunction", "opposition"], a, b, zodiac, ayanamsa, tz)
    return {"pair": f"{p1}-{p2}", "zodiac": A.check_zodiac(zodiac, ayanamsa)[0], "events": rows}


@tool
def get_planet_ingresses(planet: str = "Saturn", start: Optional[str] = None, end: Optional[str] = None, zodiac: str = "tropical",
                         ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """When a planet changes sign (including retrograde re-entries). Moon excluded. Default window now to +10 years (max 400 for slow planets)."""
    p = A.check_planet(planet)
    a, b = E.window(start, end, tz, 10.0, 400.0 if p in A.SLOW or p in ("Rahu", "Ketu") else 20.0)
    return {"planet": p, "zodiac": A.check_zodiac(zodiac, ayanamsa)[0], "ingresses": E.sign_ingresses(p, a, b, zodiac, ayanamsa, tz)}


@tool
def get_planet_stations(planet: str = "Jupiter", start: Optional[str] = None, end: Optional[str] = None, zodiac: str = "tropical",
                        ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """Stationary-retrograde and stationary-direct moments of a planet (Mercury to Pluto) with positions. Default window now to +3 years."""
    p = A.check_planet(planet)
    a, b = E.window(start, end, tz, 3.0, 100.0)
    return {"planet": p, "stations": E.stations(p, a, b, zodiac, ayanamsa, tz)}


@tool
def get_great_conjunctions(start_year: int = 1600, end_year: int = 2200, zodiac: str = "tropical", ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """Jupiter-Saturn conjunctions between two years, each with exact date(s), sign/degree, element, triple-conjunction flag and whether the element changed from
    the previous conjunction (a 'mutation'). Max 1500 years."""
    return E.great_conjunctions(start_year, end_year, zodiac, ayanamsa, tz)


@tool
def get_cycle_state(on_date: Optional[str] = None, zodiac: str = "tropical", ayanamsa: str = "LAHIRI", tz: str = "UTC", pairs: Optional[list[list[str]]] = None) -> dict[str, Any]:
    """Where each outer-planet cycle stands at a date: last and next conjunction, mean synodic period, current angle and phase. Default: all ten pairs of
    Jupiter, Saturn, Uranus, Neptune, Pluto. pairs example: [["Saturn","Pluto"]]."""
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    return E.cycle_state(A.when_to_jd(on_date, tz), zodiac, ayanamsa, tz, pairs)


@tool
def get_barbault_index(start: Optional[str] = None, end: Optional[str] = None, step_days: float = 30.0, tz: str = "UTC") -> dict[str, Any]:
    """Barbault cyclical index (sum of the ten pairwise separations among Jupiter, Saturn, Uranus, Neptune, Pluto; 0-1800). Without a range, the value for
    the start date (default now) with the ten pair separations. With a range: samples, lowest/highest and turning points (max 6000 samples)."""
    if end is None:
        jd = A.when_to_jd(start, tz)
        return {"date": E.stamp(jd, tz), **E.barbault_at(jd), "definition": "sum of ten pairwise angular distances, 0-1800"}
    a, b = E.window(start, end, tz, 10.0, 600.0)
    return E.barbault_series(a, b, step_days, tz)


@tool
def get_mundane_snapshot(on_date: Optional[str] = None, tz: str = "UTC", zodiac: str = "tropical", ayanamsa: str = "LAHIRI", months_ahead: int = 12) -> dict[str, Any]:
    """One-call picture of the sky for mundane work: slow-planet positions, Barbault index, cycle phases for Jupiter-Saturn and Saturn-Pluto, eclipses and slow
    planet sign changes/stations in the next `months_ahead` months (1-36)."""
    if not 1 <= months_ahead <= 36:
        raise A.MundaneError("months_ahead must be 1..36")
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    jd = A.when_to_jd(on_date, tz)
    end = jd + months_ahead * 30.4375
    ahead = []
    for p in ("Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"):
        ahead += E.sign_ingresses(p, jd, end, zodiac, ayanamsa, tz)
        if p in ("Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"):
            ahead += [dict(s, kind="station") for s in E.stations(p, jd, end, zodiac, ayanamsa, tz)]
    ahead.sort(key=lambda r: r["jd_ut"])
    for r in ahead:
        r.pop("jd_ut", None)
    ecl = E.eclipses_between(jd, end, zodiac, ayanamsa, tz)
    for r in ecl:
        r.pop("jd_ut", None)
    return {"as_of": E.stamp(jd, tz), "zodiac": zodiac,
            "slow_planets": E.positions(jd, zodiac, ayanamsa, list(A.SLOW) + ["Rahu"], tz)["planets"],
            "barbault_index": E.barbault_at(jd)["index"],
            "key_cycles": E.cycle_state(jd, zodiac, ayanamsa, tz, [["Jupiter", "Saturn"], ["Saturn", "Pluto"], ["Saturn", "Neptune"]])["cycles"],
            "eclipses_ahead": ecl, "slow_planet_sign_changes_and_stations_ahead": ahead,
            "caveat": "Astronomical facts only; see get_evidence_and_limits before drawing any forecast."}


# ---------------------------------------------------------------------------------------------
# nation / event charts
# ---------------------------------------------------------------------------------------------
@tool
def list_world_charts() -> dict[str, Any]:
    """Curated founding charts (India 1947 and 1950, USA Sibly 1776, China 1949, UK 1801, Israel 1948, Germany 1990) with a reliability note for each. Contested conventions."""
    return C.list_world_charts()


@tool
def get_world_chart(chart_id: Optional[str] = None, when: Optional[str] = None, tz: Optional[str] = None, latitude: Optional[float] = None,
                    longitude: Optional[float] = None, zodiac: str = "tropical", ayanamsa: str = "LAHIRI", house_system: str = "placidus",
                    display_tz: Optional[str] = None) -> dict[str, Any]:
    """Chart of a curated founding (chart_id from list_world_charts) or of your own event (when + tz + latitude + longitude). Use zodiac='sidereal' and
    house_system='whole_sign' for the Jyotisha view."""
    return C.world_chart(chart_id, when, tz, latitude, longitude, zodiac, ayanamsa, house_system, display_tz)


@tool
def transits_to_chart(chart_id: Optional[str] = None, when: Optional[str] = None, tz: Optional[str] = None, latitude: Optional[float] = None,
                      longitude: Optional[float] = None, on_date: Optional[str] = None, zodiac: str = "tropical", ayanamsa: str = "LAHIRI",
                      house_system: str = "placidus", transiting: Optional[list[str]] = None, orb: float = 3.0,
                      display_tz: Optional[str] = None) -> dict[str, Any]:
    """Transiting-to-natal contacts (conjunction, opposition, square, trine, sextile within `orb`) between slow planets (default Mars, Jupiter, Saturn, Uranus, Neptune,
    Pluto, nodes) and the planets/Ascendant/Midheaven of a founding chart, plus which natal house each transiter occupies. Date default now."""
    return C.transits_to_chart(chart_id, when, tz, latitude, longitude, on_date, zodiac, ayanamsa, house_system, transiting, orb, display_tz)


@tool
def get_planetary_returns(planet: str = "Saturn", chart_id: Optional[str] = None, when: Optional[str] = None, tz: Optional[str] = None,
                          latitude: Optional[float] = None, longitude: Optional[float] = None, start: Optional[str] = None, end: Optional[str] = None,
                          zodiac: str = "tropical", ayanamsa: str = "LAHIRI", display_tz: Optional[str] = None) -> dict[str, Any]:
    """Exact dates a transiting planet returns to its position in a founding chart (e.g. Saturn or Pluto return), with all retrograde passes and the chart's age."""
    return C.planetary_returns(chart_id, when, tz, latitude, longitude, planet, start, end, zodiac, ayanamsa, display_tz)


# ---------------------------------------------------------------------------------------------
# Vedic
# ---------------------------------------------------------------------------------------------
@tool
def get_samvatsara(year: int) -> dict[str, Any]:
    """Jovian-cycle (60-year) name of the lunar year starting at Ugadi of the given Gregorian year (southern convention: 2026 = Parabhava, 2027 = Plavanga)."""
    return V.samvatsara_for(year)


@tool
def get_ugadi(year: int, latitude: float = 28.6139, longitude: float = 77.2090, tz: str = "Asia/Kolkata", ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    """Chaitra Shukla Pratipada (Ugadi / Gudi Padwa) for a place: the Chaitra new moon, the day Pratipada is present at sunrise (handling kshaya tithi) and Mesha Sankranti."""
    return V.ugadi(year, latitude, longitude, tz, ayanamsa)


@tool
def get_nava_nayaka(year: int, latitude: float = 17.385, longitude: float = 78.4867, tz: str = "Asia/Kolkata", ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    """The nine offices of the Samvatsara (Raja, Mantri, Senadhipati, Arghadhipati, Meghadhipati, Sasyadhipati, Rasadhipati, Dhanyadhipati, Nirasadhipati) from the weekday
    lords of Ugadi and of the Sun's entries into Mesha, Simha, Mithuna, Ardra, Karka, Tula, Dhanu, Makara. Shows the civil-weekday lord and the sunrise-weekday lord and
    flags where they differ; includes the malefic/benefic tally rule. Almanacs may disagree for the same year."""
    return V.nava_nayaka(year, latitude, longitude, tz, ayanamsa)


@tool
def get_sun_nakshatra_entry(year: int, nakshatra: str = "Ardra", tz: str = "UTC", ayanamsa: str = "LAHIRI", latitude: Optional[float] = None,
                            longitude: Optional[float] = None) -> dict[str, Any]:
    """Moment the Sun enters a nakshatra (sidereal), with the weekday lord. Ardra Pravesh (~22 June) is the monsoon marker; Rohini, Mrigashira etc. are also watched.
    Add latitude/longitude to see the sunrise-weekday alternative."""
    return V.sun_nakshatra_entry(year, nakshatra, tz, ayanamsa, latitude, longitude)


@tool
def get_kurma_chakra(nakshatra: Optional[str] = None, planet: Optional[str] = None, when: Optional[str] = None, tz: str = "UTC", ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    """Kurma Chakra (Brihat Samhita ch. 14): the nine nakshatra triads and directions of India. Give a nakshatra for its division, or a planet (and date) for the
    division of the nakshatra it occupies. No arguments: the full scheme."""
    return V.kurma_chakra(nakshatra, planet, when, tz, ayanamsa)


@tool
def get_graha_yuddha(start: Optional[str] = None, end: Optional[str] = None, zodiac: str = "sidereal", ayanamsa: str = "LAHIRI", tz: str = "UTC") -> dict[str, Any]:
    """Planetary wars (conjunction within 1 degree of longitude) among Mars, Mercury, Jupiter, Venus, Saturn: exact date, window, latitude difference and the more
    northern planet (one classical winner rule; authors differ). Default window now to +2 years (max 10)."""
    a, b = E.window(start, end, tz, 2.0, 10.0)
    return {"wars": V.graha_yuddha(a, b, zodiac, ayanamsa, tz),
            "note": "Brihat Samhita ch. 17 and later texts disagree on how the victor is decided; only the latitude rule is shown."}


if __name__ == "__main__":  # pragma: no cover
    mcp.run(transport="stdio")
