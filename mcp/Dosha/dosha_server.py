"""Dosha MCP server: natal-chart doshas with evidence tiers, cancellation checks, Sade Sati timing and a knowledge base.

Chart tools take a `state` (birth data OR a manual chart) on every call; the server is stateless. Knowledge tools need no chart.
Ashtakoota (Nadi/Bhakoot/Gana) lives in the Matching MCP and remedies in the remedies MCP; this server does neither.

Run as a script (NOT `python -m`) so the folder name `mcp` does not shadow the official MCP SDK:
    python mcp/Dosha/main.py            # stdio
    python mcp/Dosha/main.py --http     # http://127.0.0.1:8100/mcp
"""

from __future__ import annotations

import functools
from datetime import date
from typing import Any, Callable, Optional

from mcp.server.fastmcp import FastMCP

import dosha_astro as A
import dosha_core as c
import dosha_engine as E
import dosha_knowledge as K
from dosha_astro import ChartState
from dosha_core import DoshaError

mcp = FastMCP("dosha")

DISCLAIMER = ("Placement facts with evidence tiers; not predictions, medical, legal, financial or marriage advice. "
              "Check the birth time with birth_time_sensitivity before relying on Moon, lagna or Gandanta results.")


def tool(fn: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except DoshaError as exc:
            raise ValueError(str(exc)) from exc

    return mcp.tool()(wrapper)


def _moon_and_ayanamsa(state: Optional[ChartState], moon_sign: Optional[str | int], ayanamsa: str) -> tuple[int, str]:
    if state is not None and moon_sign is not None:
        raise DoshaError("Give either `state` or `moon_sign`, not both.")
    if state is not None:
        return A.build_chart(state).sign("Moon"), (state.ayanamsa if not state.is_manual else ayanamsa.upper())
    if moon_sign is None:
        raise DoshaError("Give `state` (chart) or `moon_sign`.")
    ay = ayanamsa.strip().upper()
    if ay not in A.AYANAMSA:
        raise DoshaError(f"ayanamsa must be one of {list(A.AYANAMSA)}")
    return c.sign_index(moon_sign), ay


def _parse_date(v: Optional[str], name: str) -> Optional[date]:
    if v is None:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError as exc:
        raise DoshaError(f"{name} must be YYYY-MM-DD") from exc


# ---------------------------------------------------------------- chart tools
@tool
def get_chart(state: ChartState) -> dict[str, Any]:
    """Sidereal rasi chart (lagna and nine grahas with sign, degree, house, retrograde, navamsa, nakshatra) that every other chart tool uses."""
    return A.describe_chart(A.build_chart(state)) | {"input": state.summary()}


@tool
def scan_doshas(state: ChartState, mangal_houses: str = "six", kala_sarpa_method: str = "degree", conjunction_method: str = "sign", orb_deg: float = 10.0) -> dict[str, Any]:
    """Run every natal check at once: Mangal, Kala Sarpa, Guru Chandal, Shrapit, Angarak, Surya/Chandra Grahan, Vish, Pitra indicators, Kemadruma, Gandmool, Gandanta.
    Returns a one-line summary per dosha with its evidence tier, plus full details. Sade Sati is date-dependent: use sade_sati_status."""
    return E.scan_doshas(A.build_chart(state), mangal_houses, kala_sarpa_method, conjunction_method, orb_deg) | {"disclaimer": DISCLAIMER}


@tool
def mangal_dosha(state: ChartState, houses: str = "six", references: Optional[list[str]] = None) -> dict[str, Any]:
    """Mangal/Kuja dosha: Mars in dosha houses from lagna, Moon and Venus, with each cancellation condition evaluated and tiered.
    houses: 'five' (1,4,7,8,12) or 'six' (adds 2nd). references: subset of ['lagna','moon','venus']."""
    return E.mangal_dosha(A.build_chart(state), houses, tuple(references) if references else ("lagna", "moon", "venus"))


@tool
def compare_mangal(state_a: ChartState, state_b: ChartState, houses: str = "six", references: Optional[list[str]] = None) -> dict[str, Any]:
    """Mangal dosha for two charts side by side (dosha-samya check). Nadi/Bhakoot/Gana are in the Matching MCP."""
    return E.compare_mangal(A.build_chart(state_a), A.build_chart(state_b), houses, tuple(references) if references else ("lagna", "moon", "venus"))


@tool
def kala_sarpa(state: ChartState, method: str = "degree") -> dict[str, Any]:
    """Kala Sarpa (all seven planets on one side of the Rahu-Ketu axis): complete/partial/absent, the type name by Rahu's house, and which planets are outside.
    method 'degree' (exact arc) or 'sign' (whole-sign). Tagged popular: the yoga is not in the classics."""
    return E.kala_sarpa(A.build_chart(state), method)


@tool
def conjunction_doshas(state: ChartState, method: str = "sign", orb_deg: float = 10.0, include_ketu: bool = False) -> dict[str, Any]:
    """Guru Chandal (Jupiter-Rahu), Shrapit (Saturn-Rahu), Angarak (Mars-Rahu), Surya/Chandra Grahan (Sun/Moon with a node) and Vish (Saturn-Moon).
    method 'sign' (same sign) or 'orb' (within orb_deg)."""
    return E.conjunction_doshas(A.build_chart(state), method, orb_deg, include_ketu)


@tool
def pitra_dosha(state: ChartState) -> dict[str, Any]:
    """Pitra dosha indicators (counted, not weighed): Sun with a node, node in 9th, 9th lord with a node or in a dusthana, and others. Popular tier."""
    return E.pitra_dosha(A.build_chart(state))


@tool
def kemadruma(state: ChartState, count_nodes: bool = False, sun_counts: bool = False) -> dict[str, Any]:
    """Kemadruma yoga (Moon unsupported by planets in its own sign, 2nd or 12th) with BPHS-style cancellations evaluated separately."""
    return E.kemadruma(A.build_chart(state), count_nodes, sun_counts)


@tool
def gandmool(state: ChartState) -> dict[str, Any]:
    """Gandmool: Moon in Ashwini, Ashlesha, Magha, Jyeshtha, Moola or Revati, with the per-pada result text from two published variants and the Moon's Gandanta check."""
    return E.gandmool(A.build_chart(state))


@tool
def gandanta_scan(state: ChartState) -> dict[str, Any]:
    """Gandanta (water-fire sign junction) check for lagna and all nine grahas at three widths (wide pada, narrow 5+3 ghatikas, nakshatra 2+2 ghatikas)."""
    return E.gandanta_scan(A.build_chart(state))


@tool
def sade_sati_status(state: Optional[ChartState] = None, moon_sign: Optional[str] = None, on: Optional[str] = None, ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    """Sade Sati / Dhaiya / Ashtama Shani phase on a date (default today) from the natal Moon sign, with the next phase change within 8 years.
    Give either `state` or just `moon_sign`. `on` is YYYY-MM-DD."""
    ms, ay = _moon_and_ayanamsa(state, moon_sign, ayanamsa)
    return E.sade_sati_status(ms, _parse_date(on, "on") or date.today(), ay)


@tool
def sade_sati_timeline(state: Optional[ChartState] = None, moon_sign: Optional[str] = None, start: Optional[str] = None, end: Optional[str] = None, ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    """Every Sade Sati cycle (with rising/peak/setting periods and Saturn ingress dates) plus Dhaiya/Ashtama periods between two dates (max 100 years).
    Default range: today to 40 years ahead. Give either `state` or `moon_sign`."""
    ms, ay = _moon_and_ayanamsa(state, moon_sign, ayanamsa)
    s = _parse_date(start, "start") or date.today()
    e = _parse_date(end, "end") or date(s.year + 40, s.month, min(s.day, 28))
    return E.sade_sati_timeline(ms, s, e, ay)


@tool
def birth_time_sensitivity(state: ChartState, window_minutes: int = 30, step_minutes: int = 5) -> dict[str, Any]:
    """Re-run the scan across +/- window_minutes of birth time and list which doshas change status. Needs birth data (not a manual chart)."""
    return E.sensitivity(state, window_minutes, step_minutes)


# ---------------------------------------------------------------- chart-free utilities
@tool
def nakshatra_of_longitude(longitude: float) -> dict[str, Any]:
    """Nakshatra, pada, lord and sign for a sidereal longitude (0-360), plus Gandmool/Gandanta flags."""
    info = c.nak_info(longitude)
    return info | {"is_gandmool_nakshatra": info["index"] in c.GANDMOOL_NAKS, "gandanta": E.gandanta_of_longitude(longitude)}


@tool
def gandanta_of_longitude(longitude: float) -> dict[str, Any]:
    """Is a sidereal longitude (0-360) in Gandanta, at which widths, and how far from the junction?"""
    return E.gandanta_of_longitude(longitude)


# ---------------------------------------------------------------- knowledge tools
@tool
def list_topics(category: Optional[str] = None) -> dict[str, Any]:
    """List knowledge topics (id, category, title, evidence tier). Optional category filter."""
    return K.list_topics(category)


@tool
def get_topic(topic_id: str) -> dict[str, Any]:
    """Full text of one knowledge topic."""
    return K.get_topic(topic_id)


@tool
def explain_dosha(name: str) -> dict[str, Any]:
    """Explain one dosha (mangal, kala_sarpa, kemadruma, gandmool, gandanta, sade_sati, pitra, guru_chandal, shrapit, angarak, grahan, vish) with sources and evidence tiers."""
    return K.explain_dosha(name)


@tool
def search_knowledge(query: str, limit: int = 8) -> dict[str, Any]:
    """Keyword search over the knowledge topics."""
    return K.search_knowledge(query, limit)


@tool
def glossary(term: Optional[str] = None) -> dict[str, Any]:
    """Glossary of terms (dosha, bhanga, parihara, gandanta, ghatika, dhaiya...). Optional term filter."""
    return K.glossary(term)


@tool
def list_sources() -> dict[str, Any]:
    """Sources used, with evidence-tier definitions and the verification caveat."""
    return K.list_sources()


@tool
def list_conventions() -> dict[str, Any]:
    """The options and defaults this server uses (houses count, methods, widths, ayanamsa, aspects)."""
    return K.list_conventions() | {"ephemeris": A.ephemeris_in_use()}
