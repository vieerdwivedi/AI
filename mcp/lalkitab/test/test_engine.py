"""Engine behaviour: placements, dignity, debts, masnui, sleeping, cycle, and chart casting with the real Swiss Ephemeris."""
from datetime import date

import pytest

import lk_data as D
import lk_engine as E


# ---------------------------------------------------------------- placements
def test_normalize_accepts_hindi_and_case():
    pl = E.normalize_placements({"surya": 1, "CHANDRA": "4", "Guru": 9})
    assert pl == {"Sun": 1, "Moon": 4, "Jupiter": 9}


@pytest.mark.parametrize("bad", [{}, None, {"Pluto": 1}, {"Sun": 0}, {"Sun": 13}, {"Sun": "x"}, {"Sun": 1, "surya": 2}])
def test_normalize_rejects_bad_input(bad):
    with pytest.raises(E.LalKitabError):
        E.normalize_placements(bad)


def test_houses_view_and_text():
    pl = {"Sun": 1, "Mercury": 1, "Moon": 4}
    v = E.houses_view(pl)
    assert v[1] == ["Sun", "Mercury"] and v[4] == ["Moon"] and v[2] == []
    assert E.teva_text(pl).startswith("H1: Sun,Mercury | H2: -")


# ---------------------------------------------------------------- dignity
def test_sun_in_house_1_is_strong():
    d = E.dignity("Sun", 1)
    assert {"pakka_ghar", "exalted"} <= set(d["tags"]) and d["tone"] == "strong"


def test_saturn_in_1_is_weak_and_enemy_house():
    d = E.dignity("Saturn", 1)
    assert "debilitated" in d["tags"] and "enemy_house" in d["tags"] and d["tone"] == "weak"


def test_moon_in_4_is_pakka_and_own():
    d = E.dignity("Moon", 4)
    assert {"pakka_ghar", "own_house"} <= set(d["tags"]) and d["tone"] == "strong"


def test_rahu_in_12_reports_source_conflict():
    d = E.dignity("Rahu", 12)
    assert "pakka_ghar" in d["tags"] and "debilitated" in d["tags"] and d["tone"].startswith("mixed (sources conflict")


def test_mars_in_4_debilitated():
    assert E.dignity("Mars", 4)["tone"] == "weak"


def test_dignity_covers_every_planet_house_pair():
    for p in D.PLANETS:
        for h in range(1, 13):
            d = E.dignity(p, h)
            assert d["tone"] and d["house_owners"] and d["sign_in_teva"] == D.HOUSE_SIGN[h]


def test_relation_one_sided():
    assert E.relation("Mercury", "Moon") == "enemy" and E.relation("Moon", "Mercury") == "friend"
    assert E.relation("Sun", "Sun") == "self"


# ---------------------------------------------------------------- teva type
def test_teva_types():
    assert E.teva_type({"Sun": 2})["type"] == "nabalig"
    assert E.teva_type({"Saturn": 1, "Rahu": 4, "Ketu": 10})["type"].startswith("minor")
    assert E.teva_type({"Sun": 1})["type"] == "ordinary"


# ---------------------------------------------------------------- debts
def ids(res):
    return {d["id"] for d in res["debts_pattern_found"]}


def test_rin_matches():
    assert ids(E.check_rin({"Ketu": 4})) == {"matru"}
    assert ids(E.check_rin({"Venus": 2, "Mercury": 5})) >= {"pitru"}
    assert ids(E.check_rin({"Sun": 12, "Mars": 12})) == {"ajanma", "zalim"}
    assert ids(E.check_rin({"Moon": 6})) == {"behen", "daivi"}
    assert ids(E.check_rin({"Sun": 7})) == {"stri"}
    assert ids(E.check_rin({"Saturn": 5})) == {"swa"}


def test_rin_clear_chart():
    r = E.check_rin({"Sun": 1, "Moon": 4, "Jupiter": 3})
    assert r["debts_pattern_found"] == [] and len(r["no_pattern"]) == 9


