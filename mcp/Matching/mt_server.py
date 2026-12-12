"""Matching MCP server: Vedic marriage matching (Ashtakoota 36-point Guna Milan, South Indian ten poruthams, Mangal dosha, 7th house, dasha timing).

Every person is a `PersonInput` (birth data, or a Moon longitude, or a Moon nakshatra + pada); the server is stateless.
Roles `bride` / `groom` are the table roles used by the published tables.

Run as a script (NOT `python -m`) so the folder name `mcp` does not shadow the official MCP SDK:
    python mcp/Matching/main.py            # stdio
    python mcp/Matching/main.py --http     # http://127.0.0.1:8080/mcp
"""

from __future__ import annotations

import functools
from typing import Any, Callable, Optional

from mcp.server.fastmcp import FastMCP

import mt_core as C
import mt_engine as E
from mt_astro import PersonInput

mcp = FastMCP("matching")


def tool(fn: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except C.MatchingError as exc:
            raise ValueError(str(exc)) from exc

    return mcp.tool()(wrapper)


@tool
def moon_position(person: PersonInput) -> dict[str, Any]:
    """Resolve one person's Moon: nakshatra, pada, sign, sign lord, gana, nadi, yoni, varna (from birth data, a Moon longitude, or a nakshatra + pada)."""
    return E.moon_position(person)


@tool
def ashtakoota(bride: PersonInput, groom: PersonInput, vashya_table: str = "common", gana_table: str = "classical", both_orientations: bool = False) -> dict[str, Any]:
    """36-point Guna Milan: Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5, Gana 6, Bhakoot 7, Nadi 8, with per-koota detail, Nadi/Bhakoot/Gana dosha flags, named cancellation rules (each with a source tier) and the total both as scored and if applicable cancellations restore full points. vashya_table: common|astroyogi. gana_table: classical|symmetric. both_orientations=true also shows the totals with roles swapped. Reports the rules; gives no verdict."""
    return E.ashtakoota(bride, groom, vashya_table, gana_table, both_orientations)


@tool
def dashakoota(bride: PersonInput, groom: PersonInput, dina_extra_counts: bool = False, stree_deergha_threshold: int = 13, rasi_exception: bool = True,
               neutral_lords_agree: bool = False) -> dict[str, Any]:
    """South Indian ten poruthams (Dina, Gana, Mahendra, Stree Deergha, Yoni, Rasi, Rasyadhipati, Vasya, Rajju, Vedha): which agree, which fail, Rajju and Vedha marked critical, plus one common rule of thumb stated as a fact. Thresholds that differ between sources are options."""
    return E.dashakoota(bride, groom, dina_extra_counts, stree_deergha_threshold, rasi_exception, neutral_lords_agree)


@tool
def mangal_dosha(person: PersonInput, houses: str = "standard", references: str = "lagna_moon_venus") -> dict[str, Any]:
    """Mangal (Kuja) dosha of one chart: Mars's house from Lagna, Moon and Venus, with seven named cancellation rules (own/exalted sign, house-sign exceptions, movable sign, Jupiter, Mercury, Sun/Moon lagna) each marked widely cited or cited by some. houses: standard (1,2,4,7,8,12)|without_second. references: lagna_moon_venus|lagna_moon|lagna. Needs birth data or manual_lagna + manual_planets."""
    return E.mangal_dosha(person, houses, references)


@tool
def mangal_dosha_pair(first: PersonInput, second: PersonInput, houses: str = "standard", references: str = "lagna_moon_venus") -> dict[str, Any]:
    """Mangal dosha of both charts side by side, with the classical statement for the combination (both, one, neither)."""
    return E.mangal_dosha_pair(first, second, houses, references)


@tool
def seventh_house(person: PersonInput) -> dict[str, Any]:
    """7th house facts for one chart: sign, lord and its placement/dignity, occupants, planets aspecting it, Venus and Jupiter placement, malefics in 1/2/4/7/8/12, navamsa signs when degrees are known."""
    return E.seventh_house(person)


@tool
def full_matching_report(bride: PersonInput, groom: PersonInput, vashya_table: str = "common", gana_table: str = "classical", mangal_houses: str = "standard",
                         mangal_references: str = "lagna_moon_venus") -> dict[str, Any]:
    """Everything in one call: Ashtakoota, Dashakoota, and (when both charts are available) Mangal dosha pair and 7th-house facts."""
    return E.full_report(bride, groom, vashya_table, gana_table, mangal_houses, mangal_references)


@tool
def compare_variants(bride: PersonInput, groom: PersonInput) -> dict[str, Any]:
    """Run the same pair through every table variant and both role orientations to show how much the 36-point total depends on the convention chosen."""
    return E.compare_variants(bride, groom)


@tool
def find_compatible_stars(person: PersonInput, role: str = "bride", top_n: int = 15, min_total: float = 0.0, exclude_nadi_dosha: bool = False,
                          exclude_bhakoot_dosha: bool = False, exclude_gana_dosha: bool = False, vashya_table: str = "common", gana_table: str = "classical") -> dict[str, Any]:
    """Rank all 108 nakshatra-pada Moon positions as partners for this person by Ashtakoota total (role = the given person's table role: bride|groom), with optional exclusion of Nadi / Bhakoot / Gana dosha pairings."""
    return E.find_compatible_stars(person, role, top_n, min_total, exclude_nadi_dosha, exclude_bhakoot_dosha, exclude_gana_dosha, vashya_table, gana_table)


@tool
def dasha_compatibility(first: PersonInput, second: PersonInput, on_date: Optional[str] = None, window_months: float = 12.0) -> dict[str, Any]:
    """Current Vimshottari mahadasha/antardasha of both people (needs full birth data), how the two mahadasha lords regard each other, and whether either mahadasha changes within the window (dasha sandhi). on_date YYYY-MM-DD, default today."""
    return E.dasha_compatibility(first, second, on_date, window_months)


@tool
def explain_koota(name: str) -> dict[str, Any]:
    """What a koota or porutham measures, its exact rule as implemented, the variants between sources and the caveats. name: Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi, or Dina, Mahendra, Stree Deergha, Rasi, Rasyadhipati, Vasya, Rajju, Vedha."""
    return E.explain_koota(name)


@tool
def nakshatra_lookup(nakshatra: Optional[str] = None) -> dict[str, Any]:
    """Matching attributes of a nakshatra (name or number 1..27): signs, gana, nadi, rajju, yoni, Vimshottari lord, vedha partners. Omit the argument for all 27."""
    return E.nakshatra_lookup(nakshatra)


@tool
def list_sources() -> dict[str, Any]:
    """The sources behind the tables and rules, with the caveat that classical verses were taken from modern summaries."""
    return E.list_sources()
