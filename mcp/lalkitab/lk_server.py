"""Lal Kitab MCP server (FastMCP). Tools return plain JSON-serialisable dicts; logic lives in lk_engine / lk_data / lk_knowledge."""
from __future__ import annotations

import os
import sys
from datetime import date
from typing import Any, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.fastmcp import FastMCP  # noqa: E402

import lk_data as D  # noqa: E402
import lk_engine as E  # noqa: E402
import lk_knowledge as K  # noqa: E402
import lk_search as S  # noqa: E402

INSTRUCTIONS = """\
Lal Kitab (the 'Red Book', 1939-1952, attributed to Pt. Roop Chand Joshi): a knowledge base plus a chart engine for its fixed-sign house system.

How to use well:
- Start with lk_overview. Facts about planets/houses: lk_get_planet, lk_get_house, lk_friendship, lk_dignity_tables. Concepts: lk_glossary, lk_concept, lk_search.
- For a person's chart give EITHER `placements` ({"Sun": 1, "Moon": 4, ...} = house numbers of the Lal Kitab teva) OR birth data
  (birth_datetime 'YYYY-MM-DDTHH:MM', latitude, longitude, and timezone OR utc_offset_hours). lk_cast_teva builds placements; lk_analyze runs everything on them.
- Rules come from modern compilations that sometimes disagree; every rule shows a tier (B named compilation, C aggregator, V variants) and the variants.
  Report variants instead of one confident answer. The Urdu originals were not consulted.
- Debts (rin), masnui planets, sleeping planets and remedies are pattern matches under stated rules. Never present them as predictions, as a cause of anyone's suffering,
  or as medical, legal or financial advice. Remedies are cultural practices; never suggest anything that harms a person or an animal.
- Not implemented (be honest about it): the annual chart (varshphal, needs the book's 120-row table) and the full house-to-house drishti table.
"""

mcp = FastMCP("lalkitab", instructions=INSTRUCTIONS)


# ------------------------------------------------------------------ helpers
def _resolve(placements: Optional[dict], birth_datetime: Optional[str], latitude: Optional[float], longitude: Optional[float],
             timezone: Optional[str], utc_offset_hours: Optional[float], ayanamsa: str, node: str) -> tuple:
    if placements and birth_datetime:
        raise E.LalKitabError("give placements OR birth data, not both")
    if placements:
        return E.normalize_placements(placements), None
    if birth_datetime:
        if latitude is None or longitude is None:
            raise E.LalKitabError("birth data needs latitude and longitude")
        cast = E.cast_teva(birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)
        return cast["placements"], cast
    raise E.LalKitabError("give `placements` (planet -> house) or birth data (birth_datetime, latitude, longitude, timezone/utc_offset_hours)")


def _age(age: Optional[int], birth_datetime: Optional[str], on_date: Optional[str]) -> Optional[int]:
    """Running age: explicit `age`, or from birth_datetime and on_date (default: no age)."""
    if age is not None:
        return int(age)
    if birth_datetime and on_date:
        try:
            on = date.fromisoformat(on_date)
        except ValueError as exc:
            raise E.LalKitabError("on_date must be YYYY-MM-DD") from exc
        return E.running_age(E.parse_local(birth_datetime).date(), on)
    return None


def _planet(name: str) -> str:
    return E.canon_planet(name)


def _house(h: int) -> int:
    try:
        h = int(h)
    except (TypeError, ValueError) as exc:
        raise E.LalKitabError("house must be an integer 1..12") from exc
    if not 1 <= h <= 12:
        raise E.LalKitabError("house must be 1..12")
    return h


# ------------------------------------------------------------------ knowledge tools
@mcp.tool()
def lk_overview() -> dict:
    """What Lal Kitab is, what this server contains, how the pieces fit, and what it does NOT do."""
    return {"summary": K.HISTORY["summary"],
            "system": ["Fixed-sign houses (house 1 = Aries ... 12 = Pisces); planets judged by house, company and ownership.",
                       "Own friend/enemy table, pakka ghar, exaltation/debilitation houses, house-based aspects.",
                       "Nine debts (rin), artificial (masnui) planets, sleeping planets/houses, a 35-year cycle, low-cost remedies."],
            "tools": {"facts": ["lk_get_planet", "lk_get_house", "lk_friendship", "lk_dignity_tables", "lk_drishti", "lk_list_rin", "lk_masnui_table", "lk_cycle_35",
                                "lk_glossary", "lk_concept", "lk_history", "lk_sources", "lk_search", "lk_remedy_themes", "lk_limits"],
                      "chart": ["lk_cast_teva", "lk_analyze", "lk_planet_in_house", "lk_check_rin", "lk_find_masnui", "lk_sleeping", "lk_cycle_position", "lk_remedy_overview"]},
            "evidence_tiers": {"B": "named modern compilation", "C": "commercial/aggregator page", "V": "sources disagree; variants listed"},
            "limits": K.LIMITS}


