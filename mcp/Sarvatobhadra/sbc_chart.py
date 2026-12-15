"""Moment/birth model and sidereal sky for the Sarvatobhadra MCP (Swiss Ephemeris). All sky numerics live here; the engine never imports swisseph.

A `Moment` is either real (date, time, latitude, longitude, timezone | utc_offset) or manual (sidereal longitudes, optional motion/weekday).
One lock guards the ephemeris because sidereal mode is global state.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

import sbc_data as D


class ChartError(ValueError):
    pass


_PIDS = {"Sun": 0, "Moon": 1, "Mars": 4, "Mercury": 2, "Jupiter": 5, "Venus": 3, "Saturn": 6}
_LOCK = threading.RLock()
_SWE = None


def _swe():
    global _SWE
    if _SWE is None:
        try:
            import swisseph  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise ChartError("pyswisseph is not installed. Run: pip install pyswisseph") from exc
        for cand in (os.environ.get("SE_EPHE_PATH", ""), "/usr/share/ephe"):
            if cand and os.path.isdir(cand):
                swisseph.set_ephe_path(cand)
                break
        _SWE = swisseph
    return _SWE


MOTIONS = ("retrograde", "swift", "mean")


class Moment(BaseModel):
    """A birth or transit moment. Give date+time+place, `now`=true, or `manual_longitudes`."""

    model_config = ConfigDict(extra="ignore")

    date: Optional[str] = Field(None, description="Local date YYYY-MM-DD")
    time: Optional[str] = Field(None, description="Local time HH:MM or HH:MM:SS (24h)")
    latitude: Optional[float] = Field(None, description="Degrees, north positive (needed for sunrise-based weekday; optional otherwise)")
    longitude: Optional[float] = Field(None, description="Degrees, east positive")
    timezone: Optional[str] = Field(None, description="IANA zone, e.g. Asia/Kolkata")
    utc_offset: Optional[float] = Field(None, description="Hours east of UTC; used only if `timezone` is not given")
    now: bool = Field(False, description="Use the current clock time (UTC) instead of date/time")
    ayanamsa: str = Field("LAHIRI", description=f"Sidereal ayanamsa: {', '.join(D.AYANAMSAS)}")
    node_type: str = Field("mean", description="Rahu/Ketu: 'mean' (default) or 'true'")
    vara_mode: str = Field("sunrise", description="Weekday (vara) rule: 'sunrise' (Hindu day starts at sunrise; needs latitude/longitude) or 'civil' (midnight)")
    manual_longitudes: Optional[Dict[str, float]] = Field(
        None, description="Alternative to a real moment: sidereal longitudes 0-360 for Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu (Ketu derived)")
    manual_motion: Optional[Dict[str, str]] = Field(None, description="With manual_longitudes: per graha 'retrograde' | 'swift' | 'mean' (default mean; nodes are always retrograde)")
    manual_weekday: Optional[str] = Field(None, description="With manual_longitudes: weekday name, e.g. 'Thursday' (else weekday-based references are skipped)")
    manual_lagna: Optional[float] = Field(None, description="With manual_longitudes: sidereal longitude of the ascendant (0-360), needed for lagna/house references")

    @field_validator("ayanamsa")
    @classmethod
    def _ay(cls, v: str) -> str:
        k = v.strip().upper().replace(" ", "_").replace("-", "_")
        k = D.AYANAMSA_ALIASES.get(k, k)
        if k not in D.AYANAMSAS:
            raise ValueError(f"Unknown ayanamsa '{v}'. Use one of {list(D.AYANAMSAS)}")
        return k

    @field_validator("node_type")
    @classmethod
    def _nt(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("mean", "true"):
            raise ValueError("node_type must be 'mean' or 'true'")
        return v

    @field_validator("vara_mode")
    @classmethod
    def _vm(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("sunrise", "civil"):
            raise ValueError("vara_mode must be 'sunrise' or 'civil'")
        return v

    @model_validator(mode="after")
    def _need(self):
        if self.manual_longitudes:
            norm: Dict[str, float] = {}
            for k, v in self.manual_longitudes.items():
                kk = k.strip().capitalize()
                if kk not in D.GRAHAS:
                    raise ValueError(f"Unknown body '{k}' in manual_longitudes. Use {D.GRAHAS}")
                norm[kk] = float(v) % 360.0
            missing = [p for p in D.PLANETS if p not in norm]
            if missing:
                raise ValueError(f"manual_longitudes missing: {missing}")
            if "Rahu" not in norm:
                raise ValueError("manual_longitudes needs Rahu (Ketu is derived)")
            self.manual_longitudes = norm
            if self.manual_motion:
                mm: Dict[str, str] = {}
                for k, v in self.manual_motion.items():
                    kk, vv = k.strip().capitalize(), v.strip().lower()
                    if kk not in D.GRAHAS or vv not in MOTIONS:
                        raise ValueError(f"manual_motion: '{k}': '{v}' invalid (graha name; motion one of {MOTIONS})")
                    mm[kk] = vv
                self.manual_motion = mm
            if self.manual_lagna is not None:
                self.manual_lagna = float(self.manual_lagna) % 360.0
            if self.manual_weekday:
                wd = self.manual_weekday.strip().capitalize()
                if wd not in D.VARA_LORDS:
                    raise ValueError(f"manual_weekday must be one of {list(D.VARA_LORDS)}")
                self.manual_weekday = wd
            return self
        if self.now:
            if self.timezone is None and self.utc_offset is None:
                self.utc_offset = 0.0
            return self
        for f in ("date", "time"):
            if getattr(self, f) is None:
                raise ValueError(f"Missing '{f}'. Provide date, time (+ timezone or utc_offset), now=true, or manual_longitudes.")
        if self.timezone is None and self.utc_offset is None:
            raise ValueError("Provide `timezone` (IANA) or `utc_offset`.")
        if self.latitude is not None and not -90 <= self.latitude <= 90:
            raise ValueError("latitude must be -90..90")
        if self.longitude is not None and not -180 <= self.longitude <= 180:
            raise ValueError("longitude must be -180..180")
        return self


@dataclass
class Sky:
    lon: Dict[str, float]
    speed: Dict[str, float] = field(default_factory=dict)
    motion: Dict[str, str] = field(default_factory=dict)  # per graha: retrograde | swift | mean
    ayanamsa: str = "LAHIRI"
    ayanamsa_value: Optional[float] = None
    jd_ut: Optional[float] = None
    utc: Optional[str] = None
    local: Optional[str] = None
    weekday: Optional[str] = None
    vara_note: Optional[str] = None
    lagna: Optional[float] = None  # sidereal ascendant, when place (or manual_lagna) is known
    source: str = "ephemeris"
    notes: list = field(default_factory=list)

    @property
    def tithi(self) -> int:
        return tithi_number(self.lon["Sun"], self.lon["Moon"])


def tithi_number(sun: float, moon: float) -> int:
    return int(((moon - sun) % 360.0) // 12.0) + 1


def _utc_of(m: Moment) -> datetime:
    if m.now:
        return datetime.now(timezone.utc).replace(microsecond=0)
    try:
        d = datetime.strptime(m.date, "%Y-%m-%d")
    except ValueError as exc:
        raise ChartError("date must be YYYY-MM-DD (a real calendar date)") from exc
    fmt = "%H:%M:%S" if m.time.count(":") == 2 else "%H:%M"
    try:
        t = datetime.strptime(m.time, fmt)
    except ValueError as exc:
        raise ChartError("time must be HH:MM or HH:MM:SS (24h)") from exc
    local = d.replace(hour=t.hour, minute=t.minute, second=t.second)
    if m.timezone:
        try:
            return local.replace(tzinfo=ZoneInfo(m.timezone)).astimezone(timezone.utc)
        except ZoneInfoNotFoundError as exc:
            raise ChartError(f"Unknown timezone '{m.timezone}'") from exc
    return (local - timedelta(hours=m.utc_offset or 0.0)).replace(tzinfo=timezone.utc)


def to_utc(m: Moment) -> datetime:
    return _utc_of(m)


def _local_of(m: Moment, utc: datetime) -> datetime:
    if m.timezone:
        return utc.astimezone(ZoneInfo(m.timezone)).replace(tzinfo=None)
    return (utc + timedelta(hours=m.utc_offset or 0.0)).replace(tzinfo=None)


def _jd(utc: datetime) -> float:
    return _swe().julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600)


def _set_mode(m: Moment) -> None:
    swe = _swe()
    attr = D.AYANAMSAS[m.ayanamsa]
    if not hasattr(swe, attr):
        raise ChartError(f"This pyswisseph build has no '{attr}' for ayanamsa {m.ayanamsa}")
    swe.set_sid_mode(getattr(swe, attr))


def _classify_motion(g: str, speed: float) -> str:
    if g in ("Sun", "Moon", "Rahu", "Ketu"):
        return "retrograde" if g in ("Rahu", "Ketu") else "mean"
    if speed < 0:
        return "retrograde"
    if speed > D.FAST_RATIO * D.MEAN_SPEED[g]:
        return "swift"
    return "mean"


def _weekday(m: Moment, utc: datetime, jd: float) -> tuple[str, str]:
    """Weekday of the Hindu day containing the moment. Returns (weekday, note)."""
    loc = _local_of(m, utc)
    civil = D.WEEKDAYS[loc.weekday()]
    if m.vara_mode == "civil":
        return civil, "civil weekday (midnight to midnight)"
    if m.latitude is None or m.longitude is None:
        return civil, "latitude/longitude not given: civil weekday used instead of the sunrise-based vara"
    swe = _swe()
    midnight_local = loc.replace(hour=0, minute=0, second=0)
    midnight_utc = utc - (loc - midnight_local)
    jd0 = _jd(midnight_utc) - 0.01
    try:
        res, tret = swe.rise_trans(jd0, swe.SUN, swe.CALC_RISE, (m.longitude, m.latitude, 0.0), 1013.25, 15.0)
    except Exception as exc:
        return civil, f"sunrise could not be computed ({exc}); civil weekday used"
    if res != 0:
        return civil, "no sunrise at this latitude on this date; civil weekday used"
    if jd < tret[0]:
        prev = D.WEEKDAYS[(loc.weekday() - 1) % 7]
        return prev, "before sunrise: the previous weekday governs (Hindu day)"
    return civil, "after sunrise: civil weekday governs"


def build_sky(m: Moment) -> Sky:
    if m.manual_longitudes:
        lon = dict(m.manual_longitudes)
        lon.setdefault("Ketu", (lon["Rahu"] + 180.0) % 360.0)
        mm = m.manual_motion or {}
        motion = {g: mm.get(g, "retrograde" if g in ("Rahu", "Ketu") else "mean") for g in D.GRAHAS}
        motion["Rahu"] = motion["Ketu"] = "retrograde"
        notes = ["Manual longitudes: motion defaults to 'mean' unless manual_motion says otherwise."]
        if not m.manual_weekday:
            notes.append("No manual_weekday: weekday-based references and the Mercury/Moon phase rules that need none are unaffected, vara is unavailable.")
        return Sky(lon=lon, motion=motion, ayanamsa=m.ayanamsa, source="manual", weekday=m.manual_weekday, lagna=m.manual_lagna, notes=notes)
    utc = _utc_of(m)
    swe = _swe()
    with _LOCK:
        jd = _jd(utc)
        _set_mode(m)
        ay = swe.get_ayanamsa_ut(jd)
        flags = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL
        lon: Dict[str, float] = {}
        speed: Dict[str, float] = {}
        for name, pid in _PIDS.items():
            xx, _ = swe.calc_ut(jd, pid, flags)
            lon[name], speed[name] = xx[0] % 360.0, xx[3]
        nid = swe.MEAN_NODE if m.node_type == "mean" else swe.TRUE_NODE
        try:
            xx, _ = swe.calc_ut(jd, nid, flags)
            rahu, rsp = xx[0] % 360.0, xx[3]
        except Exception:  # star-based ayanamsa + true node on the built-in ephemeris
            xx, _ = swe.calc_ut(jd, nid, swe.FLG_SWIEPH | swe.FLG_SPEED)
            rahu, rsp = (xx[0] - ay) % 360.0, xx[3]
        lon["Rahu"], speed["Rahu"] = rahu, rsp
        lon["Ketu"], speed["Ketu"] = (rahu + 180.0) % 360.0, rsp
        wd, note = _weekday(m, utc, jd)
        lagna = None
        if m.latitude is not None and m.longitude is not None:
            try:
                _, ascmc = swe.houses_ex(jd, m.latitude, m.longitude, b"P", swe.FLG_SIDEREAL)
                lagna = ascmc[0] % 360.0
            except Exception:  # polar latitudes: no ascendant
                lagna = None
    motion = {g: _classify_motion(g, speed[g]) for g in D.GRAHAS}
    loc = _local_of(m, utc)
    return Sky(lon=lon, speed=speed, motion=motion, ayanamsa=m.ayanamsa, ayanamsa_value=ay, jd_ut=jd, utc=utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
               local=loc.strftime("%Y-%m-%d %H:%M:%S"), weekday=wd, vara_note=note, lagna=lagna)


def shift(m: Moment, hours: float) -> Moment:
    """The same moment moved by `hours` (real moments only), keeping place/zone/settings."""
    if m.manual_longitudes:
        raise ChartError("Cannot step a manual chart through time.")
    utc = _utc_of(m) + timedelta(hours=hours)
    loc = _local_of(m, utc)
    return m.model_copy(update={"now": False, "date": loc.strftime("%Y-%m-%d"), "time": loc.strftime("%H:%M:%S")})


def clock_warning(m: Moment) -> Optional[str]:
    if m.manual_longitudes or m.now or not m.timezone:
        return None
    d = datetime.strptime(m.date, "%Y-%m-%d")
    fmt = "%H:%M:%S" if m.time.count(":") == 2 else "%H:%M"
    t = datetime.strptime(m.time, fmt)
    local = d.replace(hour=t.hour, minute=t.minute, second=t.second)
    z = ZoneInfo(m.timezone)
    a, b = local.replace(tzinfo=z, fold=0), local.replace(tzinfo=z, fold=1)
    if a.utcoffset() != b.utcoffset():
        back = a.astimezone(timezone.utc).astimezone(z).replace(tzinfo=None)
        if back != local:
            return f"The local time {m.time} on {m.date} does not exist in {m.timezone} (daylight-saving gap); read as {back.strftime('%H:%M:%S')}."
        return f"The local time {m.time} on {m.date} occurs twice in {m.timezone} (daylight-saving overlap); the first occurrence was used."
    return None
