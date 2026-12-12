"""Astronomy core for the Mundane Astrology MCP (pyswisseph only, no PyJHora).

Conventions
-----------
* A Julian Day (JD) is Universal Time unless a name says otherwise.
* `zodiac` is "tropical" (Western mundane) or "sidereal" (Jyotisha, with an `ayanamsa`).
* Pair aspects between two moving planets are zodiac independent; only fixed points (natal degrees,
  sign boundaries, house cusps) need the zodiac.
* Swiss Ephemeris data files are used when present, otherwise the built-in Moshier ephemeris
  (about 1 arc-second for the Sun, a few for the Moon: ample for mundane work).
"""

from __future__ import annotations

import math
import threading
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Callable, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe

UTC = timezone.utc
_LOCK = threading.RLock()
_FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED
_JD_UNIX = 2440587.5


class MundaneError(ValueError):
    """Bad input or an unsupported request; becomes a clean tool error."""


# ---------------------------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------------------------
BODIES: dict[str, int] = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mercury": swe.MERCURY, "Venus": swe.VENUS, "Mars": swe.MARS,
    "Jupiter": swe.JUPITER, "Saturn": swe.SATURN, "Uranus": swe.URANUS, "Neptune": swe.NEPTUNE,
    "Pluto": swe.PLUTO, "Rahu": swe.TRUE_NODE,
}
ALL_PLANETS = list(BODIES) + ["Ketu"]
SLOW = ["Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]
CLASSICAL_VEDIC = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]

# mean sidereal periods in years (used for synodic periods and step sizes)
PERIOD_YEARS = {"Mercury": 0.24085, "Venus": 0.61520, "Mars": 1.88082, "Jupiter": 11.8620, "Saturn": 29.4572,
                "Uranus": 84.0205, "Neptune": 164.8, "Pluto": 247.94}

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGNS_SKT = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"]
ELEMENTS = ["Fire", "Earth", "Air", "Water"]  # sign index % 4 -> Aries fire, Taurus earth, Gemini air, Cancer water
MODES = ["Cardinal", "Fixed", "Mutable"]
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha",
    "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula",
    "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]
NAK_SPAN = 360.0 / 27.0
WEEKDAY_LORDS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]  # index 0 = Sunday
WEEKDAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

AYANAMSAS: dict[str, int] = {
    "LAHIRI": swe.SIDM_LAHIRI, "RAMAN": swe.SIDM_RAMAN, "KP": swe.SIDM_KRISHNAMURTI,
    "FAGAN_BRADLEY": swe.SIDM_FAGAN_BRADLEY, "YUKTESHWAR": swe.SIDM_YUKTESHWAR, "TRUE_CITRA": swe.SIDM_TRUE_CITRA,
}

ASPECTS = {"conjunction": 0.0, "sextile": 60.0, "square": 90.0, "trine": 120.0, "opposition": 180.0}
ASPECT_ORBS = {"conjunction": 8.0, "sextile": 5.0, "square": 7.0, "trine": 7.0, "opposition": 8.0}


# ---------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------
def norm360(x: float) -> float:
    return x % 360.0


def wrap180(x: float) -> float:
    return ((x + 180.0) % 360.0) - 180.0


def sep(a: float, b: float) -> float:
    """Shortest angular distance 0..180."""
    return abs(wrap180(a - b))


def sign_index(lon: float) -> int:
    return int(norm360(lon) // 30)


def element_of(sign_idx: int) -> str:
    return ELEMENTS[sign_idx % 4]


def mode_of(sign_idx: int) -> str:
    return MODES[sign_idx % 3]


def dms(deg: float) -> str:
    d = int(deg)
    m = int((deg - d) * 60)
    s = int(round(((deg - d) * 60 - m) * 60))
    if s == 60:
        s, m = 0, m + 1
    if m == 60:
        m, d = 0, d + 1
    return f"{d}°{m:02d}'{s:02d}\""


def check_planet(name: str) -> str:
    key = name.strip().capitalize()
    if key == "Node" or key == "North node":
        key = "Rahu"
    if key not in ALL_PLANETS:
        raise MundaneError(f"Unknown planet '{name}'. Use one of: {', '.join(ALL_PLANETS)}")
    return key


def check_zodiac(zodiac: str, ayanamsa: str = "LAHIRI") -> tuple[str, str]:
    z = (zodiac or "tropical").strip().lower()
    if z not in ("tropical", "sidereal"):
        raise MundaneError("zodiac must be 'tropical' or 'sidereal'")
    a = (ayanamsa or "LAHIRI").strip().upper()
    if a not in AYANAMSAS:
        raise MundaneError(f"Unknown ayanamsa '{ayanamsa}'. Use one of: {', '.join(AYANAMSAS)}")
    return z, a


# ---------------------------------------------------------------------------------------------
# time
# ---------------------------------------------------------------------------------------------
def dt_to_jd(dt: datetime) -> float:
    if dt.tzinfo is None:
        raise MundaneError("internal: naive datetime")
    return dt.astimezone(UTC).timestamp() / 86400.0 + _JD_UNIX


def jd_to_dt(jd: float, tz: tzinfo = UTC) -> datetime:
    base = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(days=jd - _JD_UNIX)
    base = (base + timedelta(milliseconds=500)).replace(microsecond=0)
    return base.astimezone(tz)


def get_tz(tz: Optional[str]) -> tzinfo:
    """IANA name ('Asia/Kolkata'), or a fixed UTC offset in hours ('5.5', '+05:30', '-5.01' for LMT charts)."""
    if tz is None or str(tz).strip() == "" or str(tz).strip().upper() == "UTC":
        return UTC
    s = str(tz).strip()
    try:
        if ":" in s and (s[0] in "+-" or s[0].isdigit()):
            sign = -1 if s[0] == "-" else 1
            h, m = s.lstrip("+-").split(":")[:2]
            return timezone(sign * timedelta(hours=int(h), minutes=int(m)))
        return timezone(timedelta(hours=float(s)))
    except ValueError:
        pass
    try:
        return ZoneInfo(s)
    except (ZoneInfoNotFoundError, ValueError):
        raise MundaneError(f"Unknown timezone '{tz}'. Use an IANA name (Asia/Kolkata) or a UTC offset in hours (5.5).")


def parse_when(value: Optional[str], tz: Optional[str] = "UTC", default_now: bool = True) -> datetime:
    """'YYYY-MM-DD' or 'YYYY-MM-DDTHH:MM[:SS]' interpreted in `tz`; an explicit offset/Z in the string wins."""
    zone = get_tz(tz)
    if value is None or str(value).strip() == "":
        if default_now:
            return datetime.now(UTC).astimezone(zone)
        raise MundaneError("a date is required")
    s = str(value).strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        raise MundaneError(f"Cannot read date '{value}'. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM[:SS].")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=zone)
    return dt