@mcp.tool()
def lk_history() -> dict:
    """The five Lal Kitab volumes (1939-1952), the attributed author, publication facts and the open disputes about authorship."""
    return K.HISTORY


@mcp.tool()
def lk_limits() -> dict:
    """Everything this server does not do or cannot vouch for (read before relying on any output)."""
    return {"limits": K.LIMITS, "remedy_disclaimer": K.REMEDY_DISCLAIMER}


@mcp.tool()
def lk_get_planet(planet: str) -> dict:
    """Profile of one planet in Lal Kitab terms: nature, friends/enemies/neutrals, pakka ghar, exaltation/debilitation houses, Kaal Purush houses,
    ages in the 35-year cycle, and remedy themes. `planet` accepts English or Hindi names (Surya, Chandra, Mangal, Budh, Guru, Shukra, Shani)."""
    p = _planet(planet)
    info = D.PLANET_INFO[p]
    start = 0
    slot = None
    for name, years in D.CYCLE_35:
        if name == p:
            slot = {"ages_cycle_1": "%d-%d" % (start + 1, start + years), "years": years}
        start += years
    return {"planet": p, "hindi": D.HINDI[p], "nature": info["nature"], "relations": info["relations"], "pakka_note": info["pakka_note"],
            "friendship": D.FRIENDSHIP[p], "pakka_ghar": D.PAKKA_GHAR[p], "exalted_houses": D.EXALTED[p], "exalted_variants": D.EXALTED_ALT.get(p, []),
            "debilitated_houses": D.DEBILITATED[p], "kaal_purush_houses": [h for h, ls in D.HOUSE_LORD.items() if p in ls],
            "cycle_35": slot, "fruition_age": list(D.FRUITION_AGES.get(p, ())) or None,
            "remedy_themes": [{"theme": t, "origin": o} for t, o in K.REMEDY_THEMES[p]], "remedy_disclaimer": K.REMEDY_DISCLAIMER, "tier": "B/V"}


@mcp.tool()
def lk_get_house(house: int) -> dict:
    """One house of the fixed-sign teva: its sign, lords, planets at home there, themes, dignity roles, awakening planet, linked houses and documented aspects."""
    h = _house(house)
    return {"house": h, "sign": D.HOUSE_SIGN[h], "kaal_purush_lords": D.HOUSE_LORD[h], "at_home_planets": E.owners(h), "themes": D.HOUSE_THEMES[h],
            "exalts_here": [p for p, hs in D.EXALTED.items() if h in hs], "debilitated_here": [p for p, hs in D.DEBILITATED.items() if h in hs],
            "pakka_ghar_of": [p for p, hs in D.PAKKA_GHAR.items() if h in hs], "awakening_planet": D.AWAKENING_PLANET[h],
            "linked_houses": [l for l in D.HOUSE_LINKS if h in l["houses"]],
            "documented_aspects": [r for r in D.DRISHTI_ROWS if r["from"] == h or h in r["to"]], "kendra": h in D.KENDRA, "tier": "B"}


@mcp.tool()
def lk_friendship(planet: Optional[str] = None, other: Optional[str] = None) -> dict:
    """Lal Kitab's own friend/enemy/neutral table (differs from Parashari). Give `planet` for one row, plus `other` for how planet regards other (one-sided entries respected)."""
    if planet is None:
        return {"table": D.FRIENDSHIP, "variants": D.FRIENDSHIP_VARIANTS, "tier": "B/V"}
    a = _planet(planet)
    out = {"planet": a, **D.FRIENDSHIP[a], "variants": D.FRIENDSHIP_VARIANTS}
    if other:
        b = _planet(other)
        out["compare"] = {"%s_regards_%s" % (a, b): E.relation(a, b), "%s_regards_%s" % (b, a): E.relation(b, a)}
    return out


@mcp.tool()
def lk_dignity_tables() -> dict:
    """Pakka ghar, exaltation and debilitation houses, Kaal Purush house lords and the awakening planet of each house, with the variants where authors differ."""
    return {"kaal_purush": {str(h): {"sign": D.HOUSE_SIGN[h], "lords": D.HOUSE_LORD[h]} for h in range(1, 13)}, "pakka_ghar": D.PAKKA_GHAR, "pakka_variants": D.PAKKA_VARIANTS,
            "exalted": D.EXALTED, "exalted_variants": D.EXALTED_ALT, "debilitated": D.DEBILITATED,
            "awakening_planet": {str(h): p for h, p in D.AWAKENING_PLANET.items()}, "tier": "B/V"}


