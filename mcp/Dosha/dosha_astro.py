"""Ephemeris layer for the Dosha MCP: birth data -> sidereal Chart (pyswisseph).

Falls back to the built-in Moshier ephemeris when Swiss Ephemeris data files are absent (sign-level accuracy is ample for every rule here).
All calls that depend on the global sidereal mode set it inside a lock.
"""

from __future__ import annotations

import threading
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import swisseph as swe
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

import dosha_core as c

_LOCK = threading.RLock()

AYANAMSA = {
    "LAHIRI": swe.SIDM_LAHIRI, "RAMAN": swe.SIDM_RAMAN, "KP": swe.SIDM_KRISHNAMURTI, "FAGAN_BRADLEY": swe.SIDM_FAGAN_BRADLEY,
    "YUKTESHWAR": swe.SIDM_YUKTESHWAR, "TRUE_CITRA": swe.SIDM_TRUE_CITRA, "LAHIRI_1940": swe.SIDM_LAHIRI_1940,
}
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN}
_FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL
MIN_YEAR, MAX_YEAR = 1000, 2999  # built-in Moshier ephemeris covers 3000 BCE-3000 CE; years outside this window are rejected up front
POLAR_LAT = 66.5


class ManualPlanet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sign: str | int = Field(..., description="Sign name ('Aries'/'Mesha') or index 0-11 (0 = Aries).")
    degree: float = Field(15.0, ge=0, lt=30, description="Degrees within the sign. Needed for nakshatra/pada, Gandmool, Gandanta, navamsa and orb-based checks.")
    retrograde: bool = False


