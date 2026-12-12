"""Input model and ephemeris layer for the Matching MCP.

A person is given as ONE of: birth data (date, time, place, timezone), a sidereal Moon longitude, or a Moon nakshatra (+pada or sign).
Mangal dosha and 7th-house work additionally need a chart: from birth data, or `manual_lagna` + `manual_planets` (planet -> sign).
Uses pyswisseph with the built-in Moshier fallback when ephemeris files are absent.  Stateless: send the person with every call.
"""

from __future__ import annotations

import re
import threading
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe
from pydantic import BaseModel, ConfigDict, Field, model_validator

import mt_core as C
import mt_data as D

_LOCK = threading.RLock()
AYANAMSA = {
    "LAHIRI": swe.SIDM_LAHIRI, "RAMAN": swe.SIDM_RAMAN, "KP": swe.SIDM_KRISHNAMURTI, "FAGAN_BRADLEY": swe.SIDM_FAGAN_BRADLEY,
    "YUKTESHWAR": swe.SIDM_YUKTESHWAR, "JN_BHASIN": swe.SIDM_JN_BHASIN, "TRUE_CITRA": swe.SIDM_TRUE_CITRA,
}
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN}
_FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL
CHART_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z]", "", str(s).lower())


_SIGN_LOOKUP = {**{_norm(n): i for i, n in enumerate(D.SIGNS)}, **{_norm(n): i for i, n in enumerate(D.SIGNS_SA)}}
_SIGN_LOOKUP.update({"sagitarius": 8, "dhanu": 8, "dhanusu": 8, "kumba": 10, "rishabha": 1, "vrishabam": 1, "mesham": 0, "rishabam": 1, "mithunam": 2,
                     "katakam": 3, "simmam": 4, "kanni": 5, "thulam": 6, "thulaam": 6, "vrichigam": 7, "makaram": 9, "kumbam": 10, "meenam": 11,
                     "scorpion": 7, "vrishchika": 7, "vrischika": 7})
_NAK_LOOKUP = {_norm(n): i + 1 for i, n in enumerate(D.NAKSHATRAS)}
_NAK_LOOKUP.update(D.NAK_ALIASES)


def parse_sign(x: Any) -> int:
    if isinstance(x, bool):
        raise C.MatchingError(f"bad sign {x!r}")
    if isinstance(x, int) or (isinstance(x, str) and x.strip().lstrip("-").isdigit()):
        v = int(x)
        if 0 <= v <= 11:
            return v
        raise C.MatchingError(f"sign index must be 0..11 (0 = Aries), got {x!r}")
    k = _norm(x)
    if k in _SIGN_LOOKUP:
        return _SIGN_LOOKUP[k]
    raise C.MatchingError(f"unknown sign {x!r}; use a name such as 'Cancer'/'Karka' or an index 0..11")


def parse_nakshatra(x: Any) -> int:
    if isinstance(x, bool):
        raise C.MatchingError(f"bad nakshatra {x!r}")
    if isinstance(x, int) or (isinstance(x, str) and x.strip().isdigit()):
        v = int(x)
        if 1 <= v <= 27:
            return v
        raise C.MatchingError(f"nakshatra number must be 1..27, got {x!r}")
    k = _norm(x)
    if k in _NAK_LOOKUP:
        return _NAK_LOOKUP[k]
    raise C.MatchingError(f"unknown nakshatra {x!r}; use a name such as 'Rohini' or a number 1..27 (Abhijit is not used)")


# ------------------------------------------------------------------ chart
@dataclass
class Chart:
    lagna: int
    planets: dict[str, int]                       # planet -> sign index
    degrees: dict[str, Optional[float]] = field(default_factory=dict)  # planet -> degrees inside sign when known
    lagna_deg: Optional[float] = None
    retro: dict[str, bool] = field(default_factory=dict)
    source: str = "birth data"
    meta: dict[str, Any] = field(default_factory=dict)

    def house_from(self, sign: int, ref: int) -> int:
        return (sign - ref) % 12 + 1


@dataclass
class Resolved:
    moon: C.Moon
    chart: Optional[Chart]
    summary: dict[str, Any]
    notes: list[str] = field(default_factory=list)
    birth_utc: Optional[datetime] = None
    jd_ut: Optional[float] = None
    ayanamsa: str = "LAHIRI"