@mcp.tool()
def lk_drishti() -> dict:
    """Lal Kitab aspects (house to house, not planet to planet). PARTIAL table: only rows that could be read in sources."""
    return {"rows": D.DRISHTI_ROWS, "note": D.DRISHTI_NOTE, "complete": False, "tier": "B"}


@mcp.tool()
def lk_list_rin() -> dict:
    """The nine debts (rin) with the planets and houses each rule checks, the theme each names, and where authors disagree."""
    return {"rules": D.RIN_RULES, "remedy_note": D.RIN_REMEDY_NOTE,
            "stance": "Diagnostic patterns in the book's frame (an obligation in the family line), not guilt, punishment or a cause of anyone's suffering."}


@mcp.tool()
def lk_masnui_table() -> dict:
    """The ten masnui (artificial planet) combinations: which two planets in one house are said to produce which third planet's nature."""
    return {"table": D.MASNUI, "note": D.MASNUI_NOTE, "tier": "C"}


@mcp.tool()
def lk_cycle_35() -> dict:
    """The 35-year planetary cycle (Saturn 6, Rahu 6, Ketu 3, Jupiter 6, Sun 2, Moon 1, Venus 3, Mars 6, Mercury 2) and the fruition/awakening ages."""
    return {"table": E.cycle_table(), "total_years": 35, "note": D.CYCLE_NOTE, "fruition_ages": {p: list(v) for p, v in D.FRUITION_AGES.items()},
            "fruition_note": D.FRUITION_NOTE, "tier": "B"}


@mcp.tool()
def lk_glossary(term: Optional[str] = None) -> dict:
    """Lal Kitab terms (teva, kaal purush, pakka ghar, rin, soya grah, masnui, grahphal, rashiphal, nabalig teva, upay...). Omit `term` for the whole list."""
    if term is None:
        return {"terms": K.GLOSSARY}
    key = term.strip().lower()
    hits = {k: v for k, v in K.GLOSSARY.items() if key == k or key in k or k in key}
    if not hits:
        raise E.LalKitabError("no glossary entry for %r; known terms: %s" % (term, ", ".join(K.GLOSSARY)))
    return {"terms": hits}


@mcp.tool()
def lk_concept(concept: Optional[str] = None) -> dict:
    """Short explanations: teva, dignity, sleeping, remedies, varshphal. Omit `concept` to list them."""
    if concept is None:
        return {"concepts": {k: v["title"] for k, v in K.CONCEPTS.items()}}
    key = concept.strip().lower()
    if key not in K.CONCEPTS:
        raise E.LalKitabError("unknown concept %r; options: %s" % (concept, ", ".join(K.CONCEPTS)))
    return K.CONCEPTS[key]


@mcp.tool()
def lk_sources() -> dict:
    """Every source consulted with its evidence tier and what it was used for."""
    return {"sources": K.SOURCES, "tiers": {"B": "named modern compilation", "C": "commercial/aggregator page", "V": "variants disagree"},
            "note": "None is the Urdu original. The Lal Kitab volumes themselves were not read."}


@mcp.tool()
def lk_search(query: str, kinds: Optional[list[str]] = None, limit: int = 8) -> dict:
    """Keyword search across glossary, concepts, history, debts, masnui, planets, houses, sources and limits. `kinds` can filter."""
    return S.search(query, limit, kinds)


@mcp.tool()
def lk_remedy_themes(planet: Optional[str] = None) -> dict:
    """Traditional remedy themes per planet (each marked 'read' in a consulted source or 'recalled' folk theme). Cultural practices only."""
    if planet:
        p = _planet(planet)
        return {"planet": p, "themes": [{"theme": t, "origin": o} for t, o in K.REMEDY_THEMES[p]], "disclaimer": K.REMEDY_DISCLAIMER}
    return {"themes": {p: [{"theme": t, "origin": o} for t, o in v] for p, v in K.REMEDY_THEMES.items()}, "disclaimer": K.REMEDY_DISCLAIMER}


# ------------------------------------------------------------------ chart tools
@mcp.tool()
def lk_cast_teva(birth_datetime: str, latitude: float, longitude: float, timezone: Optional[str] = None, utc_offset_hours: Optional[float] = None,
                 ayanamsa: str = "LAHIRI", node: str = "mean") -> dict:
    """Cast the Lal Kitab teva from birth data (Swiss Ephemeris, sidereal, whole-sign houses from the Ascendant, signs fixed to houses).
    birth_datetime = local 'YYYY-MM-DDTHH:MM'. Give timezone (IANA) OR utc_offset_hours. ayanamsa: LAHIRI (default), RAMAN, KP, FAGAN_BRADLEY, TRUE_CITRA. node: mean | true.
    Returns planet positions, the Ascendant and `placements` (planet -> house) ready for the other tools."""
    return E.cast_teva(birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)


