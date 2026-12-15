"""Pure data + helpers for the Dosha MCP (no ephemeris, no I/O).

Evidence tiers used everywhere in this server (full text in dosha_knowledge.TIERS):
  classical     - rule in a named primary text (e.g. BPHS) that the authors could trace
  tradition     - widely cited rule attributed to classical authority, reached only through secondary sources (attribution unverified)
  popular       - modern / regional practice with no known primary-text support
  computational - derived arithmetic (positions, aspects, arcs)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

SIGNS_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGNS_SA = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara", "Kumbha", "Meena"]
PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
SEVEN = PLANETS[:7]
SIGN_LORD = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]

# Graha drishti: houses counted from the planet (7th for all; special aspects listed). Nodes: none (not used by any rule here).
ASPECT_HOUSES = {"Sun": (7,), "Moon": (7,), "Mercury": (7,), "Venus": (7,), "Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10), "Rahu": (), "Ketu": ()}

NAKSHATRAS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
              "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Moola", "Purva Ashadha", "Uttara Ashadha",
              "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
_VIM = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
NAK_LORD = [_VIM[i % 9] for i in range(27)]
NAK_SPAN = 360.0 / 27.0
PADA_SPAN = NAK_SPAN / 4.0
GANDMOOL_NAKS = {0, 8, 9, 17, 18, 26}  # Ashwini, Ashlesha, Magha, Jyeshtha, Moola, Revati


class DoshaError(ValueError):
    pass


def sign_index(v: Any) -> int:
    """Sign name (English or Sanskrit, any case) or int 0-11 -> 0-11."""
    if isinstance(v, bool):
        raise DoshaError(f"Invalid sign: {v!r}")
    if isinstance(v, int):
        if 0 <= v <= 11:
            return v
        raise DoshaError(f"Sign index must be 0-11, got {v}")
    s = str(v).strip().lower()
    if s.isdigit() and 0 <= int(s) <= 11:
        return int(s)
    for i in range(12):
        if s in (SIGNS_EN[i].lower(), SIGNS_SA[i].lower()):
            return i
    raise DoshaError(f"Unknown sign {v!r}. Use an English/Sanskrit name or 0-11 (0 = Aries).")


def planet_name(v: str) -> str:
    s = str(v).strip().lower()
    for p in PLANETS:
        if p.lower() == s:
            return p
    raise DoshaError(f"Unknown planet {v!r}; use one of {PLANETS}")


def house_from(sign: int, ref_sign: int) -> int:
    """House number (1-12) of `sign` counted from `ref_sign` (inclusive)."""
    return (sign - ref_sign) % 12 + 1


def aspects_sign(planet: str, planet_sign: int, target_sign: int) -> bool:
    return house_from(target_sign, planet_sign) in ASPECT_HOUSES.get(planet, ())


def navamsa_sign(sign: int, deg: float) -> int:
    idx = min(int(deg * 9.0 / 30.0), 8)  # multiply first: deg / (30/9) drifts below the integer on exact boundaries
    start = sign if sign % 3 == 0 else (sign + 8) % 12 if sign % 3 == 1 else (sign + 4) % 12
    return (start + idx) % 12


def angular_sep(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def nak_info(lon: float) -> dict[str, Any]:
    lon %= 360.0
    pidx = min(int(lon * 108.0 / 360.0), 107)  # 108 padas; multiply first so exact boundaries (40.0, 200.0...) do not drift
    idx, pada = pidx // 4, pidx % 4 + 1
    return {"index": idx, "name": NAKSHATRAS[idx], "pada": pada, "lord": NAK_LORD[idx],
            "sign": SIGNS_EN[int(lon // 30)], "degree_in_sign": round(lon % 30, 4)}


def rule(rid: str, text: str, tier: str, applies: bool, **extra: Any) -> dict[str, Any]:
    """One rule evaluation row, the common shape for every cancellation / indicator in this server."""
    return {"id": rid, "rule": text, "tier": tier, "applies": bool(applies), **extra}


@dataclass
class P:
    sign: int
    deg: float
    retro: bool = False
    lon: float = 0.0


@dataclass
class Chart:
    lagna: int
    lagna_deg: float
    planets: dict[str, P]
    degrees_given: bool = True
    meta: dict[str, Any] = field(default_factory=dict)

    def sign(self, p: str) -> int:
        return self.planets[p].sign

    def house(self, p: str, ref: Optional[int] = None) -> int:
        return house_from(self.planets[p].sign, self.lagna if ref is None else ref)

    def occupants(self, sign: int, exclude: tuple[str, ...] = ()) -> list[str]:
        return [n for n, p in self.planets.items() if p.sign == sign and n not in exclude]


def chart_from_signs(lagna: Any, planets: dict[str, Any], lagna_deg: float = 15.0) -> Chart:
    """Manual chart: planet -> sign or {sign, degree, retrograde}. Sun..Saturn + Rahu required (Ketu derived)."""
    out: dict[str, P] = {}
    given = True
    for k, v in planets.items():
        name = planet_name(k)
        if isinstance(v, dict):
            s = sign_index(v.get("sign"))
            if "degree" in v or "deg" in v:
                d = float(v.get("degree", v.get("deg")))
            else:
                d, given = 15.0, False
            r = bool(v.get("retrograde", v.get("retro", False)))
        else:
            s, d, r = sign_index(v), 15.0, False
            given = False
        if not 0 <= d < 30:
            raise DoshaError(f"{name}: degree must be in [0, 30)")
        out[name] = P(s, d, r, s * 30 + d)
    missing = [p for p in SEVEN + ["Rahu"] if p not in out]
    if missing:
        raise DoshaError(f"Manual chart is missing: {missing} (Sun..Saturn and Rahu are required; Ketu is derived).")
    if "Ketu" not in out:
        ra = out["Rahu"]
        ks = (ra.sign + 6) % 12
        out["Ketu"] = P(ks, ra.deg, True, ks * 30 + ra.deg)
    return Chart(sign_index(lagna), lagna_deg, out, given, {"source": "manual"})
