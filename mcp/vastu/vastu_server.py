"""Vastu MCP server: Vastu Shastra x Jyotish (astrology of a person). Free and local: Swiss Ephemeris + rule tables, no web APIs.

Knowledge tools take no birth data. Person tools take the owner's birth `state`. Muhurta tools take the house's place (timezone, lat, lon).
Everything is rule-based tradition with the rule, source tier and any school disagreement returned alongside; nothing is a prediction.
Run as a script (NOT `python -m`) so the folder name `mcp` does not shadow the official `mcp` SDK:

    python mcp/vastu/main.py            # stdio
    python mcp/vastu/main.py --http     # streamable-http on 127.0.0.1:8080/mcp
"""

from __future__ import annotations

import functools
import inspect
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

import vastu_ayadi as A
import vastu_chart as CH
import vastu_data as D
import vastu_engine as E
import vastu_geometry as G
import vastu_knowledge as K
import vastu_panchang as P
from vastu_chart import ChartState, build_chart
from vastu_geometry import VastuError

mcp = FastMCP(
    "vastu",
    instructions=(
        "Vastu Shastra joined to Jyotish: how a person's birth chart relates to a home. Sidereal zodiac (default Lahiri). "
        "Start with vastu_overview. Knowledge tools (no birth data): list_zones, explain_zone, planet_direction_map, get_mandala, list_entrance_padas, "
        "check_entrance (32 padas, Brihat Samhita), room_guide, check_room_layout, plot_guidance, get_remedies, ayadi_calculate, ayadi_suggest_dimensions, "
        "explain_term, vastu_sources. Person tools (pass the owner's birth `state`, same shape as other astrology MCPs): get_birth_profile, "
        "get_personal_directions, recommend_main_entrance, recommend_facing (sleeping/work/study/puja), recommend_rooms_for_person, analyze_fourth_house, "
        "get_zone_care_for_person, check_house_for_person, analyze_household, property_timing; vastu_by_name when the birth time is unknown. "
        "Muhurta tools (place = timezone + latitude + longitude of the HOUSE): get_panchang, check_muhurta, find_muhurta_dates, foundation_start_corner. "
        "Results are traditional rules with sources and school disagreements shown; they are not predictions and not engineering or legal advice."
    ),
)

STATE_HELP = ("Birth state: {date:'YYYY-MM-DD', time:'HH:MM', latitude, longitude, timezone:'Asia/Kolkata', ayanamsa:'LAHIRI', node_type:'mean'} "
              "or {manual_longitudes:{Lagna, Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu}} (sidereal degrees).")
DISCLAIMER = ("Traditional Vastu/Jyotish rules. No controlled evidence that these placements change outcomes; do not make costly structural or "
              "financial decisions from this alone (see vastu_sources for limitations).")


