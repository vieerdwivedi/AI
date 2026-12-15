"""Astronomy checks against well-known published values."""
import pytest

import md_astro as A
import md_events as E


def jd(s, tz="UTC"):
    return A.when_to_jd(s, tz)


def test_march_equinox_2026():
    t = E.solar_ingress_jd(2026, 0, "tropical", "LAHIRI")
    assert A.jd_to_dt(t).strftime("%Y-%m-%d %H") == "2026-03-20 14"  # 14:46 UTC


def test_mesha_sankranti_2026_ist():
    t = E.solar_ingress_jd(2026, 0, "sidereal", "LAHIRI")
    loc = A.jd_to_dt(t, A.get_tz("Asia/Kolkata"))
    assert (loc.month, loc.day) == (4, 14)


def test_all_ingresses_ordered_and_in_year():
    rows = E.list_solar_ingresses(2026, "tropical", "LAHIRI", None)["ingresses"]
    jds = [r["jd_ut"] for r in rows]
    assert jds == sorted(jds) and len(rows) == 12
    assert all(r["utc"].startswith("2026") for r in rows)
    ev = {r["event"]: r["utc"][:10] for r in rows if "event" in r}
    assert ev["March equinox"] == "2026-03-20" and ev["June solstice"] == "2026-06-21" and ev["September equinox"] == "2026-09-23"
    sid = E.list_solar_ingresses(2026, "sidereal", "LAHIRI", "Asia/Kolkata")["ingresses"]
    assert all(r["local"].startswith("2026") for r in sid) and len({r["sign"] for r in sid}) == 12


def test_great_conjunctions_known_dates():
    rows = E.great_conjunctions(1980, 2045, "tropical", "LAHIRI", None)["conjunctions"]
    dates = {r["first_exact"]["utc"][:10]: r for r in rows}
    assert "2000-05-28" in dates and dates["2000-05-28"]["position"]["sign"] == "Taurus"
    assert "2020-12-21" in dates and dates["2020-12-21"]["position"]["sign"] == "Aquarius"
    assert dates["2020-12-21"]["element"] == "Air" and dates["2000-05-28"]["element"] == "Earth"
    assert dates["2020-12-21"]["element_change_from_previous"] is True
    assert rows[0]["triple_conjunction"] is True  # 1980-81 Libra


def test_eclipses_2026():
    rows = E.eclipses_between(jd("2026-01-01"), jd("2027-01-01"), "tropical", "LAHIRI")
    got = [(r["body"], r["type"], r["utc"][:10]) for r in rows]
    assert ("solar eclipse", "annular", "2026-02-17") in got
    assert ("lunar eclipse", "total", "2026-03-03") in got
    assert ("solar eclipse", "total", "2026-08-12") in got
    assert ("lunar eclipse", "partial", "2026-08-28") in got
    assert rows[0]["same_saros_previous"] == "2008-02-07"


def test_eclipse_local_duration_rule():
    rows = E.eclipses_between(jd("2026-08-01"), jd("2026-08-20"), "tropical", "LAHIRI", "Europe/Madrid", 40.4, -3.7, "solar")
    loc = rows[0]["at_location"]
    assert loc["visible"] and 1.0 < loc["duration_hours"] < 3.5
    assert loc["traditional_effect_duration"]["years"] == pytest.approx(loc["duration_hours"], abs=0.1)
    assert rows[0]["local"].startswith("2026-08-12")  # timestamp not overwritten


def test_saturn_neptune_conjunction_2026():
    r = E.aspect_events("Saturn", "Neptune", ["conjunction"], jd("2025-01-01"), jd("2027-01-01"), "tropical", "LAHIRI")
    assert len(r) == 1 and r[0]["utc"][:10] == "2026-02-20" and r[0]["Saturn"]["sign"] == "Aries"


def test_pluto_saturn_ingress_and_stations():
    ing = E.sign_ingresses("Saturn", jd("2026-01-01"), jd("2026-12-31"), "tropical", "LAHIRI", None)
    assert ing and ing[0]["enters"] == "Aries" and ing[0]["utc"][:7] == "2026-02"
    st = E.stations("Saturn", jd("2026-01-01"), jd("2026-12-31"), "tropical", "LAHIRI", None)
    assert [s["station"] for s in st] == ["stationary retrograde", "stationary direct"]


def test_lunations_count_and_eclipse_new_moon():
    n = E.lunations_between(jd("2026-01-01"), jd("2027-01-01"))
    news = [t for t, k in n if k == "new"]
    fulls = [t for t, k in n if k == "full"]
    assert 12 <= len(news) <= 13 and 12 <= len(fulls) <= 13
    assert any(abs(t - jd("2026-02-17T12:01")) < 0.1 for t in news)


def test_cycle_state_pairs():
    r = E.cycle_state(jd("2026-12-15"), "tropical", "LAHIRI", None, [["Jupiter", "Saturn"], ["Neptune", "Pluto"]])["cycles"]
    js = r[0]
    assert js["last_conjunction"]["utc"][:10] == "2020-12-21" and js["next_conjunction"]["utc"][:10] == "2040-10-31"
    np_ = r[1]
    assert np_["last_conjunction"]["utc"][:4] in ("1891", "1892") and np_["next_conjunction"]["utc"][:2] == "23"


def test_synodic_periods():
    assert E.mean_synodic_years("Jupiter", "Saturn") == pytest.approx(19.86, abs=0.02)
    assert E.mean_synodic_years("Saturn", "Pluto") == pytest.approx(33.4, abs=0.2)


def test_barbault_bounds():
    for d in ("1900-01-01", "1982-01-01", "2026-12-15"):
        v = E.barbault_at(jd(d))["index"]
        assert 0 <= v <= 1800
    series = E.barbault_series(jd("2000-01-01"), jd("2030-01-01"), 30, None)
    assert series["lowest"]["index"] < series["highest"]["index"]


def test_chart_houses_and_balance():
    c = E.cast_chart(jd("2026-03-20T14:46"), 28.61, 77.21, "tropical", "LAHIRI", "placidus", "Asia/Kolkata")
    assert len(c["houses"]) == 12 and sum(c["element_balance"].values()) == 10
    assert all(1 <= p["house"] <= 12 for p in c["planets"].values())
    assert c["planets"]["Sun"]["position"].startswith("0°00'")


def test_polar_house_fallback():
    c = E.cast_chart(jd("2026-06-21T12:00"), 78.2, 15.6, "tropical", "LAHIRI", "placidus", "UTC")
    assert len(c["houses"]) == 12


def test_bad_inputs():
    with pytest.raises(A.MundaneError):
        A.check_planet("Chiron")
    with pytest.raises(A.MundaneError):
        A.get_tz("Mars/Olympus")
    with pytest.raises(A.MundaneError):
        A.parse_when("not a date")
    with pytest.raises(A.MundaneError):
        E.window("2026-01-01", "2025-01-01", "UTC", 1, 5)
    with pytest.raises(A.MundaneError):
        E.sign_ingresses("Moon", 2461000, 2461100, "tropical", "LAHIRI", None)
