"""Event engine: charts, ingresses, lunations, eclipses, slow-planet cycles, Barbault index.

All functions take/return plain JSON-friendly dicts. Dates in results are ISO strings in UTC plus (optionally) local time.
"""

from __future__ import annotations

import math
from typing import Any, Optional

import swisseph as swe

import md_astro as A
from md_astro import MundaneError

SYNODIC_NOTE = "Mean synodic periods are averages; real gaps vary by a few years because of retrograde passes and orbital eccentricity."


# ---------------------------------------------------------------------------------------------
# formatting
# ---------------------------------------------------------------------------------------------
def stamp(jd: float, tz: Optional[str] = None) -> dict[str, Any]:
    u = A.jd_to_dt(jd)
    out: dict[str, Any] = {"utc": u.isoformat(), "jd_ut": round(jd, 6)}
    if tz:
        zone = A.get_tz(tz)
        out["local"] = A.jd_to_dt(jd, zone).isoformat()
        out["weekday_local"] = A.WEEKDAY_NAMES[A.weekday_index_utc(jd, zone)]
    else:
        out["weekday_utc"] = A.WEEKDAY_NAMES[A.weekday_index_utc(jd)]
    return out


def point(planet: str, jd: float, zodiac: str, ayanamsa: str) -> dict[str, Any]:
    x = A.lon(planet, jd, zodiac, ayanamsa)
    d = A.describe_lon(x, zodiac)
    d["retrograde"] = A.speed(planet, jd) < 0 and planet not in ("Sun", "Moon")
    return d


def window(start: Optional[str], end: Optional[str], tz: str, default_years: float, max_years: float) -> tuple[float, float]:
    a = A.when_to_jd(start, tz) if start else A.dt_to_jd(A.parse_when(None, "UTC"))
    b = A.when_to_jd(end, tz) if end else a + 365.25 * default_years
    if b <= a:
        raise MundaneError("end must be after start")
    if (b - a) > 365.25 * max_years:
        raise MundaneError(f"window too long: at most {max_years:g} years for this search")
    return a, b


# ---------------------------------------------------------------------------------------------
# chart casting
# ---------------------------------------------------------------------------------------------
def cast_chart(jd: float, lat: float, lng: float, zodiac: str = "tropical", ayanamsa: str = "LAHIRI",
               house_system: str = "placidus", tz: Optional[str] = None, planets: Optional[list[str]] = None,
               with_aspects: bool = True, label: str = "") -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise MundaneError("latitude must be -90..90 and longitude -180..180")
    names = [A.check_planet(p) for p in planets] if planets else list(A.ALL_PLANETS)
    h = A.houses(jd, lat, lng, zodiac, ayanamsa, house_system)
    cusps = h["cusps"]
    lons: dict[str, float] = {}
    rows: dict[str, Any] = {}
    for p in names:
        x = A.lon(p, jd, zodiac, ayanamsa)
        lons[p] = x
        d = A.describe_lon(x, zodiac)
        d["house"] = A.house_of(x, cusps)
        d["speed_deg_per_day"] = round(A.speed(p, jd), 4)
        d["retrograde"] = A.speed(p, jd) < 0 and p not in ("Sun", "Moon")
        d["sign_element"] = A.element_of(A.sign_index(x))
        d["sign_mode"] = A.mode_of(A.sign_index(x))
        rows[p] = d
    sun, moon = A.lon("Sun", jd, zodiac, ayanamsa), A.lon("Moon", jd, zodiac, ayanamsa)
    elong = A.norm360(moon - sun)
    out: dict[str, Any] = {
        "label": label, "time": stamp(jd, tz), "zodiac": zodiac,
        "ayanamsa": ayanamsa if zodiac == "sidereal" else None,
        "ayanamsa_degrees": round(A.ayanamsa_deg(jd, ayanamsa), 5) if zodiac == "sidereal" else None,
        "location": {"latitude": lat, "longitude": lng},
        "house_system": h["system"], "house_note": h["note"],
        "ascendant": A.describe_lon(h["ascendant"], zodiac), "midheaven": A.describe_lon(h["mc"], zodiac),
        "houses": [{"house": i + 1, **A.describe_lon(c, zodiac)} for i, c in enumerate(cusps)],
        "planets": rows,
        "lunar_phase": {"elongation_deg": round(elong, 3), "phase": phase_name(elong)},
        "element_balance": _balance(rows, "sign_element", A.ELEMENTS),
        "mode_balance": _balance(rows, "sign_mode", A.MODES),
        "ephemeris": A.ephemeris_in_use(),
    }
    if with_aspects:
        pts = dict(lons)
        pts["Ascendant"], pts["Midheaven"] = h["ascendant"], h["mc"]
        out["aspects"] = A.aspects_between(pts)
    return out