def tool(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Register `fn` as an MCP tool; engine errors become clean tool errors."""

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except (VastuError, CH.ChartError) as exc:
            raise ValueError(str(exc)) from exc

    if "state" in inspect.signature(fn).parameters and wrapper.__doc__:
        wrapper.__doc__ = wrapper.__doc__.rstrip() + " " + STATE_HELP
    mcp.tool()(wrapper)
    return wrapper


def _chart(state: ChartState) -> CH.Chart:
    return build_chart(state)


def _nearest8(zone: str) -> List[str]:
    z = G.norm_zone(zone)
    if z == "CENTER":
        return []
    return [z] if z in D.DIKPALA else list(D.ZONE_NEIGHBOURS[z])


class Place(BaseModel):
    timezone: str = Field(..., description="IANA zone of the house, e.g. Asia/Kolkata")
    latitude: float = Field(..., description="Degrees north")
    longitude: float = Field(..., description="Degrees east")


class Member(BaseModel):
    state: ChartState
    role: str = Field("adult", description="head | spouse | adult | elder | child")


# --------------------------------------------------------------------------------------------------------------------
# knowledge tools
# --------------------------------------------------------------------------------------------------------------------
@tool
def vastu_overview() -> dict:
    """What this server does, how its tools fit together, which rules are classical vs modern-school, and the honest limitations."""
    return {"purpose": "Connect a person's birth chart (Jyotish) with Vastu Shastra: directions, rooms, entrance, dimensions and timing.",
            "workflow": ["1. get_birth_profile(state) to see the chart facts used.", "2. recommend_main_entrance / recommend_facing / recommend_rooms_for_person for personal choices.",
                         "3. check_entrance and check_room_layout against classical rules; check_house_for_person to do everything in one report.",
                         "4. ayadi_calculate for dimensions; check_muhurta / find_muhurta_dates for griha pravesha and bhumi pujan timing."],
            "source_tiers": {"classical": "Brihat Samhita pada effects, BPHS sign directions/digbala, Ayadi formulae",
                             "modern_school": "16-zone intermediate uses, room tables as commonly taught",
                             "heuristic": "chart-to-direction scoring is a transparent synthesis, not a classical algorithm"},
            "limitations": K.LIMITATIONS, "state_help": STATE_HELP, "disclaimer": DISCLAIMER}


@tool
def list_zones(include_16: bool = True) -> dict:
    """The 8 Dikpala directions (deity, planet, element, themes) and, with include_16, the 16 zones (each = 2 outer padas, with modern-school uses)."""
    out: Dict[str, Any] = {"directions8": [G.zone_card(d) for d in D.DIRS8], "centre": G.zone_card("CENTER")}
    if include_16:
        out["zones16"] = [G.zone_card(z) for z in D.ZONES16]
    out["note"] = "Element of the West zone: 'space' in MahaVastu-style schools, 'water' (Varuna) in others; shown as Space here."
    return out


@tool
def explain_zone(zone: str) -> dict:
    """One zone in detail: deity, planet, element, outer padas, usual rooms, what to avoid, and care advice. Accepts N, NE, ..., 16-zone names (NNE), or CENTER."""
    z = G.norm_zone(zone)
    card = G.zone_card(z)
    rooms_ideal = [r for r, v in K.ROOMS.items() if z in v["ideal"]]
    rooms_avoid = [r for r, v in K.ROOMS.items() if z in v["avoid"]]
    card["rooms_ideal_here"] = rooms_ideal
    card["rooms_to_avoid_here"] = rooms_avoid
    if z in D.DIKPALA:
        card["planet_care"] = K.PLANET_ZONE_CARE[D.DIKPALA[z]["planet"]]
    return card


@tool
def planet_direction_map() -> dict:
    """Planet-to-direction tables: Dikpala pairing (used for zones) and digbala (house of directional strength), with the Ketu caveat."""
    return {"dikpala": {p: {"direction": D.PLANET_DIR[p], "deity": D.DIKPALA[D.PLANET_DIR[p]]["deity"]} for p in D.PLANETS},
            "digbala": {p: {"house": D.DIGBALA_HOUSE[p], "direction": D.DIGBALA_DIR[p]} for p in D.DIGBALA_HOUSE},
            "sign_directions": {D.SIGNS[i]: D.SIGN_DIR[i] for i in range(12)},
            "notes": [D.PLANET_DIR_NOTE["Ketu"],
                      "Dikpala pairing (Sun E, Venus SE, Mars S, Rahu SW, Saturn W, Moon NW, Mercury N, Jupiter NE) assigns zones; digbala (Sun/Mars S, Moon/Venus N, "
                      "Saturn W, Jupiter/Mercury E) describes where a planet is strong in the chart. They differ on purpose."]}


@tool
def get_mandala(grid: int = 81) -> dict:
    """Vastu Purusha Mandala layout summary: 81 (45 devatas: 32 outer, 13 inner), 64 (Manduka) or 9 (simplified)."""
    return G.mandala_layout(grid)


@tool
def list_entrance_padas(side: Optional[str] = None) -> dict:
    """The 32 outer padas with devata, classical effect (Brihat Samhita 53) and valence. `side` N/E/S/W limits to one side; counting starts at the NW corner for N, NE for E, SE for S, SW for W."""
    sides = [G.norm_side(side)] if side else D.PADA_SIDES
    out = {s: G.side_padas(s) for s in sides}
    aus = [f"{p['label']} {p['devata']}" for s in sides for p in out[s] if p["valence"] == "auspicious"]
    return {"sides": out, "auspicious": aus, "count_auspicious": len(aus),
            "source": "Brihat Samhita 53.71-75, via Bhat", "note": "Corner padas count with the adjacent side. Some modern guides rate Vitatha (S3), Sugriva (W3) and Pushpadanta (W4) differently; see tradition_note."}


@tool
def check_entrance(side: Optional[str] = None, pada_number: Optional[int] = None, bearing: Optional[float] = None,
                   door_offset: Optional[float] = None, frontage: Optional[float] = None) -> dict:
    """Locate a main door on the 32-pada ring and return the devata, classical effect, valence and good alternatives on that side.
    Give EITHER `bearing` (degrees clockwise from true north, plot centre to door), OR `side` (N/E/S/W) + `pada_number` (1-8), OR `side` + `door_offset` + `frontage`."""
    return G.check_entrance(side, pada_number, bearing, door_offset, frontage)


@tool
def room_guide(room: Optional[str] = None) -> dict:
    """Ideal / acceptable / avoid zones for a room (kitchen, master_bedroom, pooja_room, toilet, staircase, water tank, ...). Omit `room` to list all."""
    return K.room_guide(room)


@tool
def check_room_layout(rooms: Dict[str, str]) -> dict:
    """Rate a layout: map room -> zone, e.g. {'kitchen':'SE','master_bedroom':'SW','toilet':'NE'}. Zones: 8 directions, CENTER, or 16-zone names (NNE...)."""
    res = K.check_layout(rooms)
    fixes = []
    for r in res["results"]:
        if r["rating"] in ("avoid", "borderline"):
            key = K.ROOM_ZONE_TO_REMEDY.get((r["room"], r["zone"]))
            if key:
                fixes.append({"room": r["room"], "zone": r["zone"], "remedy_key": key, "title": K.REMEDIES[key]["title"]})
    res["remedies_available"] = fixes
    res["disclaimer"] = DISCLAIMER
    return res


@tool
def plot_guidance(shape: Optional[str] = None, length: Optional[float] = None, breadth: Optional[float] = None, slope: Optional[str] = None,
                  extension: Optional[str] = None, cut: Optional[str] = None, road_side: Optional[str] = None) -> dict:
    """Plot checks: shape (square, rectangle, long_rectangle, circular, triangular, l_shaped, irregular, trapezoid) or length+breadth; slope (direction that is LOWER, or flat/center_high); extension/cut direction; road side."""
    return K.plot_guidance(shape, length, breadth, slope, extension, cut, road_side)


@tool
def get_remedies(defect: Optional[str] = None, room: Optional[str] = None, zone: Optional[str] = None) -> dict:
    """Remedies for a common defect (e.g. kitchen_in_ne, toilet_in_ne, ne_cut, entrance_in_south) or for a room+zone pair. Structural fixes first; symbolic ones are labelled. No args lists available keys."""
    return K.get_remedies(defect, room, zone)


@tool
def ayadi_calculate(length: float, breadth: float, height: Optional[float] = None, unit: str = "feet", measure_basis: str = "as_given",
                    use_perimeter: bool = False, facing: Optional[str] = None, owner: Optional[ChartState] = None) -> dict:
    """Ayadi-shadvarga: Aya, Vyaya, Rksha, Yoni (and Vara/Tithi from height). With `owner`, the Rksha star is judged by Tara Bala from the owner's birth star.
    unit: feet, hasta, meters, inches, cm. measure_basis 'as_given' uses the number in your unit (rounded); 'hasta' converts to hasta (1 hasta = 1.5 ft)."""
    nk = None
    if owner is not None:
        nk, _ = CH.nakshatra_of(_chart(owner).lon["Moon"])
    f = G.norm_dir(facing) if facing else None
    res = A.ayadi(length, breadth, height, unit, measure_basis, use_perimeter, nk, f)
    res["disclaimer"] = "Ayadi is traditional numerology on dimensions, not building science."
    return res


@tool
def ayadi_suggest_dimensions(length: float, breadth: float, unit: str = "feet", measure_basis: str = "as_given", tolerance: int = 3,
                             use_perimeter: bool = False, owner: Optional[ChartState] = None, max_results: int = 8) -> dict:
    """Nearest whole-unit length/breadth pairs that pass Aya>Vyaya and odd Yoni (and a non-bad Tara vs the owner's birth star when `owner` is given)."""
    nk = None
    if owner is not None:
        nk, _ = CH.nakshatra_of(_chart(owner).lon["Moon"])
    return A.suggest_dimensions(length, breadth, unit, measure_basis, tolerance, nk, use_perimeter, max_results)


@tool
def explain_term(term: str) -> dict:
    """Plain-language definition of a Vastu/Jyotish term used by these tools (Brahmasthana, Ayadi, Tara Bala, Kharmas, ...)."""
    return K.explain_topic(term)


@tool
def vastu_sources() -> dict:
    """Sources behind each rule family, their reliability tier, and the honest limitations of Vastu/Jyotish claims."""
    return {"sources": K.SOURCES, "limitations": K.LIMITATIONS, "glossary_terms": sorted(K.GLOSSARY)}


# --------------------------------------------------------------------------------------------------------------------
# person tools
# --------------------------------------------------------------------------------------------------------------------
@tool
def get_birth_profile(state: ChartState) -> dict:
    """Chart facts used by every personal tool: lagna, Moon sign/nakshatra, planets with house/dignity/combustion/digbala, house lords and occupants.
    """
    return E.birth_profile(_chart(state))


@tool
def get_personal_directions(state: ChartState, focus: str = "home") -> dict:
    """Ranked direction affinity for a person with every contributing reason. focus: home | work | study | puja. Heuristic synthesis of sign directions, Dikpala planets, digbala, dignity and house lords.
    """
    res = E.direction_scores(_chart(state), focus)
    res["disclaimer"] = DISCLAIMER
    return res


@tool
def recommend_main_entrance(state: ChartState) -> dict:
    """Which entrance direction suits the owner (classical baseline + personal affinity) with the nearest auspicious padas for each direction.
    """
    res = E.recommend_entrance(_chart(state))
    res["disclaimer"] = DISCLAIMER
    return res


@tool
def recommend_facing(state: ChartState, purpose: str = "sleeping") -> dict:
    """Personal facing/head direction. purpose: sleeping (head direction), work (face while working), study, puja (worshipper faces).
    """
    fn = {"sleeping": E.recommend_sleeping, "work": E.recommend_work_facing, "study": E.recommend_study_facing, "puja": E.recommend_puja_facing}.get(purpose.strip().lower())
    if fn is None:
        raise VastuError("purpose must be sleeping, work, study or puja")
    res = fn(_chart(state))
    res["disclaimer"] = DISCLAIMER
    return res


@tool
def recommend_rooms_for_person(state: ChartState, rooms: List[str]) -> dict:
    """For each requested room (master_bedroom, kitchen, study_room, pooja_room, home_office, ...), rank the classically permitted zones by the owner's personal affinity.
    """
    res = E.recommend_rooms(_chart(state), rooms)
    res["disclaimer"] = DISCLAIMER
    return res


@tool
def analyze_fourth_house(state: ChartState) -> dict:
    """The house/property house (4th) of the chart: sign, lord, occupants, aspects, Mars as bhumi karaka, with rule-tagged classical indications. Not a prediction.
    """
    return E.fourth_house(_chart(state))


@tool
def get_zone_care_for_person(state: ChartState) -> dict:
    """Zones (by planet) that need extra care because their planet is debilitated, combust, in a dusthana or a node in a kendra, plus naturally supported zones.
    """
    return E.planetary_zone_care(_chart(state))


@tool
def property_timing(state: ChartState, from_year: int, to_year: int) -> dict:
    """Vimshottari dasha/antardasha windows ruled by the 4th lord/occupants (primary) or Mars/11th lord (secondary), plus Jupiter transits activating the 4th, and their overlaps. Needs birth date/time/place.
    """
    return E.property_timing(_chart(state), from_year, to_year)


@tool
def vastu_by_name(name: str) -> dict:
    """Fallback when the birth time is unknown: naam-nakshatra from the first syllable of the name, its rashi and supportive directions. Low confidence."""
    return E.vastu_by_name(name)


@tool
def analyze_household(members: List[Member]) -> dict:
    """Merge several people's charts into one household entrance ranking (head 2, spouse 1.5, adult/elder 1, child 0.5) and suggest a bedroom zone for each."""
    res = E.household([(_chart(m.state), m.role) for m in members])
    res["disclaimer"] = DISCLAIMER
    return res


@tool
def check_house_for_person(state: ChartState, entrance_side: Optional[str] = None, entrance_pada: Optional[int] = None, entrance_bearing: Optional[float] = None,
                           rooms: Optional[Dict[str, str]] = None, length: Optional[float] = None, breadth: Optional[float] = None,
                           height: Optional[float] = None, unit: str = "feet") -> dict:
    """One integrated report for an existing/planned house: entrance (pada + personal fit), room layout (classical + personal fit), Ayadi with Tara Bala, and prioritised fixes.
    Entrance: give `entrance_bearing` or `entrance_side`+`entrance_pada`. Rooms: {room: zone}.
    """
    ch = _chart(state)
    home = E.direction_scores(ch, "home")
    nm = {r["direction"]: r["normalized"] for r in home["ranking"]}
    out: Dict[str, Any] = {"owner": ch.name, "supportive_directions": home["supportive_directions"], "caution_directions": home["caution_directions"]}
    fixes: List[Dict[str, Any]] = []
    good: List[str] = []
    if entrance_bearing is not None or (entrance_side and entrance_pada):
        ent = G.check_entrance(entrance_side, entrance_pada, entrance_bearing)
        z8 = _nearest8(ent["zone16"])
        pers = round(sum(nm[d] for d in z8) / max(1, len(z8)), 2) if z8 else 0.0
        ent["personal_alignment"] = {"zones": z8, "normalized": pers, "reading": "supportive" if pers > 0.5 else "caution" if pers < -0.5 else "neutral"}
        out["entrance"] = ent
        if ent["valence"] == "inauspicious":
            fixes.append({"priority": 1, "what": f"Main door on {ent['label']} {ent['devata']} ({ent['classical_effect']})",
                          "do": "Shift to an auspicious pada on the same side: " + ", ".join(ent["good_alternatives_on_side"]), "remedy_key": "main_door_in_inauspicious_pada"})
        elif ent["valence"] == "auspicious":
            good.append(f"Entrance on {ent['label']} {ent['devata']} is classically auspicious.")
        if ent["personal_alignment"]["reading"] == "caution":
            fixes.append({"priority": 3, "what": "Entrance direction is a caution direction for this chart", "do": "Weigh against the classical pada verdict; consider a porch/vestibule."})
    if rooms:
        lay = K.check_layout(rooms)
        for r in lay["results"]:
            z8 = _nearest8(r["zone"])
            r["personal_alignment"] = round(sum(nm[d] for d in z8) / max(1, len(z8)), 2) if z8 else 0.0
            if r["rating"] in ("avoid", "borderline"):
                key = K.ROOM_ZONE_TO_REMEDY.get((r["room"], r["zone"]))
                fixes.append({"priority": 2 if r["rating"] == "avoid" else 4, "what": f"{r['room']} in {r['zone']} ({r['rating']})",
                              "do": (K.REMEDIES[key]["structural"][0] if key else f"See room_guide for ideal zones for {r['room']}."), "remedy_key": key})
            elif r["rating"] == "ideal":
                good.append(f"{r['room']} in {r['zone']} is ideal.")
        out["layout"] = lay
    if length and breadth:
        nk, _ = CH.nakshatra_of(ch.lon["Moon"])
        ay = A.ayadi(length, breadth, height, unit, "as_given", False, nk, None)
        out["ayadi"] = ay
        if not ay["verdict"]["core_checks_pass"]:
            fixes.append({"priority": 3, "what": "Ayadi core checks fail", "do": "Try ayadi_suggest_dimensions for nearby passing sizes: " + "; ".join(ay["verdict"]["issues"])})
    fixes.sort(key=lambda f: f["priority"])
    out["strengths"] = good
    out["prioritised_fixes"] = fixes
    out["summary"] = f"{len(fixes)} item(s) to review; {len(good)} strength(s) noted."
    out["disclaimer"] = DISCLAIMER
    return out


# --------------------------------------------------------------------------------------------------------------------
# muhurta tools
# --------------------------------------------------------------------------------------------------------------------
@tool
def get_panchang(date: str, time: str, place: Place, ayanamsa: str = "LAHIRI") -> dict:
    """Panchang at a local moment: tithi, nakshatra, karana, weekday (vara), lunar month (amanta, adhika flag), sunrise/sunset, Rahu Kala, rising sign."""
    local = CH.parse_local(date, time)
    ctx = P.DayContext(local, place.timezone, place.latitude, place.longitude, ayanamsa.upper())
    p = P.panchang_at(ctx, local)
    p.pop("jd_ut", None)
    return {"local_time": f"{date} {time}", "panchang": p, "month_detail": ctx.month,
            "combustion": {k: v for k, v in ctx.combust.items()}}


@tool
def check_muhurta(date: str, time: str, place: Place, kind: str = "griha_pravesha", owner: Optional[ChartState] = None, ayanamsa: str = "LAHIRI") -> dict:
    """Judge a specific moment for griha_pravesha | vastu_puja | bhumi_pujan | shilanyasa | construction_start: month, tithi, nakshatra, weekday, karana, Rahu Kala, lagna, Guru/Shukra asta; with `owner`, Tara Bala and Chandra Bala."""
    return P.check_moment(date, time, place.timezone, place.latitude, place.longitude, kind, _chart(owner) if owner else None, ayanamsa.upper())


@tool
def find_muhurta_dates(start_date: str, end_date: str, place: Place, kind: str = "griha_pravesha", owner: Optional[ChartState] = None,
                       top_n: int = 15, include_acceptable: bool = True, ayanamsa: str = "LAHIRI") -> dict:
    """Scan up to 400 days for candidate dates/time windows for the event kind, best first. Blockers (adhika, avoided month/tithi/nakshatra, Rahu Kala, Vishti, Guru/Shukra asta) remove slots; `owner` adds Tara/Chandra Bala."""
    return P.find_dates(start_date, end_date, place.timezone, place.latitude, place.longitude, kind, _chart(owner) if owner else None, ayanamsa.upper(), top_n, include_acceptable)


@tool
def foundation_start_corner(date: str, place: Place, ayanamsa: str = "LAHIRI") -> dict:
    """Traditional Rahu-mukha rule for which corner to start digging, from the Sun's sidereal sign on that date. Sources differ; treat as low confidence and confirm with a priest."""
    local = CH.parse_local(date, "12:00")
    jd = CH.julday_utc(CH.to_utc(local, place.timezone, None))
    sun, _ = P.sun_moon(jd, ayanamsa.upper())
    sg = CH.sign_of(sun)
    res = P.rahu_mukha(sg)
    res["date"] = date
    res["sun_sign"] = D.SIGNS[sg]
    return res