def when_to_jd(value: Optional[str], tz: Optional[str] = "UTC") -> float:
    return dt_to_jd(parse_when(value, tz))


def weekday_index_utc(jd: float, tz: tzinfo = UTC) -> int:
    """0 = Sunday for the civil date of `jd` in `tz`."""
    return jd_to_dt(jd, tz).isoweekday() % 7


# ---------------------------------------------------------------------------------------------
# ephemeris
# ---------------------------------------------------------------------------------------------
def ephemeris_in_use() -> str:
    with _LOCK:
        flag = swe.calc_ut(2451545.0, swe.SUN, swe.FLG_SWIEPH)[1]
    return "moshier" if (flag & swe.FLG_MOSEPH) else "swiss"


def ayanamsa_deg(jd: float, ayanamsa: str = "LAHIRI") -> float:
    with _LOCK:
        swe.set_sid_mode(AYANAMSAS[ayanamsa])
        return swe.get_ayanamsa_ut(jd)


_CACHE: dict[tuple, tuple[float, float, float]] = {}


def tropical(planet: str, jd: float) -> tuple[float, float, float]:
    """(longitude, speed deg/day, latitude) tropical, geocentric. Ketu = Rahu + 180."""
    key = (planet, jd)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    if planet == "Ketu":
        lon, spd, lat = tropical("Rahu", jd)
        out = (norm360(lon + 180.0), spd, -lat)
    else:
        with _LOCK:
            res = swe.calc_ut(jd, BODIES[planet], _FLAGS)[0]
        out = (res[0], res[3], res[1])
    if len(_CACHE) > 400_000:
        _CACHE.clear()
    _CACHE[key] = out
    return out


def lon(planet: str, jd: float, zodiac: str = "tropical", ayanamsa: str = "LAHIRI") -> float:
    t = tropical(planet, jd)[0]
    if zodiac == "sidereal":
        return norm360(t - ayanamsa_deg(jd, ayanamsa))
    return t


def speed(planet: str, jd: float) -> float:
    return tropical(planet, jd)[1]


