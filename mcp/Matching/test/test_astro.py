"""Input model + ephemeris tests."""

from datetime import datetime, timezone

import pytest
import swisseph as swe
from pydantic import ValidationError

import mt_astro as A
import mt_core as C

BIRTH = dict(date_of_birth="1990-05-15", time_of_birth="10:30", latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata")


def test_parse_sign_and_nakshatra():
    assert A.parse_sign("Karka") == 3 and A.parse_sign("  scorpio ") == 7 and A.parse_sign(0) == 0 and A.parse_sign("11") == 11
    assert A.parse_nakshatra("Mrigasira") == 5 and A.parse_nakshatra("moola") == 19 and A.parse_nakshatra("Purva Bhadrapada") == 25
    assert A.parse_nakshatra(27) == 27 and A.parse_nakshatra("Thiruvonam") == 22
    for bad in ("Foo", 28, 0):
        with pytest.raises(C.MatchingError):
            A.parse_nakshatra(bad)
    for bad in ("Foo", 12, -1):
        with pytest.raises(C.MatchingError):
            A.parse_sign(bad)


def test_every_nakshatra_name_resolves():
    import mt_data as D
    for i, n in enumerate(D.NAKSHATRAS, 1):
        assert A.parse_nakshatra(n) == i


def test_person_validation():
    with pytest.raises(ValidationError):
        A.PersonInput()  # no source
    with pytest.raises(ValidationError):
        A.PersonInput(moon_longitude=10, moon_nakshatra="Rohini", moon_pada=1)  # two sources
    with pytest.raises(ValidationError):
        A.PersonInput(date_of_birth="1990-05-15")  # incomplete birth
    with pytest.raises(ValidationError):
        A.PersonInput(**{**BIRTH, "timezone": "Mars/Base"})
    with pytest.raises(ValidationError):
        A.PersonInput(moon_longitude=10, moon_pada=2)  # pada only goes with a nakshatra
    with pytest.raises(ValidationError):
        A.PersonInput(**BIRTH, manual_lagna="Aries", manual_planets={"Mars": "Leo"})
    with pytest.raises(ValidationError):
        A.PersonInput(moon_nakshatra="Rohini", moon_pada=1, manual_lagna="Aries")  # half a manual chart
    with pytest.raises(ValidationError):
        A.PersonInput(**{**BIRTH, "ayanamsa": "NOPE"})
    with pytest.raises(ValidationError):
        A.PersonInput(**{**BIRTH, "extra_field": 1})
    with pytest.raises(ValidationError):
        A.PersonInput(**{k: v for k, v in BIRTH.items() if k != "timezone"})  # no tz at all


def test_nakshatra_input_resolution():
    r = A.resolve_person(A.PersonInput(moon_nakshatra="Rohini"))  # Rohini sits wholly in Taurus
    assert r.moon.rasi == 1 and r.moon.pada == 1 and r.notes
    with pytest.raises(C.MatchingError):
        A.resolve_person(A.PersonInput(moon_nakshatra="Krittika"))  # spans Aries and Taurus
    r = A.resolve_person(A.PersonInput(moon_nakshatra="Krittika", moon_sign="Taurus"))
    assert r.moon.rasi == 1 and r.moon.pada == 2
    r = A.resolve_person(A.PersonInput(moon_nakshatra="Krittika", moon_pada=1))
    assert r.moon.rasi == 0
    with pytest.raises(C.MatchingError):
        A.resolve_person(A.PersonInput(moon_nakshatra="Krittika", moon_pada=1, moon_sign="Taurus"))
    with pytest.raises(C.MatchingError):
        A.resolve_person(A.PersonInput(moon_nakshatra="Rohini", moon_sign="Leo"))


def test_moon_longitude_input():
    r = A.resolve_person(A.PersonInput(moon_longitude=269.9))
    assert (r.moon.nak, r.moon.pada, r.moon.rasi) == (21, 1, 8)
    assert r.chart is None


def test_timezone_handling():
    a = A.PersonInput(**BIRTH)
    assert a.utc_datetime() == datetime(1990, 5, 15, 5, 0, tzinfo=timezone.utc)
    b = A.PersonInput(**{k: v for k, v in BIRTH.items() if k != "timezone"}, timezone_offset_hours=5.5)
    assert b.utc_datetime() == a.utc_datetime()
    ny = A.PersonInput(date_of_birth="2000-07-01", time_of_birth="12:00", latitude=40.7, longitude=-74.0, timezone="America/New_York")
    assert ny.utc_datetime().hour == 16  # EDT, UTC-4
    ny2 = A.PersonInput(date_of_birth="2000-01-01", time_of_birth="12:00", latitude=40.7, longitude=-74.0, timezone="America/New_York")
    assert ny2.utc_datetime().hour == 17  # EST, UTC-5


def test_new_moon_conjunction():
    """New moon 2000-01-06 18:14 UT: Moon and Sun share a longitude (independent astronomical fact)."""
    pos = A.sidereal_positions(A.julian_day_ut(datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)))
    diff = (pos["Moon"][0] - pos["Sun"][0] + 180) % 360 - 180
    assert abs(diff) < 1.0


