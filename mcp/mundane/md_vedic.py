"""Vedic (Jyotisha Samhita) mundane tools: Samvatsara, Ugadi, Nava Nayaka, Sun-nakshatra entries, Kurma Chakra, Graha Yuddha.

Sources for the rules are listed in md_knowledge.SOURCES. Where authorities or almanacs differ, the result says so.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any, Optional

import swisseph as swe

import md_astro as A
import md_events as E
from md_astro import MundaneError

SAMVATSARAS = [
    "Prabhava", "Vibhava", "Shukla", "Pramoduta", "Prajotpatti", "Angirasa", "Shrimukha", "Bhava", "Yuva", "Dhatri",
    "Ishvara", "Bahudhanya", "Pramathi", "Vikrama", "Vrisha", "Chitrabhanu", "Subhanu", "Tarana", "Parthiva", "Vyaya",
    "Sarvajit", "Sarvadhari", "Virodhi", "Vikriti", "Khara", "Nandana", "Vijaya", "Jaya", "Manmatha", "Durmukhi",
    "Hevilambi", "Vilambi", "Vikari", "Sharvari", "Plava", "Shubhakrit", "Shobhakrit", "Krodhi", "Vishvavasu", "Parabhava",
    "Plavanga", "Kilaka", "Saumya", "Sadharana", "Virodhikrit", "Paridhavi", "Pramadicha", "Ananda", "Rakshasa", "Nala",
    "Pingala", "Kalayukta", "Siddharthi", "Raudra", "Durmati", "Dundubhi", "Rudhirodgari", "Raktakshi", "Krodhana", "Akshaya",
]

NAYAKA_RULES = [
    # key, label, meaning, how the weekday is fixed
    ("raja", "Raja (king)", "overall rulership of the year", "weekday of Chaitra Shukla Pratipada (Ugadi) at sunrise"),
    ("mantri", "Mantri (minister)", "administration, government machinery", "weekday of the Sun's entry into Mesha (Aries)"),
    ("senadhipati", "Senadhipati (commander)", "armed forces, law and order, defence", "weekday of the Sun's entry into Simha (Leo)"),
    ("arghadhipati", "Arghadhipati (water/price lord)", "water, prices of commodities", "weekday of the Sun's entry into Mithuna (Gemini)"),
    ("meghadhipati", "Meghadhipati (cloud lord)", "rainfall, monsoon", "weekday of the Sun's entry into Ardra nakshatra"),
    ("sasyadhipati", "Sasyadhipati (crop lord)", "summer (kharif) crops, agriculture", "weekday of the Sun's entry into Karka (Cancer)"),
    ("rasadhipati", "Rasadhipati (juices/liquids lord)", "beverages, liquids, defence stores per some almanacs", "weekday of the Sun's entry into Tula (Libra)"),
    ("dhanyadhipati", "Dhanyadhipati (grain lord)", "winter (rabi) crops, cereals", "weekday of the Sun's entry into Dhanu (Sagittarius)"),
    ("nirasadhipati", "Nirasadhipati (dry-goods lord)", "dry goods; disease and karma per some almanacs", "weekday of the Sun's entry into Makara (Capricorn)"),
]
_SIGN_OF = {"mantri": 0, "senadhipati": 4, "arghadhipati": 2, "sasyadhipati": 3, "rasadhipati": 6, "dhanyadhipati": 8, "nirasadhipati": 9}


# ---------------------------------------------------------------------------------------------
def sunrise_jd(jd_after: float, lat: float, lng: float) -> float:
    """First sunrise (upper limb, standard refraction) after jd_after."""
    with A._LOCK:
        res, tret = swe.rise_trans(jd_after, swe.SUN, swe.CALC_RISE, (lng, lat, 0.0), 1013.25, 15.0, swe.FLG_SWIEPH)
    if res != 0:
        raise MundaneError("no sunrise found (polar latitude?)")
    return tret[0]


def tithi_at(jd: float) -> int:
    return int(A.norm360(A.tropical("Moon", jd)[0] - A.tropical("Sun", jd)[0]) // 12.0) + 1


def samvatsara_for(year: int) -> dict[str, Any]:
    """Jovian-cycle (60-year) name of the lunar year that begins at Ugadi/Chaitra Shukla Pratipada of Gregorian `year`.
    Southern (Telugu/Kannada/Tamil-Panchanga) convention: 2022 = Shubhakrit, 2023 = Shobhakrit, 2024 = Krodhi, 2025 = Vishvavasu, 2026 = Parabhava."""
    i = (year - 1987) % 60
    return {"year_begins_in": year, "samvatsara": SAMVATSARAS[i], "number_in_cycle": i + 1, "cycle_length_years": 60,
            "convention": "Southern/Chandramana almanacs (Ugadi new year). Northern almanacs and the astronomical 'Brihaspati' reckoning can differ by a name or two; check your local panchanga."}


def ugadi(year: int, lat: float, lng: float, tz: str, ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    ayanamsa = A.check_zodiac("sidereal", ayanamsa)[1]
    zone = A.get_tz(tz)
    mesha = E.solar_ingress_jd(year, 0, "sidereal", ayanamsa)
    nm = [t for t, k in E.lunations_between(mesha - 32.0, mesha, "new")]
    if not nm:
        raise MundaneError("could not locate the new moon before Mesha Sankranti")
    new_moon = nm[-1]
    sr = sunrise_jd(new_moon, lat, lng)
    t_sr = tithi_at(sr)
    kshaya = t_sr >= 2  # Pratipada began after one sunrise and ended before the next: it touches no sunrise
    if kshaya:
        # festival day = the day on which Pratipada occurs: the sunrise just before the new moon
        sr = sunrise_jd(new_moon - 1.0, lat, lng)
    local = A.jd_to_dt(sr, zone)
    return {"year": year, "chaitra_new_moon": {**E.stamp(new_moon, tz)},
            "pratipada_is_kshaya_at_sunrise": kshaya,
            "ugadi_sunrise": {**E.stamp(sr, tz), "date_local": local.date().isoformat(), "tithi_at_sunrise": tithi_at(sr)},
            "mesha_sankranti": E.stamp(mesha, tz),
            "rule": "Chaitra Shukla Pratipada = the first sunrise after the new moon that precedes the Sun's sidereal Mesha entry (amanta reckoning). "
                    "If Pratipada begins after sunrise, the next day (when it is present at sunrise) is taken; if it ends before the next sunrise (kshaya), the day it occurs is taken."}


def _weekday_lord(jd: float, zone, lat: Optional[float] = None, lng: Optional[float] = None) -> dict[str, Any]:
    i = A.weekday_index_utc(jd, zone)
    out: dict[str, Any] = {"weekday": A.WEEKDAY_NAMES[i], "lord": A.WEEKDAY_LORDS[i]}
    if lat is not None and lng is not None:
        s1 = sunrise_jd(jd - 1.0, lat, lng)
        d = A.jd_to_dt(s1, zone).date()
        if s1 > jd:  # ingress before sunrise: the Vedic day is still the previous one
            d = d - timedelta(days=1)
        j = d.isoweekday() % 7
        out["lord_if_day_starts_at_sunrise"] = A.WEEKDAY_LORDS[j]
        out["conventions_differ"] = j != i
    return out


def sun_nakshatra_entry(year: int, nakshatra: str, tz: Optional[str], ayanamsa: str = "LAHIRI", lat: Optional[float] = None, lng: Optional[float] = None) -> dict[str, Any]:
    ayanamsa = A.check_zodiac("sidereal", ayanamsa)[1]
    names = [n.lower() for n in A.NAKSHATRAS]
    key = nakshatra.strip().lower().replace("_", " ")
    alias = {"arudra": "ardra", "aridra": "ardra", "krithika": "krittika", "mrigasira": "mrigashira", "mrigasheera": "mrigashira",
             "poorva phalguni": "purva phalguni", "uttara": "uttara phalguni"}
    key = alias.get(key, key)
    if key not in names:
        raise MundaneError(f"Unknown nakshatra '{nakshatra}'. Use one of: {', '.join(A.NAKSHATRAS)}")
    idx = names.index(key)
    target = idx * A.NAK_SPAN
    j0 = A.when_to_jd(f"{year}-01-01", "UTC")
    cur = A.lon("Sun", j0, "sidereal", ayanamsa)
    guess = j0 + A.norm360(target - cur) / 0.9856
    jd = A.find_sun_longitude(target, guess, "sidereal", ayanamsa)
    zone = A.get_tz(tz)
    return {"nakshatra": A.NAKSHATRAS[idx], "sun_sidereal_longitude": round(target, 4), **E.stamp(jd, tz),
            "weekday_lord": _weekday_lord(jd, zone, lat, lng), "ayanamsa": ayanamsa}


def nava_nayaka(year: int, lat: float, lng: float, tz: str, ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    ayanamsa = A.check_zodiac("sidereal", ayanamsa)[1]
    zone = A.get_tz(tz)
    ug = ugadi(year, lat, lng, tz, ayanamsa)
    sr_jd = ug["ugadi_sunrise"]["jd_ut"]
    roles: dict[str, Any] = {}
    roles["raja"] = {"basis": NAYAKA_RULES[0][3], "when": ug["ugadi_sunrise"], **_weekday_lord(sr_jd, zone)}
    for key, label, meaning, basis in NAYAKA_RULES[1:]:
        if key == "meghadhipati":
            ev = sun_nakshatra_entry(year, "Ardra", tz, ayanamsa, lat, lng)
            roles[key] = {"basis": basis, "when": {k: ev[k] for k in ("utc", "local", "jd_ut") if k in ev}, **ev["weekday_lord"]}
            continue
        s = _SIGN_OF[key]
        # Makara Sankranti of this Samvatsara falls in January of the following Gregorian year
        yr = year + 1 if s == 9 else year
        jd = E.solar_ingress_jd(yr, s, "sidereal", ayanamsa)
        roles[key] = {"basis": basis, "when": E.stamp(jd, tz), **_weekday_lord(jd, zone, lat, lng)}
    for key, label, meaning, _ in NAYAKA_RULES:
        roles[key]["role"], roles[key]["domain"] = label, meaning
    lords = [roles[k]["lord"] for k, *_ in NAYAKA_RULES]
    tally = {p: lords.count(p) for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")}
    mal = sum(tally[p] for p in ("Sun", "Mars", "Saturn"))
    ben = sum(tally[p] for p in ("Moon", "Jupiter", "Venus"))
    return {
        "year": year, **samvatsara_for(year), "ayanamsa": ayanamsa, "weekday_basis": "primary 'lord' = civil weekday at the local moment of each Sun ingress; each ingress office also shows 'lord_if_day_starts_at_sunrise' and flags where the two conventions differ",
        "offices_where_conventions_differ": [k for k, v in roles.items() if v.get("conventions_differ")],
        "roles": roles, "portfolio_count": tally,
        "rule_of_thumb": {"natural_malefics_Sun_Mars_Saturn": mal, "natural_benefics_Moon_Jupiter_Venus": ben, "mercury": tally["Mercury"],
                          "reading": ("Almanac tradition treats five or more of the nine offices held by Sun, Mars and Saturn as a harsh year, and benefic "
                                      "majorities as a gentle one. This is a traditional heuristic, not a tested forecast.")},
        "caveats": ["Almanacs differ: some fix the weekday by sunrise rather than the moment of ingress, some use other ayanamsas or Surya Siddhanta "
                    "(Vakya/Drik) calculations, and southern and northern calendars name some offices differently. Published almanacs for the same "
                    "year can therefore disagree on one or two offices; for any single almanac, use its own tables.",
                    "Raja and Mantri are the best-attested offices; the lists of nine (and the longer lists of 32 office-bearers) vary by region."],
        "ugadi": ug,
    }


# ---------------------------------------------------------------------------------------------
# Kurma Chakra (Brihat Samhita ch. 14; Atharvaveda-Parisishta 56)
# ---------------------------------------------------------------------------------------------
KURMA = [
    {"direction": "Center", "nakshatras": ["Krittika", "Rohini", "Mrigashira"], "headline": "Madhyadesha / Panchala (the middle country)",
     "regions_named_in_text": ["Panchala", "Hastinapura (Gajahvaya)", "Kashi", "Kuru"]},
    {"direction": "East", "nakshatras": ["Ardra", "Punarvasu", "Pushya"], "headline": "Magadha and the eastern countries", "regions_named_in_text": ["Magadha"]},
    {"direction": "South-east", "nakshatras": ["Ashlesha", "Magha", "Purva Phalguni"], "headline": "Kalinga and the south-eastern countries",
     "regions_named_in_text": ["Kosala", "Kalinga", "Vanga", "Vidarbha", "Vatsa", "Andhra", "Chedi"]},
    {"direction": "South", "nakshatras": ["Uttara Phalguni", "Hasta", "Chitra"], "headline": "Avanti and the southern countries",
     "regions_named_in_text": ["Lanka", "Malaya mountains", "Mahendra mountains"]},
    {"direction": "South-west", "nakshatras": ["Swati", "Vishakha", "Anuradha"], "headline": "Anarta and the south-western countries",
     "regions_named_in_text": ["Pahlava", "Kamboja", "Sindhu", "Sauvira", "Yavana", "Anarta"]},
    {"direction": "West", "nakshatras": ["Jyeshtha", "Mula", "Purva Ashadha"], "headline": "the western countries", "regions_named_in_text": []},
    {"direction": "North-west", "nakshatras": ["Uttara Ashadha", "Shravana", "Dhanishta"], "headline": "Madra and the north-western countries",
     "regions_named_in_text": ["Madra"]},
    {"direction": "North", "nakshatras": ["Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada"], "headline": "the northern countries", "regions_named_in_text": []},
    {"direction": "North-east", "nakshatras": ["Revati", "Ashwini", "Bharani"], "headline": "Kaunindas and the north-eastern countries",
     "regions_named_in_text": ["Kaunindas"]},
]


def kurma_for_nakshatra(name: str) -> dict[str, Any]:
    key = name.strip().lower().replace("_", " ")
    for k in KURMA:
        if key in [n.lower() for n in k["nakshatras"]]:
            return k
    raise MundaneError(f"Unknown nakshatra '{name}'")


def kurma_chakra(nakshatra: Optional[str] = None, planet: Optional[str] = None, when: Optional[str] = None, tz: str = "UTC",
                 ayanamsa: str = "LAHIRI") -> dict[str, Any]:
    if nakshatra is None and planet is None:
        return {"nine_divisions": KURMA, "figure": "Bharatavarsha is pictured as a tortoise (kurma); the 27 nakshatras, beginning with Krittika, are given to nine directions three at a time.",
                "traditional_use": ("When an eclipse, a planetary war, a comet or a strongly malefic planet afflicts a nakshatra, the region of that nakshatra's triad is said to suffer: "
                                    "in the text, kings of that division are threatened."),
                "coverage_note": "The region lists here are only the ones I could confirm from the Brihat Samhita translation; the full catalogues in the text are much longer and the identification of ancient place names is debated.",
                "sources": ["Brihat Samhita ch. 14 (Kurma Vibhaga)", "Atharvaveda-Parisishta 56 (Kurmavibhaga), the older source of the nine-triad scheme"]}
    if planet:
        p = A.check_planet(planet)
        jd = A.when_to_jd(when, tz) if when else A.dt_to_jd(A.parse_when(None, "UTC"))
        x = A.lon(p, jd, "sidereal", ayanamsa)
        nk = A.NAKSHATRAS[int(x // A.NAK_SPAN)]
        return {"planet": p, "time": E.stamp(jd, tz), "sidereal_position": A.describe_lon(x, "sidereal"), "kurma_division": kurma_for_nakshatra(nk),
                "reading_note": "Traditional frame only: a planet's nakshatra is mapped to a division of the tortoise; no empirical validation exists."}
    return {"nakshatra": nakshatra, "kurma_division": kurma_for_nakshatra(nakshatra)}


# ---------------------------------------------------------------------------------------------
# Graha Yuddha (planetary war), Brihat Samhita ch. 17
# ---------------------------------------------------------------------------------------------
YUDDHA_PLANETS = ["Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def graha_yuddha(a: float, b: float, zodiac: str, ayanamsa: str, tz: Optional[str], limit: int = 40) -> list[dict[str, Any]]:
    rows = []
    for i, pa in enumerate(YUDDHA_PLANETS):
        for pb in YUDDHA_PLANETS[i + 1:]:
            for ev in E.aspect_events(pa, pb, ["conjunction"], a - 30, b + 30, zodiac, ayanamsa, tz, limit=200):
                t = ev["jd_ut"]
                if not (a <= t <= b):
                    continue
                dl = lambda j: abs(A.wrap180(A.tropical(pb, j)[0] - A.tropical(pa, j)[0])) - 1.0
                t0 = _edge(dl, t, -1)
                t1 = _edge(dl, t, +1)
                la, lb = A.tropical(pa, t)[2], A.tropical(pb, t)[2]
                northern = pa if la > lb else pb
                rows.append({"planets": [pa, pb], "exact_conjunction": {k: ev[k] for k in ev if k in ("utc", "local", "jd_ut")},
                             "war_window_utc": [A.jd_to_dt(t0).isoformat(), A.jd_to_dt(t1).isoformat()],
                             "longitude_gap_never_exceeds_deg": 1.0,
                             "latitude_difference_deg": round(abs(la - lb), 3), "more_northern_in_latitude": northern,
                             "position": ev[pa]["position"]})
    rows.sort(key=lambda r: r["exact_conjunction"]["jd_ut"])
    return rows[:limit]


def _edge(f, t, direction: int) -> float:
    """Where f (|dlon| - 1 degree) turns positive when walking from t in `direction` (days)."""
    step = 0.5 * direction
    lo = t
    hi = t + step
    for _ in range(400):
        if f(hi) > 0:
            return A.bisect(f, min(lo, hi), max(lo, hi)) if True else hi
        lo, hi = hi, hi + step
    return hi