class ChartState(BaseModel):
    """Chart input. Give EITHER birth data (date_of_birth, time_of_birth, latitude, longitude, timezone) OR a manual chart
    (`manual_lagna` + `manual_planets`). The server is stateless: send this with every call."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field("Native", description="Label only.")
    date_of_birth: Optional[date] = Field(None, description="Local birth date YYYY-MM-DD.")
    time_of_birth: Optional[time] = Field(None, description="Local birth time HH:MM[:SS], 24h.")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180, description="East positive.")
    timezone: Optional[str] = Field(None, description="IANA zone e.g. 'Asia/Kolkata' (DST handled for the birth date).")
    timezone_offset_hours: Optional[float] = Field(None, ge=-14, le=14, description="Used only if `timezone` is absent.")
    ayanamsa: str = Field("LAHIRI", description=f"One of {list(AYANAMSA)}.")
    node: str = Field("mean", description="'mean' (default) or 'true' Rahu/Ketu.")
    manual_lagna: Optional[str | int] = Field(None, description="Manual chart: lagna sign.")
    manual_lagna_degree: float = Field(15.0, ge=0, lt=30)
    manual_planets: Optional[dict[str, ManualPlanet | str | int]] = Field(None, description="Manual chart: planet -> sign (or object with sign/degree/retrograde). Sun..Saturn + Rahu (Ketu derived).")

    @field_validator("ayanamsa")
    @classmethod
    def _ay(cls, v: str) -> str:
        v = v.strip().upper()
        if v not in AYANAMSA:
            raise ValueError(f"ayanamsa must be one of {list(AYANAMSA)}")
        return v

    @field_validator("node")
    @classmethod
    def _node(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("mean", "true"):
            raise ValueError("node must be 'mean' or 'true'")
        return v

    @model_validator(mode="after")
    def _check(self) -> "ChartState":
        manual = self.manual_lagna is not None or self.manual_planets is not None
        birth = any(x is not None for x in (self.date_of_birth, self.time_of_birth, self.latitude, self.longitude))
        if manual and birth:
            raise ValueError("Give either birth data or a manual chart, not both.")
        if manual:
            if self.manual_lagna is None or not self.manual_planets:
                raise ValueError("A manual chart needs both manual_lagna and manual_planets.")
        else:
            missing = [n for n in ("date_of_birth", "time_of_birth", "latitude", "longitude") if getattr(self, n) is None]
            if missing:
                raise ValueError(f"Birth data incomplete, missing: {missing} (or provide manual_lagna + manual_planets).")
            if self.timezone is None and self.timezone_offset_hours is None:
                raise ValueError("Give `timezone` (IANA) or `timezone_offset_hours`.")
            if not MIN_YEAR <= self.date_of_birth.year <= MAX_YEAR:  # type: ignore[union-attr]
                raise ValueError(f"date_of_birth year must be between {MIN_YEAR} and {MAX_YEAR}")
        if self.timezone is not None:
            try:
                ZoneInfo(self.timezone)
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise ValueError(f"Unknown IANA timezone '{self.timezone}'") from exc
        return self

    @property
    def is_manual(self) -> bool:
        return self.manual_lagna is not None

    def local_datetime(self) -> datetime:
        return datetime.combine(self.date_of_birth, self.time_of_birth.replace(microsecond=0))  # type: ignore[arg-type,union-attr]

    def utc_datetime(self, shift_minutes: float = 0.0) -> datetime:
        local = self.local_datetime() + timedelta(minutes=shift_minutes)
        if self.timezone is not None:
            return local.replace(tzinfo=ZoneInfo(self.timezone)).astimezone(timezone.utc)
        return (local - timedelta(hours=self.timezone_offset_hours or 0.0)).replace(tzinfo=timezone.utc)

    def summary(self) -> dict[str, Any]:
        if self.is_manual:
            return {"name": self.name, "source": "manual chart"}
        return {"name": self.name, "source": "birth data", "date_of_birth": self.date_of_birth.isoformat(),  # type: ignore[union-attr]
                "time_of_birth": self.time_of_birth.strftime("%H:%M:%S"), "latitude": self.latitude, "longitude": self.longitude,  # type: ignore[union-attr]
                "timezone": self.timezone, "timezone_offset_hours": self.timezone_offset_hours, "ayanamsa": self.ayanamsa, "node": self.node}


def julian_day_ut(dt_utc: datetime) -> float:
    h = dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0 + dt_utc.microsecond / 3.6e9
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, h)


def _split(lon: float) -> tuple[int, float]:
    lon %= 360.0
    s = int(lon // 30)
    return s, lon - 30 * s


def sidereal_positions(jd: float, ayanamsa: str = "LAHIRI", node: str = "mean") -> dict[str, tuple[float, float]]:
    """name -> (sidereal longitude, speed deg/day) for the 9 grahas."""
    out: dict[str, tuple[float, float]] = {}
    try:
        with _LOCK:
            swe.set_sid_mode(AYANAMSA[ayanamsa], 0, 0)
            for name, body in BODIES.items():
                r = swe.calc_ut(jd, body, _FLAGS)[0]
                out[name] = (r[0] % 360.0, r[3])
            rahu = swe.calc_ut(jd, swe.MEAN_NODE if node == "mean" else swe.TRUE_NODE, _FLAGS)[0]
    except swe.Error as exc:
        raise c.DoshaError(f"Ephemeris error: {exc}") from exc
    out["Rahu"] = (rahu[0] % 360.0, rahu[3])
    out["Ketu"] = ((rahu[0] + 180.0) % 360.0, rahu[3])
    return out


def sidereal_ascendant(jd: float, lat: float, lon: float, ayanamsa: str = "LAHIRI") -> float:
    # Only the ascendant is used, and it does not depend on the house system. Porphyry ('O') is defined at every latitude,
    # whereas Placidus raises an error inside the polar circles.
    try:
        with _LOCK:
            swe.set_sid_mode(AYANAMSA[ayanamsa], 0, 0)
            _, ascmc = swe.houses_ex(jd, lat, lon, b"O", swe.FLG_SIDEREAL)
    except swe.Error as exc:
        raise c.DoshaError(f"Ephemeris error computing the ascendant: {exc}") from exc
    return ascmc[0] % 360.0


def saturn_sign_series(start: date, end: date, ayanamsa: str = "LAHIRI", step_days: int = 1) -> list[tuple[date, int]]:
    """(date, sidereal sign of Saturn at 12:00 UT) for every step_days between start and end inclusive."""
    out: list[tuple[date, int]] = []
    if not (MIN_YEAR <= start.year <= MAX_YEAR and MIN_YEAR <= end.year <= MAX_YEAR):
        raise c.DoshaError(f"dates must fall in years {MIN_YEAR}-{MAX_YEAR}")
    d = start
    try:
        with _LOCK:
            swe.set_sid_mode(AYANAMSA[ayanamsa], 0, 0)
            while d <= end:
                jd = swe.julday(d.year, d.month, d.day, 12.0)
                out.append((d, int((swe.calc_ut(jd, swe.SATURN, _FLAGS)[0][0] % 360.0) // 30)))
                d += timedelta(days=step_days)
    except swe.Error as exc:
        raise c.DoshaError(f"Ephemeris error: {exc}") from exc
    return out


def ephemeris_in_use() -> str:
    with _LOCK:
        flag = swe.calc_ut(2451545.0, swe.SUN, swe.FLG_SWIEPH)[1]
    return "moshier (built-in)" if (flag & swe.FLG_MOSEPH) else "swiss ephemeris files"


def build_chart(state: ChartState, shift_minutes: float = 0.0) -> c.Chart:
    """ChartState -> rasi Chart. Manual charts are used as given. shift_minutes moves the birth time (sensitivity checks)."""
    if state.is_manual:
        pl: dict[str, Any] = {}
        for k, v in (state.manual_planets or {}).items():
            if isinstance(v, ManualPlanet):
                pl[k] = {"sign": v.sign, "degree": v.degree, "retrograde": v.retrograde}
            else:
                pl[k] = v
        return c.chart_from_signs(state.manual_lagna, pl, state.manual_lagna_degree)
    jd = julian_day_ut(state.utc_datetime(shift_minutes))
    pos = sidereal_positions(jd, state.ayanamsa, state.node)
    asc = sidereal_ascendant(jd, state.latitude, state.longitude, state.ayanamsa)  # type: ignore[arg-type]
    planets: dict[str, c.P] = {}
    for name, (lon, spd) in pos.items():
        s, d = _split(lon)
        planets[name] = c.P(s, d, True if name in ("Rahu", "Ketu") else spd < 0, lon)
    ls, ld = _split(asc)
    meta: dict[str, Any] = {"source": "birth data", "jd_ut": jd, "ayanamsa": state.ayanamsa, "ephemeris": ephemeris_in_use(), "ascendant_longitude": round(asc, 6)}
    if abs(state.latitude) > POLAR_LAT:  # type: ignore[arg-type]
        meta["warning"] = (f"Birth latitude {state.latitude} is inside a polar circle: the ascendant changes extremely fast and is ill-defined at some times; "
                           "treat lagna-based results (houses, Mangal from lagna, Kala Sarpa type, Gandanta of lagna) as unreliable.")
    ch = c.Chart(ls, ld, planets, True, meta)
    return ch


def describe_chart(ch: c.Chart) -> dict[str, Any]:
    rows = []
    for n in c.PLANETS:
        p = ch.planets[n]
        rows.append({"planet": n, "sign": c.SIGNS_EN[p.sign], "degree": round(p.deg, 4), "house_from_lagna": c.house_from(p.sign, ch.lagna),
                     "retrograde": p.retro, "navamsa": c.SIGNS_EN[c.navamsa_sign(p.sign, p.deg)], "nakshatra": c.nak_info(p.lon)["name"] if ch.degrees_given else None})
    out: dict[str, Any] = {"lagna": {"sign": c.SIGNS_EN[ch.lagna], "degree": round(ch.lagna_deg, 4)}, "planets": rows,
                           "degrees_given": ch.degrees_given, "meta": {k: v for k, v in ch.meta.items() if k != "jd_ut"}}
    if not ch.degrees_given:
        out["warning"] = "Manual chart without degrees: 15 deg assumed. Nakshatra, pada, Gandmool, Gandanta, navamsa and orb-based results are not reliable."
    elif ch.meta.get("warning"):
        out["warning"] = ch.meta["warning"]
    return out