def test_full_moon_opposition():
    """Full moon 2000-01-21 04:40 UT."""
    pos = A.sidereal_positions(A.julian_day_ut(datetime(2000, 1, 21, 4, 40, tzinfo=timezone.utc)))
    diff = (pos["Moon"][0] - pos["Sun"][0]) % 360
    assert abs(diff - 180) < 1.0


def test_j2000_moon_matches_tropical_reference():
    jd = 2451545.0
    pos = A.sidereal_positions(jd, "LAHIRI")
    swe.set_sid_mode(swe.SIDM_LAHIRI, 0, 0)
    ayan = swe.get_ayanamsa_ut(jd)
    assert abs(ayan - 23.857) < 0.01                      # Lahiri ayanamsa at J2000
    assert abs((pos["Moon"][0] + ayan) % 360 - 223.32) < 0.05  # published tropical Moon at J2000.0 is about 223.32


def test_sun_enters_sidereal_aries_mid_april():
    pos = A.sidereal_positions(A.julian_day_ut(datetime(2024, 4, 14, 12, 0, tzinfo=timezone.utc)))
    assert pos["Sun"][0] < 1.5 or pos["Sun"][0] > 359  # Mesha sankranti 2024-04-13/14


def test_nodes_opposite():
    pos = A.sidereal_positions(A.julian_day_ut(datetime(1995, 3, 3, 3, 3, tzinfo=timezone.utc)))
    assert abs((pos["Rahu"][0] - pos["Ketu"][0]) % 360 - 180) < 1e-6
    t = A.sidereal_positions(A.julian_day_ut(datetime(1995, 3, 3, 3, 3, tzinfo=timezone.utc)), node="true")
    assert abs(t["Rahu"][0] - pos["Rahu"][0]) < 2.0


def test_ayanamsa_changes_longitude():
    jd = A.julian_day_ut(datetime(1990, 5, 15, 5, 0, tzinfo=timezone.utc))
    lah = A.sidereal_positions(jd, "LAHIRI")["Moon"][0]
    raman = A.sidereal_positions(jd, "RAMAN")["Moon"][0]
    assert 0.5 < abs(lah - raman) < 2.0  # Raman is about 1.4 degrees behind Lahiri


def test_ascendant_moves_about_15_degrees_per_hour():
    jd = A.julian_day_ut(datetime(1990, 5, 15, 5, 0, tzinfo=timezone.utc))
    a0 = A.sidereal_ascendant(jd, 19.076, 72.8777)
    a1 = A.sidereal_ascendant(jd + 1 / 24, 19.076, 72.8777)
    assert 8 < (a1 - a0) % 360 < 30


def test_chart_from_birth_consistent():
    r = A.resolve_person(A.PersonInput(**BIRTH))
    ch = r.chart
    assert ch is not None and ch.planets["Moon"] == r.moon.rasi
    assert (ch.planets["Rahu"] + 6) % 12 == ch.planets["Ketu"]
    assert set(A.CHART_PLANETS) <= set(ch.planets)
    assert r.moon.lon is not None and 0 <= ch.lagna < 12
    assert r.summary["utc"] == "1990-05-15 05:00:00"


def test_manual_chart():
    p = A.PersonInput(moon_nakshatra="Ashwini", moon_pada=1, manual_lagna="Leo", manual_planets={"Mars": "Libra", "Venus": "Taurus", "Jupiter": "Pisces", "Rahu": "Gemini"})
    r = A.resolve_person(p)
    assert r.chart.lagna == 4 and r.chart.planets["Moon"] == 0 and r.chart.planets["Ketu"] == 8
    with pytest.raises(C.MatchingError):
        A.resolve_person(A.PersonInput(moon_nakshatra="Ashwini", moon_pada=1, manual_lagna="Leo", manual_planets={"Moon": "Leo"}))
    with pytest.raises(C.MatchingError):
        A.resolve_person(A.PersonInput(moon_nakshatra="Ashwini", moon_pada=1, manual_lagna="Leo", manual_planets={"Pluto": "Leo"}))


def test_ephemeris_reported():
    assert A.ephemeris_in_use() in ("moshier (built-in)", "swiss ephemeris files")