def _balance(rows: dict[str, Any], key: str, order: list[str]) -> dict[str, int]:
    core = [p for p in rows if p in ("Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto")]
    return {k: sum(1 for p in core if rows[p][key] == k) for k in order}


def phase_name(elong: float) -> str:
    names = ["New Moon", "Waxing crescent", "First quarter", "Waxing gibbous", "Full Moon", "Waning gibbous", "Last quarter", "Waning crescent"]
    return names[int(((elong + 22.5) % 360) // 45)]


def positions(jd: float, zodiac: str, ayanamsa: str, planets: Optional[list[str]] = None, tz: Optional[str] = None) -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    names = [A.check_planet(p) for p in planets] if planets else list(A.ALL_PLANETS)
    rows = {}
    for p in names:
        d = point(p, jd, zodiac, ayanamsa)
        d["speed_deg_per_day"] = round(A.speed(p, jd), 4)
        d["ecliptic_latitude"] = round(A.tropical(p, jd)[2], 4)
        rows[p] = d
    return {"time": stamp(jd, tz), "zodiac": zodiac, "ayanamsa": ayanamsa if zodiac == "sidereal" else None, "planets": rows,
            "ephemeris": A.ephemeris_in_use()}


# ---------------------------------------------------------------------------------------------
# solar ingresses
# ---------------------------------------------------------------------------------------------
INGRESS_TARGET = {"aries": 0, "cancer": 90, "libra": 180, "capricorn": 270}


def solar_ingress_jd(year: int, sign_index: int, zodiac: str, ayanamsa: str) -> float:
    """JD of the Sun entering sign `sign_index` (0 = Aries) of the zodiac, in the Gregorian `year`."""
    target = sign_index * 30.0
    # Tropical Aries ~ Mar 20 each year; sidereal sign entries run about ayanamsa degrees (~24 days) later.
    approx_doy = 79 + sign_index * 30.4375
    if zodiac == "sidereal":
        approx_doy += A.ayanamsa_deg(A.dt_to_jd(A.parse_when(f"{year}-07-01", "UTC")), ayanamsa) / 0.9856
    guess = A.when_to_jd(f"{year}-01-01", "UTC") + approx_doy
    jd = A.find_sun_longitude(target, guess, zodiac, ayanamsa)
    # keep the root in the requested calendar year when the guess drifted over a year boundary
    y = A.jd_to_dt(jd).year
    if y != year:
        jd += 365.2422 * (year - y)
        jd = A.find_sun_longitude(target, jd, zodiac, ayanamsa)
    return jd + 1e-5  # one second past the boundary so the Sun reads as inside the new sign, never at 359.99999 of the old one


def list_solar_ingresses(year: int, zodiac: str, ayanamsa: str, tz: Optional[str]) -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    if not 1 <= year <= 2900:
        raise MundaneError("year must be 1..2900")
    rows = []
    for s in range(12):
        jd = solar_ingress_jd(year, s, zodiac, ayanamsa)
        row = {"sign": A.SIGNS[s], "rashi": A.SIGNS_SKT[s], **stamp(jd, tz)}
        if zodiac == "tropical" and s % 3 == 0:
            row["event"] = {0: "March equinox", 3: "June solstice", 6: "September equinox", 9: "December solstice"}[s]
        if zodiac == "sidereal":
            row["sankranti"] = f"{A.SIGNS_SKT[s]} Sankranti"
        rows.append(row)
    rows.sort(key=lambda r: r["jd_ut"])
    return {"year": year, "zodiac": zodiac, "ayanamsa": ayanamsa if zodiac == "sidereal" else None, "ingresses": rows,
            "note": "Moments are exact Sun-ingress times for the chosen zodiac; a sidereal list year can contain the Makara Sankranti of January and the Dhanu Sankranti of December."}


def ingress_chart(year: int, ingress: str, lat: float, lng: float, tz: Optional[str], zodiac: str, ayanamsa: str,
                  house_system: str) -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    key = ingress.strip().lower()
    if key in INGRESS_TARGET:
        s = INGRESS_TARGET[key] // 30
    elif key in [x.lower() for x in A.SIGNS]:
        s = [x.lower() for x in A.SIGNS].index(key)
    else:
        raise MundaneError("ingress must be aries, cancer, libra, capricorn (the four cardinal ingresses) or any sign name")
    jd = solar_ingress_jd(year, s, zodiac, ayanamsa)
    chart = cast_chart(jd, lat, lng, zodiac, ayanamsa, house_system, tz, label=f"Sun ingress into {A.SIGNS[s]} {year} ({zodiac})")
    pre = lunation_near(jd, new=True, before=True, zodiac=zodiac, ayanamsa=ayanamsa)
    chart["preceding_lunation"] = pre
    chart["quarter_note"] = ("The four cardinal ingresses (Sun at 0° Aries, Cancer, Libra, Capricorn) are traditionally read for the three months "
                             "that follow; the Aries ingress is the 'master' chart for the year. Cast for a capital city, since the Ascendant "
                             "and houses depend on the place.")
    if zodiac == "sidereal":
        chart["quarter_note"] = ("Sidereal Sankranti chart. In Jyotisha the Mesha Sankranti chart is read for the (solar) year; "
                                 "see get_nava_nayaka for the weekday-lord system built on it.")
    return chart


# ---------------------------------------------------------------------------------------------
# lunations and eclipses
# ---------------------------------------------------------------------------------------------
def _elong(jd: float) -> float:
    return A.wrap180(A.tropical("Moon", jd)[0] - A.tropical("Sun", jd)[0])


def lunations_between(a: float, b: float, kind: str = "both") -> list[tuple[float, str]]:
    """(jd, 'new'|'full') for lunations in [a, b]."""
    out: list[tuple[float, str]] = []
    if kind in ("both", "new"):
        out += [(t, "new") for t in A.scan_crossings(_elong, a, b, 0.5, max_abs=90.0)]
    if kind in ("both", "full"):
        out += [(t, "full") for t in A.scan_crossings(_full_g, a, b, 0.5, max_abs=90.0)]
    out.sort()
    return out


def _full_g(jd: float) -> float:
    """Signed distance of the elongation from 180 in -180..180 (continuous through the full moon)."""
    return A.wrap180(A.norm360(A.tropical("Moon", jd)[0] - A.tropical("Sun", jd)[0]) - 180.0)


def lunation_near(jd: float, new: bool, before: bool, zodiac: str, ayanamsa: str) -> dict[str, Any]:
    if before:
        a, b = jd - 31.0, jd
    else:
        a, b = jd, jd + 31.0
    found = [t for t, k in lunations_between(a, b, "new" if new else "full")]
    if not found:
        return {}
    t = found[-1] if before else found[0]
    return {"type": "new moon" if new else "full moon", **stamp(t), "sun": point("Sun", t, zodiac, ayanamsa), "moon": point("Moon", t, zodiac, ayanamsa)}


_FL = swe.FLG_SWIEPH


def _solar_kind(flag: int) -> str:
    if flag & 32:
        return "hybrid (annular-total)"
    if flag & 4:
        return "total"
    if flag & 8:
        return "annular"
    return "partial"


def _lunar_kind(flag: int) -> str:
    if flag & 4:
        return "total"
    if flag & 16:
        return "partial"
    return "penumbral"


SAROS_DAYS = 6585.3211


def _saros_neighbour(jd: float, solar: bool, direction: int) -> Optional[float]:
    """Maximum of the eclipse one Saros (6585.32 d) before/after, if it exists."""
    target = jd + direction * SAROS_DAYS
    try:
        with A._LOCK:
            if solar:
                _, tret = swe.sol_eclipse_when_glob(target - 15.0, _FL, 0, False)
            else:
                _, tret = swe.lun_eclipse_when(target - 15.0, _FL, 0, False)
        return tret[0] if abs(tret[0] - target) < 3.0 else None
    except Exception:
        return None


def eclipses_between(a: float, b: float, zodiac: str, ayanamsa: str, tz: Optional[str] = None,
                     lat: Optional[float] = None, lng: Optional[float] = None, kind: str = "both") -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for solar in (True, False):
        if (solar and kind == "lunar") or (not solar and kind == "solar"):
            continue
        t = a
        for _ in range(400):
            with A._LOCK:
                if solar:
                    flag, tret = swe.sol_eclipse_when_glob(t, _FL, 0, False)
                else:
                    flag, tret = swe.lun_eclipse_when(t, _FL, 0, False)
            mx = tret[0]
            if mx > b:
                break
            ktype = _solar_kind(flag) if solar else _lunar_kind(flag)
            row: dict[str, Any] = {
                "body": "solar eclipse" if solar else "lunar eclipse", "type": ktype, **stamp(mx, tz),
                "sun": point("Sun", mx, zodiac, ayanamsa), "moon": point("Moon", mx, zodiac, ayanamsa),
                "node_axis": {"rahu": point("Rahu", mx, zodiac, ayanamsa)["position"], "ketu": point("Ketu", mx, zodiac, ayanamsa)["position"]},
            }
            if solar:
                row["global_begin_utc"] = A.jd_to_dt(tret[2]).isoformat() if tret[2] else None
                row["global_end_utc"] = A.jd_to_dt(tret[3]).isoformat() if tret[3] else None
            else:
                row["umbral_partial_begin_utc"] = A.jd_to_dt(tret[2]).isoformat() if tret[2] else None
                row["umbral_partial_end_utc"] = A.jd_to_dt(tret[3]).isoformat() if tret[3] else None
                row["totality_begin_utc"] = A.jd_to_dt(tret[4]).isoformat() if tret[4] else None
                row["totality_end_utc"] = A.jd_to_dt(tret[5]).isoformat() if tret[5] else None
            prev, nxt = _saros_neighbour(mx, solar, -1), _saros_neighbour(mx, solar, 1)
            row["same_saros_previous"] = A.jd_to_dt(prev).date().isoformat() if prev else None
            row["same_saros_next"] = A.jd_to_dt(nxt).date().isoformat() if nxt else None
            if lat is not None and lng is not None:
                row["at_location"] = _local_eclipse(mx, solar, lat, lng, tz)
            rows.append(row)
            t = mx + 20.0
    rows.sort(key=lambda r: r["jd_ut"])
    return rows


def _local_eclipse(mx: float, solar: bool, lat: float, lng: float, tz: Optional[str]) -> dict[str, Any]:
    geopos = (lng, lat, 0.0)
    try:
        with A._LOCK:
            if solar:
                flag, tret, attr = swe.sol_eclipse_when_loc(mx - 2.0, geopos, _FL, False)
            else:
                flag, tret, attr = swe.lun_eclipse_when_loc(mx - 2.0, geopos, _FL, False)
    except Exception as exc:  # pragma: no cover - ephemeris edge
        return {"visible": False, "error": str(exc)}
    if abs(tret[0] - mx) > 1.0 or not (flag & 128):
        return {"visible": False, "note": "not visible at this location"}
    out: dict[str, Any] = {"visible": True, "maximum": stamp(tret[0], tz)}
    if solar:
        begin, end = tret[1], tret[4]
        out.update({"magnitude": round(attr[0], 4), "obscuration_pct": round(attr[2] * 100, 2),
                    "sun_altitude_at_max_deg": round(attr[5], 2)})
        if begin and end:
            hours = (end - begin) * 24.0
            out["first_contact"], out["last_contact"] = stamp(begin, tz), stamp(end, tz)
            out["duration_hours"] = round(hours, 2)
            out["traditional_effect_duration"] = {
                "rule": "Solar eclipse: the effects are said to last as many YEARS as the eclipse lasted in equinoctial hours (Ptolemy, Tetrabiblos II; repeated by Lilly and later mundane authors).",
                "years": round(hours, 1)}
    else:
        out.update({"umbral_magnitude": round(attr[0], 4), "penumbral_magnitude": round(attr[1], 4),
                    "moon_altitude_deg": round(attr[5], 2)})
        begin, end = tret[2], tret[3]  # partial begin/end (0 if penumbral only)
        if not begin or not end:
            begin, end = tret[6], tret[7]
        if begin and end:
            hours = (end - begin) * 24.0
            out["duration_hours"] = round(hours, 2)
            out["traditional_effect_duration"] = {
                "rule": "Lunar eclipse: the effects are said to last as many MONTHS as the eclipse lasted in equinoctial hours (same tradition).",
                "months": round(hours, 1)}
    return out


# ---------------------------------------------------------------------------------------------
# slow-planet aspects, ingresses, stations
# ---------------------------------------------------------------------------------------------
def aspect_events(pa: str, pb: str, kinds: list[str], a: float, b: float, zodiac: str, ayanamsa: str,
                  tz: Optional[str] = None, limit: int = 60) -> list[dict[str, Any]]:
    pa, pb = A.check_planet(pa), A.check_planet(pb)
    if pa == pb:
        raise MundaneError("choose two different planets")
    for k in kinds:
        if k not in A.ASPECTS:
            raise MundaneError(f"aspect must be one of {', '.join(A.ASPECTS)}")
    step = A.pair_step(pa, pb)
    rows: list[dict[str, Any]] = []
    for k in kinds:
        ang = A.ASPECTS[k]
        targets = [ang] if ang in (0.0, 180.0) else [ang, -ang]
        for tg in targets:
            g = lambda j, tg=tg: A.wrap180(A.tropical(pb, j)[0] - A.tropical(pa, j)[0] - tg)
            for t in A.scan_crossings(g, a, b, step):
                rows.append({"aspect": k, **stamp(t, tz), pa: point(pa, t, zodiac, ayanamsa), pb: point(pb, t, zodiac, ayanamsa),
                             "jd": t})
    rows.sort(key=lambda r: r["jd"])
    for r in rows:
        r.pop("jd")
    # label passes of the same aspect within ~14 months as one multi-pass cluster
    last_by_kind: dict[str, tuple[float, int]] = {}
    for r in rows:
        jd = r["jd_ut"]
        prev = last_by_kind.get(r["aspect"])
        n = prev[1] + 1 if prev and jd - prev[0] < 430 else 1
        last_by_kind[r["aspect"]] = (jd, n)
        r["pass_in_cluster"] = n
    return rows[:limit]


def sign_ingresses(planet: str, a: float, b: float, zodiac: str, ayanamsa: str, tz: Optional[str], limit: int = 80) -> list[dict[str, Any]]:
    p = A.check_planet(planet)
    if p == "Moon":
        raise MundaneError("Moon sign changes happen every ~2.3 days; use get_planet_positions for the Moon")
    step = 1.0 if p in ("Sun", "Mercury", "Venus", "Mars") else 5.0
    rows: list[dict[str, Any]] = []
    t = a
    cur = A.sign_index(A.lon(p, t, zodiac, ayanamsa))
    while t < b and len(rows) < limit:
        t2 = min(t + step, b)
        nxt = A.sign_index(A.lon(p, t2, zodiac, ayanamsa))
        if nxt != cur:
            # find boundary of the sign being crossed (forward crossing enters `nxt` at its start, retrograde at its end)
            fwd = (nxt - cur) % 12 == 1
            boundary = (nxt if fwd else cur) * 30.0
            g = lambda j, bd=boundary: A.wrap180(A.lon(p, j, zodiac, ayanamsa) - bd)
            tj = A.bisect(g, t, t2)
            rows.append({"planet": p, "enters": A.SIGNS[nxt], "from": A.SIGNS[cur], "direction": "direct" if fwd else "retrograde",
                         **stamp(tj, tz), "position": point(p, tj, zodiac, ayanamsa)["position"]})
            cur = nxt
        t = t2
    return rows


def stations(planet: str, a: float, b: float, zodiac: str, ayanamsa: str, tz: Optional[str]) -> list[dict[str, Any]]:
    p = A.check_planet(planet)
    if p in ("Sun", "Moon", "Rahu", "Ketu"):
        raise MundaneError("stations exist for Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune and Pluto")
    step = 2.0 if p in ("Mercury", "Venus", "Mars") else 5.0
    out = []
    for t in A.scan_crossings(lambda j: A.speed(p, j), a, b, step, max_abs=1e9):
        retro_after = A.speed(p, t + 1.0) < 0
        out.append({"planet": p, "station": "stationary retrograde" if retro_after else "stationary direct", **stamp(t, tz),
                    "position": point(p, t, zodiac, ayanamsa)["position"]})
    return out


# ---------------------------------------------------------------------------------------------
# great conjunctions, cycle state, Barbault
# ---------------------------------------------------------------------------------------------
def great_conjunctions(y0: int, y1: int, zodiac: str, ayanamsa: str, tz: Optional[str]) -> dict[str, Any]:
    zodiac, ayanamsa = A.check_zodiac(zodiac, ayanamsa)
    if y1 < y0 or (y1 - y0) > 1500:
        raise MundaneError("give start_year <= end_year, at most 1500 years apart")
    a = A.when_to_jd(f"{y0}-01-01", "UTC")
    b = A.when_to_jd(f"{y1}-12-31", "UTC")
    g = lambda j: A.wrap180(A.tropical("Saturn", j)[0] - A.tropical("Jupiter", j)[0])
    times = A.scan_crossings(g, a, b, 6.0)
    # cluster triple conjunctions (retrograde repeats within ~2 years)
    clusters: list[list[float]] = []
    for t in times:
        if clusters and t - clusters[-1][-1] < 730:
            clusters[-1].append(t)
        else:
            clusters.append([t])
    rows = []
    prev_el = None
    for c in clusters:
        main = c[0]
        x = A.lon("Jupiter", main, zodiac, ayanamsa)
        s = A.sign_index(x)
        el = A.element_of(s)
        row = {"first_exact": stamp(main, tz), "exact_passes": [A.jd_to_dt(t).date().isoformat() for t in c],
               "triple_conjunction": len(c) >= 3, "position": A.describe_lon(x, zodiac),
               "element": el, "mode": A.mode_of(s), "separation_from_previous_years": None}
        if rows:
            row["separation_from_previous_years"] = round((main - rows[-1]["_jd"]) / 365.25, 2)
        row["element_change_from_previous"] = bool(prev_el and el != prev_el)
        row["_jd"] = main
        prev_el = el
        rows.append(row)
    for r in rows:
        r.pop("_jd")
    return {"zodiac": zodiac, "ayanamsa": ayanamsa if zodiac == "sidereal" else None, "conjunctions": rows,
            "note": ("Tropical elements are the traditional frame for 'great mutations' (the shift of the conjunction series from one triplicity "
                     "to the next). Jupiter-Saturn conjunctions can first enter a new element and later return to the old one for a few cycles, "
                     "so the flag marks every change, not only the final shift. " + SYNODIC_NOTE)}


PAIRS = [("Jupiter", "Saturn"), ("Jupiter", "Uranus"), ("Jupiter", "Neptune"), ("Jupiter", "Pluto"), ("Saturn", "Uranus"),
         ("Saturn", "Neptune"), ("Saturn", "Pluto"), ("Uranus", "Neptune"), ("Uranus", "Pluto"), ("Neptune", "Pluto")]


def mean_synodic_years(fast: str, slow: str) -> float:
    return 1.0 / (1.0 / A.PERIOD_YEARS[fast] - 1.0 / A.PERIOD_YEARS[slow])


def _nearest_conj(fast: str, slow: str, jd: float, direction: int) -> Optional[float]:
    step = 15.0 if "Jupiter" in (fast, slow) or "Saturn" in (fast, slow) else 30.0
    horizon = 1.35 * mean_synodic_years(fast, slow) * 365.25
    g = lambda j: A.wrap180(A.tropical(slow, j)[0] - A.tropical(fast, j)[0])
    if direction > 0:
        found = A.scan_crossings(g, jd + 0.5, jd + horizon, step)
        return found[0] if found else None
    found = A.scan_crossings(g, jd - horizon, jd - 0.5, step)
    return found[-1] if found else None


def cycle_state(jd: float, zodiac: str, ayanamsa: str, tz: Optional[str], pairs: Optional[list[list[str]]] = None) -> dict[str, Any]:
    use = [tuple(p) for p in pairs] if pairs else PAIRS
    rows = []
    for fast, slow in use:
        fast, slow = A.check_planet(fast), A.check_planet(slow)
        if fast not in A.SLOW or slow not in A.SLOW or A.PERIOD_YEARS[fast] > A.PERIOD_YEARS[slow]:
            fast, slow = sorted([fast, slow], key=lambda p: A.PERIOD_YEARS.get(p, 0))
        prev, nxt = _nearest_conj(fast, slow, jd, -1), _nearest_conj(fast, slow, jd, 1)
        angle = A.norm360(A.tropical(fast, jd)[0] - A.tropical(slow, jd)[0])  # fast planet ahead of slow by `angle`
        row = {"pair": f"{fast}-{slow}", "mean_synodic_years": round(mean_synodic_years(fast, slow), 2),
               "angle_fast_ahead_of_slow_deg": round(angle, 2), "phase": phase_name(angle).replace("Moon", "phase"),
               "cycle_fraction": round(angle / 360.0, 3)}
        if prev:
            row["last_conjunction"] = {**stamp(prev, tz), "position": point(fast, prev, zodiac, ayanamsa)["position"]}
        if nxt:
            row["next_conjunction"] = {**stamp(nxt, tz), "position": point(fast, nxt, zodiac, ayanamsa)["position"]}
        rows.append(row)
    return {"as_of": stamp(jd, tz), "cycles": rows,
            "note": "Phase names reuse the lunar-phase eight-fold split of the cycle (0° = conjunction). " + SYNODIC_NOTE}


def barbault_at(jd: float) -> dict[str, Any]:
    lons = {p: A.tropical(p, jd)[0] for p in A.SLOW}
    pair_vals = {f"{a}-{b}": round(A.sep(lons[a], lons[b]), 2) for a, b in PAIRS}
    return {"index": round(sum(pair_vals.values()), 1), "pairs": pair_vals}


def barbault_series(a: float, b: float, step_days: float, tz: Optional[str]) -> dict[str, Any]:
    if step_days < 5:
        raise MundaneError("step_days must be at least 5")
    n = int((b - a) / step_days) + 1
    if n > 6000:
        raise MundaneError("too many samples; widen step_days")
    vals = [(a + i * step_days, barbault_at(a + i * step_days)["index"]) for i in range(n)]
    lo = min(vals, key=lambda v: v[1])
    hi = max(vals, key=lambda v: v[1])
    # local minima and maxima of the sampled curve
    ext = []
    for i in range(1, len(vals) - 1):
        y0, y1, y2 = vals[i - 1][1], vals[i][1], vals[i + 1][1]
        if y1 < y0 and y1 <= y2:
            ext.append(("trough", vals[i]))
        elif y1 > y0 and y1 >= y2:
            ext.append(("peak", vals[i]))
    return {"definition": "Barbault cyclical index: the sum of the ten pairwise angular separations (each 0-180°) among Jupiter, Saturn, Uranus, Neptune and Pluto; range 0-1800.",
            "samples": [{"date": A.jd_to_dt(t).date().isoformat(), "index": v} for t, v in vals] if n <= 400 else "omitted (more than 400 samples); see extrema",
            "lowest": {"date": A.jd_to_dt(lo[0]).date().isoformat(), "index": lo[1]},
            "highest": {"date": A.jd_to_dt(hi[0]).date().isoformat(), "index": hi[1]},
            "turning_points": [{"kind": k, "date": A.jd_to_dt(t).date().isoformat(), "index": v} for k, (t, v) in ext][:60],
            "caveat": "The index is a descriptive curve, not a validated predictor. Barbault linked its low points to crises after the fact; sampled turning points are approximate to the step size."}
