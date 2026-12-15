"""Vedic rules and founding charts checked against published almanac data."""
import pytest

import md_astro as A
import md_charts as C
import md_vedic as V

HYD = (17.385, 78.4867, "Asia/Kolkata")


def test_samvatsara_names():
    names = {2022: "Shubhakrit", 2023: "Shobhakrit", 2024: "Krodhi", 2025: "Vishvavasu", 2026: "Parabhava", 2027: "Plavanga"}
    for y, n in names.items():
        assert V.samvatsara_for(y)["samvatsara"] == n
    assert len(set(V.SAMVATSARAS)) == 60 and V.samvatsara_for(1987 + 60)["samvatsara"] == "Prabhava"


@pytest.mark.parametrize("year,date", [(2023, "2023-03-22"), (2024, "2024-04-09"), (2025, "2025-03-30"), (2026, "2026-03-19")])
def test_ugadi_dates(year, date):
    assert V.ugadi(year, *HYD)["ugadi_sunrise"]["date_local"] == date


def test_ugadi_2026_kshaya():
    assert V.ugadi(2026, *HYD)["pratipada_is_kshaya_at_sunrise"] is True


def test_nava_nayaka_2023_and_2025():
    r23 = V.nava_nayaka(2023, *HYD)["roles"]
    assert (r23["raja"]["lord"], r23["mantri"]["lord"]) == ("Mercury", "Venus")
    r25 = V.nava_nayaka(2025, *HYD)["roles"]
    expected = {"raja": "Sun", "mantri": "Moon", "arghadhipati": "Sun", "meghadhipati": "Sun", "sasyadhipati": "Mercury",
                "dhanyadhipati": "Mars", "rasadhipati": "Venus", "nirasadhipati": "Mercury"}
    for k, v in expected.items():
        assert r25[k]["lord"] == v, k
    assert V.nava_nayaka(2025, *HYD)["offices_where_conventions_differ"]  # senadhipati/mantri depend on sunrise convention


def test_nava_nayaka_tally_sums_to_nine():
    r = V.nava_nayaka(2026, *HYD)
    assert sum(r["portfolio_count"].values()) == 9 and r["samvatsara"] == "Parabhava"


def test_ardra_entry_june():
    r = V.sun_nakshatra_entry(2026, "Ardra", "Asia/Kolkata")
    assert r["local"][:7] == "2026-06" and r["sun_sidereal_longitude"] == pytest.approx(66.6667, abs=1e-3)
    assert V.sun_nakshatra_entry(2026, "arudra", "UTC")["nakshatra"] == "Ardra"
    with pytest.raises(A.MundaneError):
        V.sun_nakshatra_entry(2026, "Nope", "UTC")


def test_kurma_complete_and_disjoint():
    allnk = [n for k in V.KURMA for n in k["nakshatras"]]
    assert sorted(allnk) == sorted(A.NAKSHATRAS) and len(V.KURMA) == 9
    assert V.kurma_for_nakshatra("Rohini")["direction"] == "Center"
    assert V.kurma_for_nakshatra("Ashlesha")["direction"] == "South-east"
    assert V.kurma_chakra(planet="Saturn", when="2026-12-15")["kurma_division"]["direction"] == "North"


def test_graha_yuddha_window():
    rows = V.graha_yuddha(A.when_to_jd("2026-01-01"), A.when_to_jd("2026-03-01"), "sidereal", "LAHIRI", None)
    assert rows
    for r in rows:
        assert r["more_northern_in_latitude"] in r["planets"]
        assert r["war_window_utc"][0] < r["exact_conjunction"]["utc"] < r["war_window_utc"][1]


def test_world_charts_known_facts():
    c = C.world_chart("india_independence", None, None, None, None, "sidereal", "LAHIRI", "whole_sign")
    assert c["ascendant"]["sign"] == "Taurus" and c["planets"]["Moon"]["sign"] == "Cancer" and c["planets"]["Moon"]["nakshatra"] == "Pushya"
    assert all(v["reliability"] for v in C.WORLD_CHARTS.values())
    assert "chart_source" in c


def test_us_pluto_return():
    r = C.planetary_returns("usa_sibly", None, None, None, None, "Pluto", "2020-01-01", "2026-12-12", "tropical", "LAHIRI", None)["returns"]
    assert [x["utc"][:4] for x in r] == ["2022", "2022", "2022"] and r[0]["age_years"] == pytest.approx(245.6, abs=0.2)


def test_transits_and_custom_chart():
    t = C.transits_to_chart("usa_sibly", None, None, None, None, "2026-12-12", "tropical", "LAHIRI", "placidus", None, 1.0, "UTC")
    assert all(c["orb_deg"] <= 1.0 for c in t["contacts"])
    t2 = C.transits_to_chart(None, "1947-08-15T00:00", "5.5", 28.61, 77.21, "2026-12-12", "sidereal", "LAHIRI", "whole_sign", ["Saturn"], 3.0, "UTC")
    assert set(t2["transiting_planet_in_natal_house"]) == {"Saturn"}
    with pytest.raises(A.MundaneError):
        C.resolve("atlantis", None, None, None, None)
    with pytest.raises(A.MundaneError):
        C.resolve(None, None, None, None, None)