class PersonInput(BaseModel):
    """One person.  Give EITHER birth data OR `moon_longitude` OR `moon_nakshatra` (+ `moon_pada` or `moon_sign`).
    For Mangal dosha / 7th-house tools from non-birth input, add `manual_lagna` + `manual_planets`."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field("Person", description="Label only.")
    date_of_birth: Optional[date] = Field(None, description="Local birth date YYYY-MM-DD.")
    time_of_birth: Optional[time] = Field(None, description="Local birth time HH:MM[:SS], 24h.")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="East positive.")
    timezone: Optional[str] = Field(None, description="IANA zone e.g. 'Asia/Kolkata' (DST is handled for the birth date).")
    timezone_offset_hours: Optional[float] = Field(None, ge=-14, le=14, description="Used only when `timezone` is absent.")
    ayanamsa: str = Field("LAHIRI", description=f"One of {list(AYANAMSA)}.")
    node: str = Field("mean", description="'mean' or 'true' Rahu/Ketu.")
    moon_longitude: Optional[float] = Field(None, ge=0, lt=360, description="Sidereal Moon longitude in degrees (0 = 0 Aries).")
    moon_nakshatra: Optional[str | int] = Field(None, description="Birth nakshatra name or number 1..27.")
    moon_pada: Optional[int] = Field(None, ge=1, le=4, description="Pada 1..4 of the birth nakshatra.")
    moon_sign: Optional[str | int] = Field(None, description="Moon sign, used to pick the pada when the nakshatra spans two signs.")
    manual_lagna: Optional[str | int] = Field(None, description="Lagna sign for a manual chart.")
    manual_planets: Optional[dict[str, str | int]] = Field(None, description="Planet -> sign, e.g. {'Mars':'Leo','Venus':'Taurus','Jupiter':'Pisces'}.")

    @model_validator(mode="after")
    def _check(self) -> "PersonInput":
        birth_any = any(x is not None for x in (self.date_of_birth, self.time_of_birth, self.latitude, self.longitude, self.timezone, self.timezone_offset_hours))
        sources = int(birth_any) + int(self.moon_longitude is not None) + int(self.moon_nakshatra is not None)
        if sources != 1:
            raise ValueError("Give exactly one Moon source: birth data, moon_longitude, or moon_nakshatra (+pada or moon_sign).")
        if birth_any:
            missing = [n for n in ("date_of_birth", "time_of_birth", "latitude", "longitude") if getattr(self, n) is None]
            if missing:
                raise ValueError(f"Birth data incomplete, missing: {missing}")
            if self.timezone is None and self.timezone_offset_hours is None:
                raise ValueError("Give `timezone` (IANA) or `timezone_offset_hours`.")
            if self.manual_lagna is not None or self.manual_planets is not None:
                raise ValueError("Give either birth data or a manual chart, not both.")
        if self.timezone is not None:
            try:
                ZoneInfo(self.timezone)
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise ValueError(f"Unknown IANA timezone '{self.timezone}'") from exc
        a = self.ayanamsa.strip().upper()
        if a not in AYANAMSA:
            raise ValueError(f"ayanamsa must be one of {list(AYANAMSA)}")
        self.ayanamsa = a
        n = self.node.strip().lower()
        if n not in ("mean", "true"):
            raise ValueError("node must be 'mean' or 'true'")
        self.node = n
        if self.moon_nakshatra is None and (self.moon_pada is not None or self.moon_sign is not None):
            raise ValueError("moon_pada / moon_sign only go with moon_nakshatra.")
        if (self.manual_lagna is None) != (self.manual_planets is None):
            raise ValueError("A manual chart needs both manual_lagna and manual_planets.")
        return self

    def utc_datetime(self) -> datetime:
        local = datetime.combine(self.date_of_birth, self.time_of_birth.replace(microsecond=0))  # type: ignore[arg-type,union-attr]
        if self.timezone is not None:
            return local.replace(tzinfo=ZoneInfo(self.timezone)).astimezone(timezone.utc)
        return (local - timedelta(hours=self.timezone_offset_hours or 0.0)).replace(tzinfo=timezone.utc)


# ------------------------------------------------------------------ ephemeris
def julian_day_ut(dt: datetime) -> float:
    return swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60.0 + dt.second / 3600.0)


def sidereal_positions(jd: float, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict[str, tuple[float, float]]:
    out: dict[str, tuple[float, float]] = {}
    with _LOCK:
        swe.set_sid_mode(AYANAMSA[ayanamsa], 0, 0)
        for name, body in BODIES.items():
            r = swe.calc_ut(jd, body, _FLAGS)[0]
            out[name] = (r[0] % 360.0, r[3])
        rahu = swe.calc_ut(jd, swe.MEAN_NODE if node == "mean" else swe.TRUE_NODE, _FLAGS)[0]
    out["Rahu"] = (rahu[0] % 360.0, rahu[3])
    out["Ketu"] = ((rahu[0] + 180.0) % 360.0, rahu[3])
    return out


def sidereal_ascendant(jd: float, lat: float, lon: float, ayanamsa: str = "LAHIRI") -> float:
    with _LOCK:
        swe.set_sid_mode(AYANAMSA[ayanamsa], 0, 0)
        _, ascmc = swe.houses_ex(jd, lat, lon, b"P", swe.FLG_SIDEREAL)
    return ascmc[0] % 360.0


def ephemeris_in_use() -> str:
    with _LOCK:
        flag = swe.calc_ut(2451545.0, swe.SUN, swe.FLG_SWIEPH)[1]
    return "moshier (built-in)" if (flag & swe.FLG_MOSEPH) else "swiss ephemeris files"


def moon_longitude_at(dt_utc: datetime, ayanamsa: str = "LAHIRI") -> float:
    return sidereal_positions(julian_day_ut(dt_utc), ayanamsa)["Moon"][0]


def chart_from_birth(p: PersonInput) -> tuple[Chart, float, datetime]:
    dt = p.utc_datetime()
    jd = julian_day_ut(dt)
    pos = sidereal_positions(jd, p.ayanamsa, p.node)
    asc = sidereal_ascendant(jd, p.latitude, p.longitude, p.ayanamsa)  # type: ignore[arg-type]
    planets = {k: int(v[0] // 30) % 12 for k, v in pos.items()}
    degs = {k: v[0] % 30.0 for k, v in pos.items()}
    retro = {k: (v[1] < 0) for k, v in pos.items() if k not in ("Rahu", "Ketu")}
    ch = Chart(int(asc // 30) % 12, planets, degs, asc % 30.0, retro, "birth data",
               {"ephemeris": ephemeris_in_use(), "ayanamsa": p.ayanamsa, "node": p.node, "longitudes": {k: round(v[0], 5) for k, v in pos.items()},
                "ascendant_longitude": round(asc, 5)})
    return ch, pos["Moon"][0], dt


def _manual_chart(p: PersonInput, moon: C.Moon) -> Chart:
    planets: dict[str, int] = {}
    for k, v in (p.manual_planets or {}).items():
        name = {"rahu": "Rahu", "ketu": "Ketu"}.get(k.strip().lower()) or k.strip().capitalize()
        if name not in CHART_PLANETS:
            raise C.MatchingError(f"unknown planet {k!r} in manual_planets; use {CHART_PLANETS}")
        planets[name] = parse_sign(v)
    if "Moon" in planets and planets["Moon"] != moon.rasi:
        raise C.MatchingError(f"manual Moon sign {D.SIGNS[planets['Moon']]} disagrees with the Moon position ({moon.sign_name})")
    planets["Moon"] = moon.rasi
    if "Rahu" in planets and "Ketu" not in planets:
        planets["Ketu"] = (planets["Rahu"] + 6) % 12
    return Chart(parse_sign(p.manual_lagna), planets, {}, None, {}, "manual chart")


def resolve_person(p: PersonInput) -> Resolved:
    notes: list[str] = []
    if p.date_of_birth is not None:
        ch, mlon, dt = chart_from_birth(p)
        moon = C.moon_from_longitude(mlon, p.name)
        return Resolved(moon, ch, {"name": p.name, "source": "birth data", "local": f"{p.date_of_birth} {p.time_of_birth}", "timezone": p.timezone,
                                   "timezone_offset_hours": p.timezone_offset_hours, "utc": dt.strftime("%Y-%m-%d %H:%M:%S"), "latitude": p.latitude,
                                   "longitude": p.longitude, "ayanamsa": p.ayanamsa, "ephemeris": ch.meta["ephemeris"], **moon.describe()},
                        notes, dt, julian_day_ut(dt), p.ayanamsa)
    if p.moon_longitude is not None:
        moon = C.moon_from_longitude(p.moon_longitude, p.name)
        src = "moon longitude"
    else:
        nak = parse_nakshatra(p.moon_nakshatra)
        sign = parse_sign(p.moon_sign) if p.moon_sign is not None else None
        pada = p.moon_pada
        if pada is None:
            cands = [q for q in (1, 2, 3, 4) if sign is None or C.rasi_from_nak_pada(nak, q) == sign]
            signs = {C.rasi_from_nak_pada(nak, q) for q in cands}
            if sign is None and len(signs) > 1:
                raise C.MatchingError(f"{D.NAKSHATRAS[nak - 1]} spans {D.SIGNS[min(signs)]} and {D.SIGNS[max(signs)]}: give moon_pada or moon_sign")
            if not cands:
                raise C.MatchingError(f"{D.NAKSHATRAS[nak - 1]} has no pada in {D.SIGNS[sign]}")  # type: ignore[index]
            pada = cands[0]
            notes.append(f"pada not given; pada {pada} assumed (only the padas of {D.NAKSHATRAS[nak - 1]} inside {D.SIGNS[C.rasi_from_nak_pada(nak, pada)]} are possible). Affects only the Nadi N3 rule and half-sign Vashya.")
        moon = C.moon_from_nak_pada(nak, pada, p.name, sign)
        src = "moon nakshatra"
    chart = _manual_chart(p, moon) if p.manual_planets is not None else None
    return Resolved(moon, chart, {"name": p.name, "source": src + (" + manual chart" if chart else ""), **moon.describe()}, notes, None, None, p.ayanamsa)
