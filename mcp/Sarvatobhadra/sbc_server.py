"""Sarvatobhadra Chakra MCP server (81-cell nakshatra/rasi/tithi/akshara grid; transit vedha for muhurta and gochara).

Run as a script (NOT `python -m`) so this folder, not the project root, is on sys.path and the folder name `mcp` does not shadow the official `mcp` SDK:

    python mcp/Sarvatobhadra/main.py            # stdio
    python mcp/Sarvatobhadra/main.py --http     # streamable-http on 127.0.0.1:8080/mcp
"""

from __future__ import annotations

import functools
from typing import Any, Callable, Optional

from mcp.server.fastmcp import FastMCP

import sbc_data as D
import sbc_engine as E
from sbc_chart import ChartError, Moment, build_sky, clock_warning
from sbc_guide import GUIDE

mcp = FastMCP("sarvatobhadra")

_SCHOOL = f"Vedha school: one of {list(E.SCHOOLS)} (default all_three; see sarvatobhadra_guide topic 'schools')."
_MOON = "Moon nature rule: tithi_band (default), paksha or always_benefic."
_MERC = "Mercury nature rule: with_malefic (default) or always_benefic."


def _clean(o: Any) -> Any:
    if isinstance(o, dict):
        return {str(k) if isinstance(k, tuple) else k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(x) for x in o]
    return o