@mcp.tool()
def lk_analyze(placements: Optional[dict[str, int]] = None, birth_datetime: Optional[str] = None, latitude: Optional[float] = None, longitude: Optional[float] = None,
               timezone: Optional[str] = None, utc_offset_hours: Optional[float] = None, ayanamsa: str = "LAHIRI", node: str = "mean",
               age: Optional[int] = None, on_date: Optional[str] = None) -> dict:
    """Full rule-based reading frame of a teva: dignity of every planet, empty houses, teva type, co-tenants, debts (rin), masnui planets, sleeping planets/houses,
    35-year cycle position (give `age`, or birth data plus `on_date` 'YYYY-MM-DD'), and planets with remedy themes. Not a prediction."""
    pl, cast = _resolve(placements, birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)
    out = E.analyze(pl, _age(age, birth_datetime, on_date))
    if cast:
        out["birth"] = {k: cast[k] for k in ("utc", "ayanamsa", "node", "ascendant", "warnings")}
    return out


@mcp.tool()
def lk_planet_in_house(planet: str, house: int) -> dict:
    """Rule-derived status of a planet in a house (pakka/exalted/debilitated/own/friend/enemy house, tone, house themes). No hand-written predictions."""
    return E.dignity(_planet(planet), _house(house))


@mcp.tool()
def lk_check_rin(placements: Optional[dict[str, int]] = None, birth_datetime: Optional[str] = None, latitude: Optional[float] = None, longitude: Optional[float] = None,
                 timezone: Optional[str] = None, utc_offset_hours: Optional[float] = None, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict:
    """Check the nine debt (rin) patterns on a teva. Reports matched planets/houses and the variants of each rule."""
    pl, _ = _resolve(placements, birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)
    return E.check_rin(pl)


@mcp.tool()
def lk_find_masnui(placements: Optional[dict[str, int]] = None, birth_datetime: Optional[str] = None, latitude: Optional[float] = None, longitude: Optional[float] = None,
                   timezone: Optional[str] = None, utc_offset_hours: Optional[float] = None, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict:
    """Find masnui (artificial planet) pairs: two planets in the same house that the table says produce a third planet's nature."""
    pl, _ = _resolve(placements, birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)
    return E.find_masnui(pl)


@mcp.tool()
def lk_sleeping(placements: Optional[dict[str, int]] = None, birth_datetime: Optional[str] = None, latitude: Optional[float] = None, longitude: Optional[float] = None,
                timezone: Optional[str] = None, utc_offset_hours: Optional[float] = None, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict:
    """Sleeping planets (aspected house empty) and empty houses with their awakening planet. Only documented aspect rows are evaluated; others are 'unevaluated'."""
    pl, _ = _resolve(placements, birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)
    return E.sleeping(pl)


@mcp.tool()
def lk_cycle_position(age: Optional[int] = None, birth_datetime: Optional[str] = None, on_date: Optional[str] = None) -> dict:
    """Which planet runs the general 35-year cycle at a running age (1 = first year of life until the first birthday). Give `age`, or birth_datetime and on_date 'YYYY-MM-DD'."""
    a = _age(age, birth_datetime, on_date)
    if a is None:
        raise E.LalKitabError("give age, or birth_datetime and on_date")
    return {"slot": E.cycle_slot(a), "note": D.CYCLE_NOTE}


@mcp.tool()
def lk_remedy_overview(placements: Optional[dict[str, int]] = None, birth_datetime: Optional[str] = None, latitude: Optional[float] = None, longitude: Optional[float] = None,
                       timezone: Optional[str] = None, utc_offset_hours: Optional[float] = None, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict:
    """Planets that the dignity rules mark weak, challenged or conflicted, with the traditional remedy themes for each. A reading frame, not a prescription."""
    pl, _ = _resolve(placements, birth_datetime, latitude, longitude, timezone, utc_offset_hours, ayanamsa, node)
    return E.remedy_overview(pl)


# ------------------------------------------------------------------ prompt + resource
@mcp.prompt()
def read_teva(placements_or_birth: str) -> str:
    """Guide for reading a Lal Kitab teva responsibly."""
    return ("Read this Lal Kitab teva using lk_analyze: %s\n"
            "Steps: 1) confirm the placements (or cast with lk_cast_teva), 2) list planet dignity and empty houses, 3) report debts, masnui and sleeping findings WITH their tiers and variants, "
            "4) mention remedy themes only as cultural practices, 5) end with the limits (no predictions, annual chart not included)." % placements_or_birth)


@mcp.resource("lalkitab://overview")
def overview_resource() -> str:
    return K.HISTORY["summary"]