def describe_lon(x: float, zodiac: str = "tropical") -> dict:
    s = sign_index(x)
    d = x - s * 30
    out = {"longitude": round(x, 4), "sign": SIGNS[s], "degree_in_sign": round(d, 4), "position": f"{dms(d)} {SIGNS[s]}"}
    if zodiac == "sidereal":
        n = int(x // NAK_SPAN)
        out["rashi"] = SIGNS_SKT[s]
        out["nakshatra"] = NAKSHATRAS[n]
        out["pada"] = int((x - n * NAK_SPAN) // (NAK_SPAN / 4)) + 1
    return out


# ---------------------------------------------------------------------------------------------
# root finding
# ---------------------------------------------------------------------------------------------
def bisect(f: Callable[[float], float], a: float, b: float, tol: float = 1e-6, iters: int = 80) -> float:
    """Root of f in [a, b] where f(a) and f(b) have opposite signs (or one is zero)."""
    fa = f(a)
    for _ in range(iters):
        m = 0.5 * (a + b)
        fm = f(m)
        if fm == 0.0 or (b - a) < tol:
            return m
        if (fa < 0) == (fm < 0):
            a, fa = m, fm
        else:
            b = m
    return 0.5 * (a + b)


def scan_crossings(g: Callable[[float], float], a: float, b: float, step: float, max_abs: float = 90.0) -> list[float]:
    """JDs in [a, b] where g changes sign continuously. Sign changes where |g| exceeds `max_abs` on either side
    are wrap-around jumps (e.g. +179 -> -179) and are ignored."""
    out: list[float] = []
    t = a
    gt = g(t)
    while t < b:
        t2 = min(t + step, b)
        g2 = g(t2)
        if gt == 0.0:
            out.append(t)
        elif (gt < 0) != (g2 < 0) and g2 != 0.0 and abs(gt) < max_abs and abs(g2) < max_abs:
            out.append(bisect(g, t, t2))
        t, gt = t2, g2
    if gt == 0.0 and not out:
        out.append(b)
    # drop duplicates closer than a step (a root exactly on a grid point can be found twice)
    uniq: list[float] = []
    for r in out:
        if not uniq or r - uniq[-1] > 1e-4:
            uniq.append(r)
    return uniq


def pair_step(pa: str, pb: str) -> float:
    names = {pa, pb}
    if "Moon" in names:
        return 0.25
    if names & {"Sun", "Mercury", "Venus"}:
        return 1.0
    if "Mars" in names:
        return 2.0
    if names & {"Jupiter", "Saturn"}:
        return 4.0
    return 8.0


# ---------------------------------------------------------------------------------------------
# solar longitude (ingress) solver
# ---------------------------------------------------------------------------------------------
def find_sun_longitude(target: float, jd_guess: float, zodiac: str = "tropical", ayanamsa: str = "LAHIRI") -> float:
    """JD (UT) near `jd_guess` when the Sun is at `target` degrees (0..360) of the chosen zodiac."""
    def f(jd: float) -> float:
        return wrap180(lon("Sun", jd, zodiac, ayanamsa) - target)

    # Newton from a guess (the Sun moves ~0.9856 deg/day)
    jd = jd_guess
    for _ in range(40):
        d = f(jd)
        jd -= d / 0.9856
        if abs(d) < 1e-9:
            break
    return jd


# ---------------------------------------------------------------------------------------------
# houses and charts
# ---------------------------------------------------------------------------------------------
HOUSE_SYSTEMS = {"placidus": b"P", "whole_sign": b"W", "equal": b"E", "porphyry": b"O", "koch": b"K", "regiomontanus": b"R", "campanus": b"C"}


def houses(jd: float, lat: float, lng: float, zodiac: str = "tropical", ayanamsa: str = "LAHIRI",
           system: str = "placidus") -> dict:
    """Twelve cusps, Ascendant and MC. Quadrant systems fall back to porphyry near the polar circles."""
    key = (system or "placidus").strip().lower()
    if key not in HOUSE_SYSTEMS:
        raise MundaneError(f"Unknown house system '{system}'. Use one of: {', '.join(HOUSE_SYSTEMS)}")
    code = HOUSE_SYSTEMS[key]
    note = None
    flags = swe.FLG_SIDEREAL if zodiac == "sidereal" else 0
    with _LOCK:
        if zodiac == "sidereal":
            swe.set_sid_mode(AYANAMSAS[ayanamsa])
        try:
            cusps, ascmc = swe.houses_ex(jd, lat, lng, code, flags)
        except Exception:
            cusps, ascmc = swe.houses_ex(jd, lat, lng, b"O", flags)
            note = f"{key} houses are undefined at latitude {lat}; porphyry used instead"
        if key in ("placidus", "koch") and abs(lat) > 66.0 and note is None:
            note = "extreme latitude: quadrant house cusps are unreliable"
    cusp_list = [norm360(c) for c in cusps]
    return {"system": key, "cusps": cusp_list, "ascendant": norm360(ascmc[0]), "mc": norm360(ascmc[1]), "note": note}


def house_of(x: float, cusps: list[float]) -> int:
    """1..12 house of longitude x given the 12 cusps (cusp i starts house i+1)."""
    x = norm360(x)
    for i in range(12):
        a, b = cusps[i], cusps[(i + 1) % 12]
        span = norm360(b - a)
        if norm360(x - a) < span or span == 0.0:
            return i + 1
    return 12


def aspects_between(points_a: dict[str, float], points_b: Optional[dict[str, float]] = None,
                    orbs: Optional[dict[str, float]] = None, kinds: Optional[list[str]] = None) -> list[dict]:
    """Aspects among one set of points (b=None) or from set a to set b. Sorted tightest first."""
    orbs = orbs or ASPECT_ORBS
    kinds = kinds or list(ASPECTS)
    out: list[dict] = []
    names_a = list(points_a)
    for i, na in enumerate(names_a):
        others = list(points_b) if points_b is not None else names_a[i + 1:]
        for nb in others:
            la = points_a[na]
            lb = points_b[nb] if points_b is not None else points_a[nb]
            d = sep(la, lb)
            for k in kinds:
                ang = ASPECTS[k]
                orb = abs(d - ang)
                if orb <= orbs[k]:
                    out.append({"a": na, "b": nb, "aspect": k, "orb": round(orb, 3)})
    out.sort(key=lambda r: r["orb"])
    return out