def tool(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Register `fn` as an MCP tool; engine errors become clean tool errors and tuples become lists."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return _clean(fn(*args, **kwargs))
        except (E.SBCError, ChartError) as exc:
            raise ValueError(str(exc)) from exc

    return mcp.tool()(wrapper)


def _sky_info(m: Moment, sky) -> dict[str, Any]:
    info = {"source": sky.source, "utc": sky.utc, "local": sky.local, "ayanamsa": sky.ayanamsa, "ayanamsa_value": None if sky.ayanamsa_value is None else round(sky.ayanamsa_value, 6),
            "tithi": sky.tithi, "tithi_group": D.TITHI_GROUPS[(sky.tithi - 1) % 5], "weekday": sky.weekday, "vara_note": sky.vara_note, "notes": list(sky.notes)}
    w = clock_warning(m)
    if w:
        info["notes"].append(w)
    return info


def _refs(natal: Optional[Moment], janma_nakshatra: Optional[str], rasi: Optional[str], name: Optional[str], tithi: Optional[int], vara: Optional[str],
          special_scheme: Optional[str], special_points: Optional[list[str]], extra_nakshatras: Optional[list[str]], extra_rasis: Optional[list[str]],
          karma_tithi: bool, dhana_tithi: bool, akshara: Optional[str], svara: Optional[str], include_lagna: bool = True, houses: Optional[list[int]] = None):
    info: dict[str, Any] = {}
    if houses and natal is None:
        raise E.SBCError("`houses` needs a `natal` moment (the houses are counted from its lagna). Without one, give the house signs as `extra_rasis`.")
    if natal is not None:
        refs, info = E.refs_from_natal(natal, name, "moon", special_scheme, special_points, karma_tithi, dhana_tithi, akshara, svara, include_lagna, houses)
        for nk in extra_nakshatras or []:
            n = D.norm_nak(nk)
            refs.append({"id": f"extra_nakshatra_{n.lower().replace(' ', '_')}", "type": "nakshatra", "label": f"Nakshatra {n}", "nakshatra": n, "cell": D.CELL_OF[("nakshatra", n)]})
        for rs in extra_rasis or []:
            s = D.norm_sign(rs)
            refs.append({"id": f"extra_rasi_{s.lower()}", "type": "rasi", "label": f"Rasi {s}", "rasi": s, "cell": D.CELL_OF[("rasi", s)]})
    else:
        refs = E.build_references(janma_nakshatra, rasi, name, tithi, vara, special_scheme, special_points, extra_nakshatras, extra_rasis, akshara, svara)
    return refs, info


@tool
def sarvatobhadra_guide(topic: Optional[str] = None) -> dict[str, Any]:
    """Methodology reference: construction of the 81-cell chakra, the three vedha schools (all_three / classical_single / predominance), motion, benefic-malefic and strength rules,
    special nakshatras, classical readings, limits, errata and sources. `topic` (optional) returns one key, e.g. 'schools', 'references', 'limits'."""
    if topic:
        if topic not in GUIDE:
            raise ValueError(f"Unknown topic '{topic}'. Topics: {list(GUIDE)}")
        return {topic: GUIDE[topic]}
    return GUIDE


@tool
def get_sbc_grid(include_cells: bool = True) -> dict[str, Any]:
    """The full 9x9 Sarvatobhadra Chakra: every cell with kind (nakshatra, vowel, consonant/akshara, rasi, tithi group), label and coordinates (row 0 = north, col 8 = east),
    a printable text grid, the ring structure and the counts (28 + 16 + 20 + 12 + 5 = 81). `include_cells`=false returns labels only."""
    return E.grid_report(include_cells)


@tool
def find_sbc_cell(query: str) -> dict[str, Any]:
    """Locate things on the chakra. `query` may be a nakshatra (any common spelling, incl. Abhijit), a sign (English or Sanskrit), a weekday, a tithi group (Nanda...), a tithi number
    1-30, a vowel (Devanagari or roman: a, aa, ri, am...) or an akshara (Devanagari or roman: ka, Da...). Returns every matching cell with row/col, kind and details."""
    return {"query": query, "matches": E.find_cells(query)}


@tool
def get_vedha_lines(nakshatra: str, graha: Optional[str] = None, motion: str = "mean", school: str = "all_three", sides_include_tithi_vara: bool = False) -> dict[str, Any]:
    """The lines a graha in `nakshatra` casts. Without `graha`: the raw geometry (front, left, right: every cell passed, start excluded). With `graha` (Sun..Ketu) and its `motion`
    ('retrograde' | 'swift' | 'mean'): which lines operate in the chosen school and which cells they strike (stars, aksharas, vowels, rasis, tithi/vara groups), plus the corner vowel and
    the letters that belong to that nakshatra. """
    nak = D.norm_nak(nakshatra)
    if graha is None:
        rl = E.raw_lines(nak)
        return {"nakshatra": nak, "from": E.cell_info(rl["cell"]), "wall": rl["side"],
                "lines": {d: [D.GRID_LABELS[r][c] for r, c in cells] for d, cells in rl["lines"].items()},
                "note": "left = diagonal on the zodiacal (clockwise) side, right = the retrograde side, front = straight across"}
    g = graha.strip().capitalize()
    if g not in D.GRAHAS:
        raise ValueError(f"graha must be one of {D.GRAHAS}")
    if motion not in ("retrograde", "swift", "mean"):
        raise ValueError("motion must be retrograde, swift or mean")
    lon = next(s for n, s, e in D.NAK28_BOUNDS if n == nak) + 0.01
    pc = E.pierce(g, lon, "retrograde" if g in ("Rahu", "Ketu") else motion, school, sides_include_tithi_vara)
    return {"graha": g, "nakshatra": nak, "motion": "retrograde" if g in ("Rahu", "Ketu") else motion, "school": school, "operating_lines": pc["directions"], "lines": pc["lines"],
            "struck_cells": [{"cell": D.GRID_LABELS[r][c], "by_lines": d} for (r, c), d in pc["cells"].items()], "extra_letters": pc["extra_letters"], "corner_vowel": pc["corner_vowel"]}


@tool
def get_sbc_transit(transit: Moment, school: str = "all_three", moon_rule: str = "tithi_band", mercury_rule: str = "with_malefic",
                    sides_include_tithi_vara: bool = False) -> dict[str, Any]:
    """The sky of a moment on the chakra: where the nine grahas stand (28-nakshatra scheme, pada, sign, motion, benefic/malefic nature and strength multiplier), the lines each casts and
    every cell struck, plus tithi group and vara. `transit`: date/time/place, now=true, or manual longitudes. """
    sky = build_sky(transit)
    return {"moment": _sky_info(transit, sky), **E.chakra_view(sky, school, moon_rule, mercury_rule, sides_include_tithi_vara)}


@tool
def get_natal_references(natal: Moment, name: Optional[str] = None, special_scheme: Optional[str] = "phaladeepika_28", special_points: Optional[list[str]] = None,
                         karma_tithi: bool = False, dhana_tithi: bool = False, akshara: Optional[str] = None, svara: Optional[str] = None,
                         include_lagna: bool = True, houses: Optional[list[int]] = None) -> dict[str, Any]:
    """The native's reference points on the chakra from a birth moment: janma nakshatra and its cell, Moon sign, janma tithi group, janma vara, the special nakshatras
    (default Karma, Sanghatika, Samudayika, Adhana, Vinashika; `special_scheme` phaladeepika_28 or rao_27; `special_points` picks others e.g. Jati, Desha, Abhisheka, Manasa, Sampat),
    optional name akshara/svara (`akshara` Devanagari and `svara` override the phonetic reading) and optionally Rao's karma/dhana tithi. Also the lagna sign (needs latitude/longitude; `include_lagna`)
    and the signs of `houses` of interest counted from the lagna (e.g. [10] for career; whole-sign). Special names accepted: Sampat, Naidhana (7th), Karma, Sanghatika, Samudayika, Adhana, Vinashika (Vainasika), Manasa, Jati, Desha, Abhisheka."""
    refs, info = _refs(natal, None, None, name, None, None, special_scheme, special_points, None, None, karma_tithi, dhana_tithi, akshara, svara, include_lagna, houses)
    return {"natal": info, "references": [{k: v for k, v in r.items()} for r in refs]}


@tool
def analyze_transit_vedha(
    transit: Moment, natal: Optional[Moment] = None, janma_nakshatra: Optional[str] = None, rasi: Optional[str] = None, name: Optional[str] = None,
    tithi: Optional[int] = None, vara: Optional[str] = None, special_scheme: Optional[str] = "phaladeepika_28", special_points: Optional[list[str]] = None,
    extra_nakshatras: Optional[list[str]] = None, extra_rasis: Optional[list[str]] = None, karma_tithi: bool = False, dhana_tithi: bool = False,
    akshara: Optional[str] = None, svara: Optional[str] = None, school: str = "all_three", moon_rule: str = "tithi_band", mercury_rule: str = "with_malefic",
    sides_include_tithi_vara: bool = False, grahas: Optional[list[str]] = None, include_lagna: bool = True, houses: Optional[list[int]] = None,
) -> dict[str, Any]:
    """The core reading: which transiting grahas pierce the native's points at the `transit` moment. Give `natal` (a birth moment) OR the explicit points `janma_nakshatra`, `rasi`,
    `name`, `tithi` (1-30), `vara` (weekday). Extra points: `extra_nakshatras`, `extra_rasis`, special nakshatras, and with `natal` the lagna sign and `houses` of interest (e.g. [5, 10]). For every point: the grahas piercing it with
    direction, nature, strength, classical effect and count reading; status (free / benefic / malefic / mixed / mitigated); and an overall tone and grade (clear, favourable,
    mild_caution, caution, strong_caution). A timing caution, not a prediction."""
    refs, info = _refs(natal, janma_nakshatra, rasi, name, tithi, vara, special_scheme, special_points, extra_nakshatras, extra_rasis, karma_tithi, dhana_tithi, akshara, svara,
                       include_lagna, houses)
    use = None
    if grahas:
        use = [x.strip().capitalize() for x in grahas]
        bad = [x for x in use if x not in D.GRAHAS]
        if bad:
            raise ValueError(f"Unknown grahas {bad}; use {D.GRAHAS}")
    sky = build_sky(transit)
    res, _ = E.analyze(refs, sky, school, moon_rule, mercury_rule, sides_include_tithi_vara, use)
    return {"transit": _sky_info(transit, sky), "natal": info or None, **res}


@tool
def check_muhurta(
    muhurta: Moment, natal: Optional[Moment] = None, janma_nakshatra: Optional[str] = None, rasi: Optional[str] = None, name: Optional[str] = None,
    special_scheme: Optional[str] = "phaladeepika_28", school: str = "all_three", moon_rule: str = "tithi_band", mercury_rule: str = "with_malefic",
    sides_include_tithi_vara: bool = False, include_lagna: bool = True, houses: Optional[list[int]] = None,
) -> dict[str, Any]:
    """Muhurta check for starting a work at `muhurta` (date/time/place). Reads the chakra at that moment against the native's janma nakshatra (+ special nakshatras), rasi and name
    (from `natal` or given explicitly) and also against the muhurta's own tithi group and vara, since the classics test the day itself. Returns the pierced points with graha nature and an
    overall grade; for each malefic-pierced special nakshatra the classical text of what it signifies at the start of a work."""
    tmp = build_sky(muhurta)
    extra_tithi = tmp.tithi
    refs, info = _refs(natal, janma_nakshatra, rasi, name, None, None, special_scheme, None, None, None, False, False, None, None, include_lagna, houses)
    muh = E.build_references(None, None, None, extra_tithi, tmp.weekday) if tmp.weekday else E.build_references(None, None, None, extra_tithi, None)
    for r in muh:
        r["id"] = "muhurta_" + r["id"]
        r["label"] = "Muhurta " + r["label"]
    res, _ = E.analyze(refs + muh, tmp, school, moon_rule, mercury_rule, sides_include_tithi_vara, None)
    return {"muhurta": _sky_info(muhurta, tmp), "natal": info or None, **res}


@tool
def scan_vedha_calendar(
    start: Moment, days: float = 7.0, step_hours: float = 6.0, natal: Optional[Moment] = None, janma_nakshatra: Optional[str] = None, rasi: Optional[str] = None,
    name: Optional[str] = None, tithi: Optional[int] = None, vara: Optional[str] = None, special_scheme: Optional[str] = "phaladeepika_28", special_points: Optional[list[str]] = None,
    extra_nakshatras: Optional[list[str]] = None, extra_rasis: Optional[list[str]] = None, school: str = "all_three", moon_rule: str = "tithi_band",
    mercury_rule: str = "with_malefic", sides_include_tithi_vara: bool = False, grahas: Optional[list[str]] = None, only: str = "all",
    include_lagna: bool = True, houses: Optional[list[int]] = None,
) -> dict[str, Any]:
    """Windows in time when a transiting graha pierces the native's points, scanning from `start` (a real date/time/place) for `days` at `step_hours` sampling (default 6 h, max 3000
    samples). `only`: 'all', 'malefic' or 'benefic'. Each window gives graha, point, nature, the nakshatra it was in and approximate start/end (to the step). Use `grahas` to limit the scan
    (e.g. ['Moon'] is fast but changes daily; ['Saturn', 'Jupiter', 'Rahu', 'Ketu'] for long windows) and a longer step for slow grahas."""
    if only not in ("all", "malefic", "benefic"):
        raise ValueError("only must be all, malefic or benefic")
    refs, info = _refs(natal, janma_nakshatra, rasi, name, tithi, vara, special_scheme, special_points, extra_nakshatras, extra_rasis, False, False, None, None, include_lagna, houses)
    use = [x.strip().capitalize() for x in grahas] if grahas else None
    if use:
        bad = [x for x in use if x not in D.GRAHAS]
        if bad:
            raise ValueError(f"Unknown grahas {bad}; use {D.GRAHAS}")
    out = E.scan(refs, start, days * 24.0, step_hours, school, moon_rule, mercury_rule, sides_include_tithi_vara, use, only)
    return {"natal": info or None, "references": [r["label"] for r in refs], "school": school, **out}


@tool
def name_to_akshara(name: str, akshara: Optional[str] = None, svara: Optional[str] = None) -> dict[str, Any]:
    """The first akshara and vowel (svara) of a name and where they sit on the chakra: the cell, or for letters with no cell of their own the nakshatra whose planets pierce them,
    plus paired letters/vowels that pierce together. Devanagari or roman input (roman is read phonetically, d/t dental); `akshara`/`svara` override the reading."""
    pn = E.parse_name(name, akshara, svara)
    res = E.resolve_letter(pn["akshara"])
    partner = D.LETTER_PARTNER.get(pn["akshara"])
    vcell = D.CELL_OF[("vowel", pn["svara"])]
    out = {**pn, "akshara_placement": {"cell": E.cell_info(res["cell"]) if res["cell"] else None, "via_nakshatra": res["via_nakshatra"]},
           "paired_letter": partner, "svara_cell": E.cell_info(vcell), "paired_vowel": D.VOWEL_PARTNER.get(pn["svara"])}
    if pn["akshara"] in D.LETTER_ALIAS_CELL:
        out["akshara_note"] = f"{pn['akshara']} has no cell of its own: it shares the cell of {D.LETTER_ALIAS_CELL[pn['akshara']]}"
    return out


@tool
def get_special_nakshatras(janma_nakshatra: str, scheme: Optional[str] = None) -> dict[str, Any]:
    """Special nakshatras counted from the janma nakshatra (Janma, Sampat, Karma, Sanghatika, Samudayika, Adhana, Vinashika, Manasa, Jati, Desha, Abhisheka) with meanings and what a vedha
    on each signifies at the start of a work. `scheme`: phaladeepika_28 (Abhijit counted), rao_27, or omit for both side by side (the sources disagree)."""
    schemes = [scheme] if scheme else list(D.SPECIAL_SCHEMES)
    out = {s: E.special_nakshatras(janma_nakshatra, s) for s in schemes}
    return {"schemes": out, "vedha_texts": D.SPECIAL_VEDHA_TEXT}


@tool
def compare_vedha_schools(transit: Moment, natal: Optional[Moment] = None, janma_nakshatra: Optional[str] = None, rasi: Optional[str] = None, name: Optional[str] = None,
                          tithi: Optional[int] = None, vara: Optional[str] = None, moon_rule: str = "tithi_band", mercury_rule: str = "with_malefic",
                          sides_include_tithi_vara: bool = False) -> dict[str, Any]:
    """The three vedha schools side by side for one sky: for each graha the lines and cells struck per school and, if native points are given (`natal` or explicit), which points are
    pierced by whom in each school, so the effect of the choice of tradition is visible."""
    sky = build_sky(transit)
    refs = None
    if natal is not None or janma_nakshatra or rasi or name or tithi or vara:
        refs, _ = _refs(natal, janma_nakshatra, rasi, name, tithi, vara, "phaladeepika_28", None, None, None, False, False, None, None)
    return {"moment": _sky_info(transit, sky), **E.compare_schools(sky, refs, moon_rule, mercury_rule, sides_include_tithi_vara)}
