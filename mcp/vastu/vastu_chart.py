"""Birth-state model, sidereal chart builder and low-level Swiss Ephemeris helpers for the Vastu MCP (lazy import, one lock)."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

import vastu_data as D

AYANAMSAS = {
    "LAHIRI": "SIDM_LAHIRI", "RAMAN": "SIDM_RAMAN", "KP": "SIDM_KRISHNAMURTI_VP291", "TRUE_CITRA": "SIDM_TRUE_CITRA",
    "FAGAN_BRADLEY": "SIDM_FAGAN_BRADLEY", "YUKTESHWAR": "SIDM_YUKTESHWAR",
}
_ALIASES = {"CHITRAPAKSHA": "LAHIRI", "KRISHNAMURTI": "KP", "B_V_RAMAN": "RAMAN", "TRUE_CHITRA": "TRUE_CITRA"}
_PIDS = {"Sun": 0, "Moon": 1, "Mercury": 2, "Venus": 3, "Mars": 4, "Jupiter": 5, "Saturn": 6}
BODIES = ["Lagna"] + D.PLANETS


class ChartError(ValueError):
    pass


class ChartState(BaseModel):
    """Birth details. Give EITHER (date, time, latitude, longitude, timezone|utc_offset) OR `manual_longitudes`."""

    model_config = ConfigDict(extra="ignore")

    name: Optional[str] = Field(None, description="Optional label for the person (used in household reports)")
    date: Optional[str] = Field(None, description="Local birth date YYYY-MM-DD")
    time: Optional[str] = Field(None, description="Local birth time HH:MM or HH:MM:SS (24h)")
    latitude: Optional[float] = Field(None, description="Degrees, north positive")
    longitude: Optional[float] = Field(None, description="Degrees, east positive")
    timezone: Optional[str] = Field(None, description="IANA zone, e.g. Asia/Kolkata")
    utc_offset: Optional[float] = Field(None, description="Hours east of UTC; used only if `timezone` is not given")
    ayanamsa: str = Field("LAHIRI", description=f"Sidereal ayanamsa: {', '.join(AYANAMSAS)}")
    node_type: str = Field("mean", description="Rahu/Ketu: 'mean' (default) or 'true'")
    manual_longitudes: Optional[Dict[str, float]] = Field(
        None, description="Alternative to birth data: sidereal longitudes 0-360 keyed Lagna, Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu.")
    retrograde: Optional[list] = Field(None, description="With manual_longitudes: planets that are retrograde")

    @field_validator("ayanamsa")
    @classmethod
    def _ay(cls, v: str) -> str:
        k = v.strip().upper().replace(" ", "_").replace("-", "_")
        k = _ALIASES.get(k, k)
        if k not in AYANAMSAS:
            raise ValueError(f"Unknown ayanamsa '{v}'. Use one of {list(AYANAMSAS)}")
        return k

    @field_validator("node_type")
    @classmethod
    def _nt(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("mean", "true"):
            raise ValueError("node_type must be 'mean' or 'true'")
        return v

    @model_validator(mode="after")
    def _need(self):
        if self.manual_longitudes:
            norm: Dict[str, float] = {}
            for k, v in self.manual_longitudes.items():
                kk = k.strip().capitalize()
                if kk not in BODIES:
                    raise ValueError(f"Unknown body '{k}' in manual_longitudes. Use {BODIES}")
                norm[kk] = float(v) % 360.0
            missing = [p for p in D.SEVEN if p not in norm]
            if missing:
                raise ValueError(f"manual_longitudes missing: {missing}")
            if "Rahu" not in norm:
                raise ValueError("manual_longitudes needs Rahu (Ketu is derived)")
            self.manual_longitudes = norm
            return self
        for f in ("date", "time", "latitude", "longitude"):
            if getattr(self, f) is None:
                raise ValueError(f"Missing '{f}'. Provide birth data (date, time, latitude, longitude, timezone) or manual_longitudes.")
        if self.timezone is None and self.utc_offset is None:
            raise ValueError("Provide `timezone` (IANA) or `utc_offset`.")
        if not -90 <= self.latitude <= 90 or not -180 <= self.longitude <= 180:
            raise ValueError("latitude must be -90..90 and longitude -180..180")
        return self


@dataclass
class Chart:
    lon: Dict[str, float]
    retro: Dict[str, bool] = field(default_factory=dict)
    ayanamsa: str = "LAHIRI"
    ayanamsa_value: Optional[float] = None
    jd_ut: Optional[float] = None
    utc: Optional[str] = None
    utc_dt: Optional[datetime] = None
    source: str = "ephemeris"
    has_lagna: bool = True
    notes: list = field(default_factory=list)
    name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None


_LOCK = threading.Lock()
_SWE = None


def swe():
    global _SWE
    if _SWE is None:
        try:
            import swisseph  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ChartError("pyswisseph is not installed. Run: pip install -r requirements.txt") from exc
        _SWE = swisseph
    return _SWE


def lock() -> threading.Lock:
    return _LOCK


def parse_local(date: str, time: str) -> datetime:
    try:
        d = datetime.strptime(date, "%Y-%m-%d")
    except ValueError as exc:
        raise ChartError("date must be YYYY-MM-DD") from exc
    fmt = "%H:%M:%S" if time.count(":") == 2 else "%H:%M"
    try:
        t = datetime.strptime(time, fmt)
    except ValueError as exc:
        raise ChartError("time must be HH:MM or HH:MM:SS") from exc
    return d.replace(hour=t.hour, minute=t.minute, second=t.second)


def to_utc(local: datetime, tz: Optional[str], utc_offset: Optional[float]) -> datetime:
    if tz:
        try:
            return local.replace(tzinfo=ZoneInfo(tz)).astimezone(timezone.utc)
        except ZoneInfoNotFoundError as exc:
            raise ChartError(f"Unknown timezone '{tz}'") from exc
    if utc_offset is None:
        raise ChartError("Provide timezone or utc_offset")
    return (local - timedelta(hours=utc_offset)).replace(tzinfo=timezone.utc)


def julday_utc(utc: datetime) -> float:
    return swe().julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600)


def sid_positions(jd: float, ayanamsa: str = "LAHIRI", node_type: str = "mean") -> Tuple[Dict[str, float], Dict[str, bool], float]:
    """Sidereal longitudes of the nine grahas at `jd` (UT). Returns (lon, retro, ayanamsa_value)."""
    s = swe()
    with _LOCK:
        s.set_sid_mode(getattr(s, AYANAMSAS[ayanamsa]))
        ay = s.get_ayanamsa_ut(jd)
        flags = s.FLG_SWIEPH | s.FLG_SPEED | s.FLG_SIDEREAL
        lon: Dict[str, float] = {}
        retro: Dict[str, bool] = {}
        for name, pid in _PIDS.items():
            xx, _ = s.calc_ut(jd, pid, flags)
            lon[name] = xx[0] % 360.0
            retro[name] = xx[3] < 0
        nid = s.MEAN_NODE if node_type == "mean" else s.TRUE_NODE
        xx, _ = s.calc_ut(jd, nid, flags)
        lon["Rahu"] = xx[0] % 360.0
        lon["Ketu"] = (xx[0] + 180.0) % 360.0
        retro["Rahu"] = retro["Ketu"] = True if node_type == "mean" else xx[3] < 0
    return lon, retro, ay


def sid_lagna(jd: float, lat: float, lon: float, ayanamsa: str = "LAHIRI") -> float:
    s = swe()
    with _LOCK:
        s.set_sid_mode(getattr(s, AYANAMSAS[ayanamsa]))
        _, ascmc = s.houses_ex(jd, lat, lon, b"W", s.FLG_SIDEREAL)
    return ascmc[0] % 360.0


def build_chart(state: ChartState) -> Chart:
    if state.manual_longitudes:
        lon = dict(state.manual_longitudes)
        lon.setdefault("Ketu", (lon["Rahu"] + 180.0) % 360.0)
        has_lagna = "Lagna" in lon
        retro = {p: (p in (state.retrograde or [])) for p in D.PLANETS}
        notes = ["manual_longitudes: no birth date/place, so dasha/timing tools are unavailable."]
        if not has_lagna:
            notes.append("No Lagna supplied: house-based tools (4th house, house lords, entrance via lagna) are unavailable.")
        return Chart(lon=lon, retro=retro, ayanamsa=state.ayanamsa, source="manual", has_lagna=has_lagna, notes=notes, name=state.name)
    local = parse_local(state.date, state.time)
    utc = to_utc(local, state.timezone, state.utc_offset)
    jd = julday_utc(utc)
    lon, retro, ay = sid_positions(jd, state.ayanamsa, state.node_type)
    lon["Lagna"] = sid_lagna(jd, state.latitude, state.longitude, state.ayanamsa)
    return Chart(lon=lon, retro=retro, ayanamsa=state.ayanamsa, ayanamsa_value=ay, jd_ut=jd, utc=utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
                 utc_dt=utc, latitude=state.latitude, longitude=state.longitude, timezone=state.timezone, name=state.name)


# --------------------------------------------------------------------------------------------------------------------
# tiny sidereal helpers
# --------------------------------------------------------------------------------------------------------------------
def sign_of(lon: float) -> int:
    return int((lon % 360.0) // 30)


def deg_in_sign(lon: float) -> float:
    return (lon % 360.0) % 30.0


def nakshatra_of(lon: float) -> Tuple[int, int]:
    """(nakshatra index 0..26, pada 1..4)."""
    x = (lon % 360.0) / (360.0 / 27)
    n = int(x)
    pada = int((x - n) * 4) + 1
    return n, min(pada, 4)


def house_of(lon: float, lagna_lon: float) -> int:
    return (sign_of(lon) - sign_of(lagna_lon)) % 12 + 1


def dms(deg: float) -> str:
    deg = deg % 360.0
    s = int(deg // 30)
    d = deg - 30 * s
    m = (d - int(d)) * 60
    return f"{int(d):02d}°{int(m):02d}' {D.SIGNS[s]}"