def test_rin_match_reports_which_planets():
    r = E.check_rin({"Venus": 2, "Rahu": 9, "Mercury": 1})
    pit = next(d for d in r["debts_pattern_found"] if d["id"] == "pitru")
    assert {(m["planet"], m["house"]) for m in pit["matched"]} == {("Venus", 2), ("Rahu", 9)}


# ---------------------------------------------------------------- masnui / co-tenants
def test_masnui_pair():
    r = E.find_masnui({"Jupiter": 1, "Sun": 1, "Moon": 5})
    assert len(r["masnui"]) == 1 and r["masnui"][0]["makes"] == "Masnui Moon" and r["masnui"][0]["house"] == 1


def test_masnui_requires_same_house():
    assert E.find_masnui({"Jupiter": 1, "Sun": 2})["masnui"] == []


def test_co_tenants_relations():
    ct = E.co_tenants({"Sun": 3, "Venus": 3})
    assert ct[0]["relations"][0]["a_to_b"] == "enemy" and ct[0]["relations"][0]["b_to_a"] == "enemy"


# ---------------------------------------------------------------- sleeping
def test_jupiter_4_with_10_empty_is_asleep():
    s = E.sleeping({"Jupiter": 4})
    j = next(p for p in s["planets"] if p["planet"] == "Jupiter")
    assert j["asleep"] and "16" in j["wakes_by"]


def test_jupiter_4_with_10_occupied_is_awake():
    s = E.sleeping({"Jupiter": 4, "Sun": 10})
    assert not next(p for p in s["planets"] if p["planet"] == "Jupiter")["asleep"]


def test_second_house_completely_asleep():
    s = E.sleeping({"Moon": 2})
    assert s["planets"][0]["asleep"] and s["planets"][0].get("completely_asleep")


def test_undocumented_house_is_unevaluated_not_guessed():
    s = E.sleeping({"Sun": 12})
    assert s["planets"] == [] and s["unevaluated"][0]["house"] == 12


def test_empty_house_awakening_planet_and_documented_aspect():
    s = E.sleeping({"Sun": 1})
    h7 = next(h for h in s["empty_houses"] if h["house"] == 7)
    assert h7["awakening_planet"] == "Venus" and h7["aspected_by_documented_rows"] and not h7["sleeping_candidate"]
    h2 = next(h for h in s["empty_houses"] if h["house"] == 2)
    assert h2["awakening_planet"] == "Moon" and h2["sleeping_candidate"]


# ---------------------------------------------------------------- cycle
@pytest.mark.parametrize("age,planet,frm,to", [(1, "Saturn", 1, 6), (6, "Saturn", 1, 6), (7, "Rahu", 7, 12), (13, "Ketu", 13, 15), (16, "Jupiter", 16, 21),
                                              (22, "Sun", 22, 23), (24, "Moon", 24, 24), (25, "Venus", 25, 27), (28, "Mars", 28, 33), (34, "Mercury", 34, 35),
                                              (36, "Saturn", 36, 41), (71, "Saturn", 71, 76), (105, "Mercury", 104, 105)])
def test_cycle_slots(age, planet, frm, to):
    s = E.cycle_slot(age)
    assert (s["planet"], s["age_from"], s["age_to"]) == (planet, frm, to)


def test_cycle_covers_every_age_exactly_once():
    seen = {}
    for a in range(1, 106):
        s = E.cycle_slot(a)
        seen.setdefault((s["cycle_number"], s["planet"]), []).append(a)
    assert len(seen) == 27
    assert all(v == list(range(v[0], v[0] + len(v))) for v in seen.values())


def test_cycle_rejects_zero():
    with pytest.raises(E.LalKitabError):
        E.cycle_slot(0)


def test_running_age_counts_first_year_as_one():
    b = date(1990, 5, 15)
    assert E.running_age(b, date(1990, 5, 15)) == 1
    assert E.running_age(b, date(2026, 5, 14)) == 36 and E.running_age(b, date(2026, 5, 15)) == 37
    with pytest.raises(E.LalKitabError):
        E.running_age(b, date(1990, 1, 1))


# ---------------------------------------------------------------- remedies / analyze
def test_remedy_overview_flags_weak_planets_only():
    r = E.remedy_overview({"Saturn": 1, "Sun": 1})
    assert [x["planet"] for x in r["planets_to_consider"]] == ["Saturn"]
    assert r["planets_to_consider"][0]["themes"] and "never" in r["disclaimer"].lower()


