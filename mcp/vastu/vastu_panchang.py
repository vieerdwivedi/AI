"""Panchang computation and muhurta (griha pravesha / bhumi pujan / shilanyasa) evaluation using Swiss Ephemeris, sidereal.

Rule sources are documented in vastu_knowledge.SOURCES. Lunar months are amanta (new moon to new moon), named by the sidereal sign the Sun
occupies at the month's starting new moon; a month whose start and end new moons share a sign is reported as adhika. Where traditions disagree
(e.g. months for starting construction) the month tier is marked `disputed`, which scores neutral and is flagged in the output.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import vastu_chart as CH
import vastu_data as D
from vastu_geometry import VastuError

KINDS = {"griha_pravesha": "entry", "vastu_puja": "entry", "bhumi_pujan": "foundation", "shilanyasa": "foundation",
         "construction_start": "foundation", "grihaarambha": "foundation"}
MEAN_ELONG_RATE = 12.1908  # degrees per day, mean Moon-Sun


def _signed(x: float) -> float:
    return (x + 180.0) % 360.0 - 180.0


def sun_moon(jd: float, ay: str) -> Tuple[float, float]:
    s = CH.swe()
    with CH.lock():
        s.set_sid_mode(getattr(s, CH.AYANAMSAS[ay]))
        fl = s.FLG_SWIEPH | s.FLG_SIDEREAL
        sun = s.calc_ut(jd, 0, fl)[0][0] % 360.0
        moon = s.calc_ut(jd, 1, fl)[0][0] % 360.0
    return sun, moon


def elongation(jd: float, ay: str) -> float:
    sun, moon = sun_moon(jd, ay)
    return (moon - sun) % 360.0


def _refine_new_moon(t: float, ay: str) -> float:
    for _ in range(12):
        e = _signed(elongation(t, ay))
        t -= e / MEAN_ELONG_RATE
        if abs(e) < 1e-6:
            break
    return t


def new_moon_before(jd: float, ay: str) -> float:
    return _refine_new_moon(jd - elongation(jd, ay) / MEAN_ELONG_RATE, ay)


def new_moon_after(jd: float, ay: str) -> float:
    return _refine_new_moon(new_moon_before(jd, ay) + 29.53, ay)


def lunar_month(jd: float, ay: str) -> Dict[str, Any]:
    nm0 = new_moon_before(jd, ay)
    nm1 = new_moon_after(jd, ay)
    s0 = CH.sign_of(sun_moon(nm0, ay)[0])
    s1 = CH.sign_of(sun_moon(nm1, ay)[0])
    return {"name": D.LUNAR_MONTHS_BY_SUN_SIGN[s0], "adhika": s0 == s1, "starts_with_sun_in": D.SIGNS[s0],
            "convention": "amanta (month begins at new moon), named by the Sun's sidereal sign at that new moon"}


def karana_name(elong: float) -> str:
    k = int(elong // 6.0)
    if k in D.KARANA_FIXED:
        return D.KARANA_FIXED[k]
    return D.KARANA_REPEATING[(k - 1) % 7]


def _utc_from_jd(jd: float) -> datetime:
    y, m, d, h = CH.swe().revjul(jd)
    return datetime(y, m, d, tzinfo=timezone.utc) + timedelta(hours=h)


def sun_rise_set(local_date: datetime, tz: str, lat: float, lon: float) -> Tuple[datetime, datetime]:
    """Local sunrise and sunset (aware datetimes in `tz`) for the civil date of `local_date`."""
    s = CH.swe()
    midnight_utc = CH.to_utc(local_date.replace(hour=0, minute=0, second=0, microsecond=0), tz, None)
    jd0 = CH.julday_utc(midnight_utc)
    geo = (lon, lat, 0.0)
    with CH.lock():
        r1, t1 = s.rise_trans(jd0, 0, s.CALC_RISE | s.BIT_DISC_CENTER, geo, 0.0, 0.0, s.FLG_SWIEPH)
        r2, t2 = s.rise_trans(jd0, 0, s.CALC_SET | s.BIT_DISC_CENTER, geo, 0.0, 0.0, s.FLG_SWIEPH)
    if r1 < 0 or r2 < 0:
        raise VastuError("Sunrise/sunset not found (polar day/night?)")
    z = ZoneInfo(tz)
    return _utc_from_jd(t1[0]).astimezone(z), _utc_from_jd(t2[0]).astimezone(z)


class DayContext:
    """Per-civil-day constants reused across many time samples."""

    def __init__(self, local_date: datetime, tz: str, lat: float, lon: float, ay: str = "LAHIRI"):
        self.tz, self.lat, self.lon, self.ay = tz, lat, lon, ay
        self.date = local_date.replace(hour=0, minute=0, second=0, microsecond=0)
        self.sunrise, self.sunset = sun_rise_set(self.date, tz, lat, lon)
        noon_utc = CH.to_utc(self.date.replace(hour=12), tz, None)
        jd_noon = CH.julday_utc(noon_utc)
        self.month = lunar_month(jd_noon, ay)
        lons, retro, _ = CH.sid_positions(jd_noon, ay)
        sun = lons["Sun"]
        self.combust = {}
        for p in ("Jupiter", "Venus"):
            d = abs(_signed(lons[p] - sun))
            self.combust[p] = {"separation_deg": round(d, 2), "asta": d < D.COMBUST_ORB[p]}
        self.sun_sign = CH.sign_of(sun)
        wd = (self.date.weekday() + 1) % 7  # python Mon=0 -> our Sun=0
        self.weekday = wd
        seg = (self.sunset - self.sunrise) / 8
        n = D.RAHU_KALA_SEGMENT[wd]
        self.rahu_kala = (self.sunrise + seg * (n - 1), self.sunrise + seg * n)


def _local_to_jd(ctx: DayContext, local: datetime) -> float:
    return CH.julday_utc(CH.to_utc(local.replace(tzinfo=None), ctx.tz, None))


def panchang_at(ctx: DayContext, local: datetime) -> Dict[str, Any]:
    jd = _local_to_jd(ctx, local)
    sun, moon = sun_moon(jd, ctx.ay)
    el = (moon - sun) % 360.0
    t = int(el // 12.0) + 1
    n, pada = CH.nakshatra_of(moon)
    lagna = CH.sid_lagna(jd, ctx.lat, ctx.lon, ctx.ay)
    paksha = "Shukla" if t <= 15 else "Krishna"
    tn = t if t <= 15 else t - 15
    tname = "Amavasya" if t == 30 else "Purnima" if t == 15 else D.TITHI_NAMES[tn - 1]
    local_aware = local.replace(tzinfo=ZoneInfo(ctx.tz)) if local.tzinfo is None else local
    before_sunrise = local_aware < ctx.sunrise
    vara_idx = (ctx.weekday - 1) % 7 if before_sunrise else ctx.weekday
    return {"jd_ut": jd, "tithi_number": t, "tithi_in_paksha": tn, "tithi": tname, "paksha": paksha,
            "nakshatra": D.NAKSHATRAS[n], "nakshatra_index": n, "nakshatra_pada": pada, "moon_sign": D.SIGNS[CH.sign_of(moon)],
            "moon_sign_index": CH.sign_of(moon), "karana": karana_name(el), "lagna_sign": D.SIGNS[CH.sign_of(lagna)],
            "lagna_sign_index": CH.sign_of(lagna), "weekday": D.WEEKDAYS[vara_idx], "weekday_index": vara_idx,
            "sun_sign": D.SIGNS[ctx.sun_sign], "lunar_month": ctx.month["name"] + (" (adhika)" if ctx.month["adhika"] else ""),
            "sunrise": ctx.sunrise.strftime("%H:%M"), "sunset": ctx.sunset.strftime("%H:%M"),
            "rahu_kala": f"{ctx.rahu_kala[0].strftime('%H:%M')}-{ctx.rahu_kala[1].strftime('%H:%M')}"}


def _tier(month: str, rule: str) -> str:
    t = D.MONTH_TIERS[rule]
    for k in ("preferred", "disputed", "avoid"):
        if month in t[k]:
            return k
    return "disputed"


def evaluate(ctx: DayContext, local: datetime, kind: str = "griha_pravesha", owner: Optional[CH.Chart] = None) -> Dict[str, Any]:
    if kind not in KINDS:
        raise VastuError(f"kind must be one of {sorted(KINDS)}")
    rule = KINDS[kind]
    p = panchang_at(ctx, local)
    local_aware = local.replace(tzinfo=ZoneInfo(ctx.tz)) if local.tzinfo is None else local
    checks: List[Dict[str, Any]] = []
    blockers: List[str] = []
    score = 0.0

    def add(factor: str, value: str, status: str, pts: float, note: str = "", blocker: bool = False):
        nonlocal score
        score += pts
        checks.append({"factor": factor, "value": value, "status": status, "points": pts, "note": note})
        if blocker:
            blockers.append(f"{factor}: {value}" + (f" ({note})" if note else ""))

    # month
    mname = ctx.month["name"]
    tier = _tier(mname, rule)
    if ctx.month["adhika"]:
        add("lunar month", f"{mname} (adhika)", "avoid", 0, "Adhika (extra) month is set aside for new beginnings", True)
    elif tier == "preferred":
        add("lunar month", mname, "good", 3)
    elif tier == "disputed":
        add("lunar month", mname, "disputed", 0, "Sources/traditions disagree on this month; confirm with your family tradition or priest")
    else:
        add("lunar month", mname, "avoid", 0, "Month traditionally avoided for this event", True)
    if ctx.sun_sign in (8, 11):
        add("solar month (Kharmas)", D.SIGNS[ctx.sun_sign], "caution", -2, "Sun in Sagittarius/Pisces: Kharmas, avoided for auspicious starts in North Indian practice")
    # tithi
    t, tn = p["tithi_number"], p["tithi_in_paksha"]
    if t == 30:
        add("tithi", p["tithi"], "avoid", 0, "Amavasya", True)
    elif tn in (4, 9, 14):
        add("tithi", f"{p['paksha']} {p['tithi']}", "avoid", 0, "Rikta tithi", True)
    elif tn in D.GOOD_TITHI_NUMBERS:
        add("tithi", f"{p['paksha']} {p['tithi']}", "good", 2 if p["paksha"] == "Shukla" else 1)
    elif tn == 8:
        add("tithi", f"{p['paksha']} {p['tithi']}", "caution", -2, "Ashtami avoided in most schools")
    elif tn == 1:
        add("tithi", f"{p['paksha']} {p['tithi']}", "caution", -1, "Pratipada is generally avoided for house events")
    else:
        add("tithi", f"{p['paksha']} {p['tithi']}", "neutral", 0)
    # nakshatra
    nk = p["nakshatra"]
    nt = D.NAK_TIER[nk]
    grp = D.NAK_GROUP[nk]
    if nt == "preferred":
        add("nakshatra", f"{nk} ({grp})", "good", 3)
    elif nt == "acceptable":
        add("nakshatra", f"{nk} ({grp})", "ok", 1)
    else:
        add("nakshatra", f"{nk} ({grp})", "avoid", 0, "Ugra/Tikshna/Mishra nakshatra", True)
    # weekday
    wi = p["weekday_index"]
    if wi in D.GOOD_WEEKDAYS:
        add("weekday", p["weekday"], "good", 2)
    elif wi in D.OK_WEEKDAYS:
        add("weekday", p["weekday"], "ok", 0, "Acceptable; some schools prefer Mon/Wed/Thu/Fri")
    else:
        add("weekday", p["weekday"], "caution", -2, "Tuesday/Saturday avoided in popular practice")
    # karana
    if p["karana"].startswith("Vishti"):
        add("karana", p["karana"], "avoid", 0, "Vishti (Bhadra) is avoided", True)
    # rahu kala
    if ctx.rahu_kala[0] <= local_aware < ctx.rahu_kala[1]:
        add("Rahu Kala", p["rahu_kala"], "avoid", 0, "chosen time falls inside Rahu Kala", True)
    # lagna
    lq = D.SIGN_QUALITY[p["lagna_sign_index"]]
    if lq == "Fixed":
        add("lagna (rising sign)", f"{p['lagna_sign']} (fixed)", "good", 2, "Sthira lagna favoured for a lasting settlement")
    elif lq == "Dual":
        add("lagna (rising sign)", f"{p['lagna_sign']} (dual)", "ok", 1)
    else:
        add("lagna (rising sign)", f"{p['lagna_sign']} (movable)", "neutral", 0, "Movable lagna suits temporary/first-visit entries more than permanent settling")
    # asta
    for pl in ("Jupiter", "Venus"):
        if ctx.combust[pl]["asta"]:
            add(f"{pl} combust (asta)", f"{ctx.combust[pl]['separation_deg']} deg from Sun", "avoid", 0, "Guru/Shukra asta: auspicious starts are postponed", True)
    # owner-specific
    owner_block = None
    if owner is not None:
        mo_n, _ = CH.nakshatra_of(owner.lon["Moon"])
        mo_s = CH.sign_of(owner.lon["Moon"])
        count = (p["nakshatra_index"] - mo_n) % 27 + 1
        tara = (count - 1) % 9 + 1
        if tara in D.TARA_GOOD:
            add("Tara Bala (vs owner's birth star)", f"{D.TARA_NAMES[tara]} ({tara})", "good", 2)
        elif tara in D.TARA_BAD:
            add("Tara Bala (vs owner's birth star)", f"{D.TARA_NAMES[tara]} ({tara})", "caution", -3, "Vipat/Pratyak/Vadha tara")
        else:
            add("Tara Bala (vs owner's birth star)", "Janma (1)", "caution", -1, "Janma tara: neutral to mildly unfavourable")
        h = (p["moon_sign_index"] - mo_s) % 12 + 1
        if h in (1, 3, 6, 7, 10, 11):
            add("Chandra Bala (transit Moon from natal Moon)", f"house {h}", "good", 2)
        elif h in (4, 8, 12):
            add("Chandra Bala (transit Moon from natal Moon)", f"house {h}", "caution", -3, "Moon in 4th/8th/12th from natal Moon")
        else:
            add("Chandra Bala (transit Moon from natal Moon)", f"house {h}", "caution", -1, "Moon in 2nd/5th/9th from natal Moon (mixed)")
        owner_block = {"owner_moon_nakshatra": D.NAKSHATRAS[mo_n], "owner_moon_sign": D.SIGNS[mo_s]}
    verdict = ("not_recommended" if blockers else "recommended" if score >= 8 else "acceptable" if score >= 4 else "weak")
    return {"kind": kind, "rule_set": rule, "local_time": local_aware.strftime("%Y-%m-%d %H:%M"), "panchang": {k: v for k, v in p.items() if k != "jd_ut"},
            "month_detail": ctx.month, "checks": checks, "blockers": blockers, "score": round(score, 1), "score_scale": "max about 12 (+4 with owner)",
            "verdict": verdict, "owner": owner_block,
            "disclaimer": "Traditional muhurta rules; schools differ. Confirm the final time with a priest/panchang for your region."}


def check_moment(date: str, time: str, tz: str, lat: float, lon: float, kind: str = "griha_pravesha", owner: Optional[CH.Chart] = None,
                 ay: str = "LAHIRI") -> Dict[str, Any]:
    local = CH.parse_local(date, time)
    ctx = DayContext(local, tz, lat, lon, ay)
    return evaluate(ctx, local, kind, owner)


def find_dates(start: str, end: str, tz: str, lat: float, lon: float, kind: str = "griha_pravesha", owner: Optional[CH.Chart] = None,
               ay: str = "LAHIRI", top_n: int = 15, include_acceptable: bool = True, step_minutes: int = 20, window_hours: float = 7.0) -> Dict[str, Any]:
    d0 = datetime.strptime(start, "%Y-%m-%d")
    d1 = datetime.strptime(end, "%Y-%m-%d")
    if d1 < d0:
        raise VastuError("end must not be before start")
    if (d1 - d0).days > 400:
        raise VastuError("Range too long: use at most 400 days per call")
    step = timedelta(minutes=max(10, int(step_minutes)))
    days: List[Dict[str, Any]] = []
    d = d0
    while d <= d1:
        ctx = DayContext(d, tz, lat, lon, ay)
        t = ctx.sunrise.replace(tzinfo=None) + timedelta(minutes=10)
        end_t = ctx.sunrise.replace(tzinfo=None) + timedelta(hours=window_hours)
        slots = []
        while t <= end_t:
            ev = evaluate(ctx, t, kind, owner)
            if not ev["blockers"]:
                slots.append((t, ev))
            t += step
        if slots:
            # group contiguous slots; pick the window holding the best score
            groups: List[List[Tuple[datetime, Dict[str, Any]]]] = [[slots[0]]]
            for s in slots[1:]:
                if s[0] - groups[-1][-1][0] <= step:
                    groups[-1].append(s)
                else:
                    groups.append([s])
            best = max(groups, key=lambda g: (max(x[1]["score"] for x in g), len(g)))
            peak = max(best, key=lambda x: x[1]["score"])
            ev = peak[1]
            if ev["verdict"] in ("recommended",) or (include_acceptable and ev["verdict"] == "acceptable"):
                days.append({"date": d.strftime("%Y-%m-%d"), "weekday": ev["panchang"]["weekday"], "lunar_month": ev["panchang"]["lunar_month"],
                             "tithi": f"{ev['panchang']['paksha']} {ev['panchang']['tithi']}", "nakshatra": ev["panchang"]["nakshatra"],
                             "window": f"{best[0][0].strftime('%H:%M')}-{(best[-1][0] + step).strftime('%H:%M')}",
                             "best_time": peak[0].strftime("%H:%M"), "lagna_at_best_time": ev["panchang"]["lagna_sign"],
                             "score": ev["score"], "verdict": ev["verdict"],
                             "cautions": [f"{c['factor']}: {c['value']}" for c in ev["checks"] if c["status"] in ("caution", "disputed")]})
        d += timedelta(days=1)
    days.sort(key=lambda r: (-r["score"], r["date"]))
    return {"kind": kind, "range": [start, end], "place": {"timezone": tz, "latitude": lat, "longitude": lon},
            "owner_considered": owner is not None, "days_found": len(days), "candidates": days[:max(1, top_n)],
            "note": ("Windows are sampled every few minutes between sunrise and about 7 hours after; blockers (Rahu Kala, Vishti, adhika, avoided "
                     "nakshatra/tithi/month, Guru-Shukra asta) remove a slot. Final muhurta should be confirmed with a priest/local panchang."),
            "disclaimer": "Traditional rules; schools differ."}


def rahu_mukha(sun_sign_index: int) -> Dict[str, Any]:
    for name, v in D.RAHU_MUKHA.items():
        if sun_sign_index in v["signs"]:
            return {"group": name, "rahu_head_corner": v["rahu_head"], "start_digging_at": v["start_dig"],
                    "confidence": "traditional, sources differ",
                    "note": ("Popularly transmitted Rahu-mukha (Shesha/Rahu chakra) rule: Rahu's head moves anticlockwise through the corners every three "
                             "solar months; do not start digging at the head and begin at the corner shown. Texts and teachers differ "
                             "(modern pages also say 'start at NE'); confirm with your priest.")}
    raise VastuError("invalid sun sign")