def test_analyze_shape():
    a = E.analyze({"Sun": 1, "Mercury": 1, "Ketu": 4, "Saturn": 4}, age=26)
    for k in ("teva", "planets", "debts", "masnui", "sleeping", "cycle", "remedies", "limits", "teva_type", "co_tenants"):
        assert k in a
    assert a["cycle"]["current"]["planet"] == "Venus"
    assert {d["id"] for d in a["debts"]["debts_pattern_found"]} == {"matru", "rishtedar"}  # Ketu 4; Mercury 1
    assert a["masnui"]["masnui"][0]["makes"].startswith("Masnui Mars")


# ---------------------------------------------------------------- casting (real ephemeris)
MUMBAI = dict(latitude=19.076, longitude=72.8777)


def test_cast_sun_position_known_date():
    c = E.cast_teva("2000-01-01T12:00", timezone="Asia/Kolkata", **MUMBAI)
    assert c["planets"]["Sun"]["sign"] == "Sagittarius"
    assert abs(c["planets"]["Sun"]["longitude"] - 256.28) < 0.1          # 06:30 UT, Lahiri
    assert abs(c["ayanamsa_value"] - 23.857) < 0.01
    assert c["ascendant"]["sign"] == "Pisces"


def test_cast_houses_consistent_and_nodes_opposite():
    c = E.cast_teva("1990-05-15T10:30", timezone="Asia/Kolkata", **MUMBAI)
    asc = D.SIGNS.index(c["ascendant"]["sign"])
    for p, info in c["planets"].items():
        assert info["house"] == (D.SIGNS.index(info["sign"]) - asc) % 12 + 1 and 1 <= info["house"] <= 12
        assert c["placements"][p] == info["house"]
    assert (c["placements"]["Ketu"] - c["placements"]["Rahu"]) % 12 == 6
    assert abs((c["planets"]["Ketu"]["longitude"] - c["planets"]["Rahu"]["longitude"]) % 360 - 180) < 1e-3
    assert c["planets"]["Rahu"]["retrograde"] and c["planets"]["Ketu"]["retrograde"]


def test_cast_timezone_name_equals_fixed_offset():
    a = E.cast_teva("1990-05-15T10:30", timezone="Asia/Kolkata", **MUMBAI)
    b = E.cast_teva("1990-05-15T10:30", utc_offset_hours=5.5, **MUMBAI)
    assert a["placements"] == b["placements"] and a["utc"] == b["utc"] == "1990-05-15T05:00:00"


def test_cast_ascendant_moves_through_the_day():
    signs = {E.cast_teva("1990-05-15T%02d:00" % h, utc_offset_hours=5.5, **MUMBAI)["ascendant"]["sign"] for h in range(0, 24, 2)}
    assert len(signs) == 12


def test_cast_options_and_errors():
    t = E.cast_teva("1990-05-15T10:30", utc_offset_hours=5.5, node="true", ayanamsa="RAMAN", **MUMBAI)
    assert t["node"] == "true" and t["ayanamsa"] == "RAMAN"
    for kw in (dict(timezone="Mars/Olympus"), dict(), dict(timezone="Asia/Kolkata", utc_offset_hours=5.5), dict(utc_offset_hours=5.5, node="x"),
               dict(utc_offset_hours=5.5, ayanamsa="NOPE")):
        with pytest.raises(E.LalKitabError):
            E.cast_teva("1990-05-15T10:30", **MUMBAI, **kw)
    with pytest.raises(E.LalKitabError):
        E.cast_teva("not-a-date", utc_offset_hours=5.5, **MUMBAI)
    with pytest.raises(E.LalKitabError):
        E.cast_teva("1990-05-15T10:30", 95.0, 10.0, utc_offset_hours=0)


def test_cast_southern_hemisphere_and_far_east():
    c = E.cast_teva("1985-11-03T22:15", -33.8688, 151.2093, timezone="Australia/Sydney")
    assert all(1 <= h <= 12 for h in c["placements"].values())
