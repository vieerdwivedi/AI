import asyncio
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import vastu_ayadi as A  # noqa: E402
import vastu_chart as CH  # noqa: E402
import vastu_data as D  # noqa: E402
import vastu_engine as E  # noqa: E402
import vastu_geometry as G  # noqa: E402
import vastu_knowledge as K  # noqa: E402
import vastu_panchang as P  # noqa: E402
from vastu_geometry import VastuError  # noqa: E402

MUMBAI = dict(tz="Asia/Kolkata", lat=19.076, lon=72.8777)
STATE = {"name": "Asha", "date": "1990-05-15", "time": "10:30", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}


@pytest.fixture(scope="module")
def chart():
    return CH.build_chart(CH.ChartState(**STATE))


def manual(**over):
    base = {"Lagna": 10.0, "Sun": 100.0, "Moon": 200.0, "Mars": 40.0, "Mercury": 110.0, "Jupiter": 300.0, "Venus": 70.0, "Saturn": 250.0, "Rahu": 160.0}
    base.update(over)
    return CH.build_chart(CH.ChartState(manual_longitudes=base))


# ----------------------------------------------------------------------------------------------------- data integrity
def test_32_padas_and_valence():
    assert len(D.PADA_ORDER) == 32
    assert all(len(D.PADAS[s]) == 8 for s in D.PADA_SIDES)
    aus = [p for s in D.PADA_SIDES for p in D.PADAS[s] if p[2] == "A"]
    assert len(aus) == 8  # Mukhya Bhallata Soma | Jayanta Indra | Grihakshata | Pushpadanta Varuna


def test_zones_cover_two_padas_each_and_tile_ring():
    seen = []
    for z in D.ZONES16:
        ps = G.zone_padas(z)
        assert len(ps) == 2
        seen += [p["label"] for p in ps]
    assert len(seen) == 32 and len(set(seen)) == 32


def test_dikpala_planet_and_sign_dirs():
    assert D.PLANET_DIR["Sun"] == "E" and D.PLANET_DIR["Jupiter"] == "NE" and D.PLANET_DIR["Rahu"] == "SW" and D.PLANET_DIR["Moon"] == "NW"
    assert D.SIGN_DIR[0] == "E" and D.SIGN_DIR[1] == "S" and D.SIGN_DIR[2] == "W" and D.SIGN_DIR[3] == "N"
    assert set(D.NAK_TIER) == set(D.NAKSHATRAS) and len(D.NAKSHATRAS) == 27


def test_rooms_reference_valid_zones():
    valid = set(D.DIRS8) | {"CENTER"}
    for name, r in K.ROOMS.items():
        for k in ("ideal", "acceptable", "avoid"):
            assert set(r[k]) <= valid, (name, k)
        assert not set(r["ideal"]) & set(r["avoid"]), name


# ----------------------------------------------------------------------------------------------------- geometry
@pytest.mark.parametrize("bearing,label", [(5, "N5"), (80, "E4"), (175, "S4"), (265, "W4"), (40, "N8"), (45, "E1"), (330, "N2"), (359.9, "N4"), (0, "N5")])
def test_bearing_to_pada(bearing, label):
    assert G.pada_at_bearing(bearing)["label"] == label


def test_check_entrance_inputs():
    assert G.check_entrance(side="E", pada_number=3)["devata"] == "Jayanta"
    assert G.check_entrance(side="S", door_offset=40, frontage=60)["label"] == "S6"
    assert G.check_entrance(side="north", pada_number=4)["valence"] == "auspicious"
    with pytest.raises(VastuError):
        G.check_entrance()
    with pytest.raises(VastuError):
        G.check_entrance(side="E", pada_number=9)
    with pytest.raises(VastuError):
        G.check_entrance(side="E", door_offset=70, frontage=60)


def test_direction_aliases():
    assert G.norm_dir("north-east") == "NE" and G.norm_dir("Agneya") == "SE" and G.norm_zone("centre") == "CENTER" and G.norm_zone("nne") == "NNE"
    with pytest.raises(VastuError):
        G.norm_dir("up")


def test_good_alternatives_listed():
    r = G.check_entrance(side="W", pada_number=2)
    assert r["valence"] == "inauspicious" and any("Varuna" in x for x in r["good_alternatives_on_side"])


# ----------------------------------------------------------------------------------------------------- ayadi
def test_ayadi_formulas_hand_computed():
    r = A.ayadi(40, 30, 10, "feet")
    assert (r["aya"]["value"], r["vyaya"]["value"], r["rksha"]["value"], r["yoni"]["value"], r["vara"]["value"], r["tithi"]["value"]) == (8, 10, 23, 2, 6, 30)
    assert r["aya_exceeds_vyaya"] is False and r["verdict"]["core_checks_pass"] is False
    assert r["vara"]["weekday"] == "Friday"


def test_ayadi_passing_example():
    r = A.ayadi(30, 21, unit="feet")  # aya=240%12=0->12 ; vyaya=189%10=9 ; yoni=63%8=7 Gaja
    assert r["aya"]["value"] == 12 and r["vyaya"]["value"] == 9 and r["yoni"]["name"] == "Gaja"
    assert r["verdict"]["core_checks_pass"] is True


def test_ayadi_units_and_validation():
    assert A.to_basis(3, "hasta", "as_given") == 3
    assert A.to_basis(30, "feet", "hasta") == 20
    with pytest.raises(VastuError):
        A.to_basis(-1, "feet", "as_given")
    with pytest.raises(VastuError):
        A.to_basis(5, "furlong", "as_given")


def test_tara_between():
    t = A.tara_between(0, 1)
    assert t["tara_number"] == 2 and t["quality"] == "good"
    assert A.tara_between(0, 2)["quality"] == "bad"  # count 3 = Vipat
    assert A.tara_between(5, 5)["tara"] == "Janma"


def test_suggest_dimensions_all_pass_criteria():
    res = A.suggest_dimensions(40, 30, tolerance=3)
    assert res["count_found"] > 0
    for o in res["options"]:
        r = A.ayadi(o["length"], o["breadth"], unit="feet")
        assert r["verdict"]["core_checks_pass"]


# ----------------------------------------------------------------------------------------------------- chart
def test_chart_sanity(chart):
    assert D.SIGNS[CH.sign_of(chart.lon["Lagna"])] == "Cancer"
    assert D.SIGNS[CH.sign_of(chart.lon["Moon"])] == "Sagittarius"
    n, pada = CH.nakshatra_of(chart.lon["Moon"])
    assert D.NAKSHATRAS[n] == "Uttara Ashadha" and pada == 1
    assert abs((chart.lon["Rahu"] - chart.lon["Ketu"]) % 360 - 180) < 1e-6


def test_manual_longitudes_and_validation():
    ch = manual()
    assert ch.has_lagna and ch.source == "manual"
    with pytest.raises(ValueError):
        CH.ChartState(manual_longitudes={"Sun": 1})
    with pytest.raises(ValueError):
        CH.ChartState(date="1990-01-01")
    with pytest.raises(ValueError):
        CH.ChartState(date="1990-01-01", time="10:00", latitude=95, longitude=0, timezone="UTC")


def test_no_lagna_falls_back_to_moon():
    ch = manual()
    ch.lon.pop("Lagna")
    ch.has_lagna = False
    res = E.direction_scores(ch, "home")
    assert "Chandra lagna" in res["house_reference"]


# ----------------------------------------------------------------------------------------------------- panchang / muhurta
def test_known_festival_dates():
    r = P.check_moment("2026-03-19", "09:00", MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"])["panchang"]
    assert (r["lunar_month"], r["paksha"], r["tithi"]) == ("Chaitra", "Shukla", "Pratipada")  # Ugadi 2026
    r = P.check_moment("2026-11-08", "18:00", MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"])["panchang"]
    assert (r["lunar_month"], r["tithi"]) == ("Ashwin", "Amavasya")  # Diwali 2026
    r = P.check_moment("2026-01-23", "09:30", MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"])["panchang"]
    assert (r["lunar_month"], r["paksha"], r["tithi"], r["weekday"]) == ("Magha", "Shukla", "Panchami", "Friday")  # Basant Panchami 2026


def test_rahu_kala_inside_is_blocker():
    local = CH.parse_local("2026-12-14", "10:00")  # Monday: 2nd segment
    ctx = P.DayContext(local, MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"])
    inside = ctx.rahu_kala[0].replace(tzinfo=None)
    ev = P.evaluate(ctx, inside, "griha_pravesha")
    assert any("Rahu Kala" in b for b in ev["blockers"])


def test_adhika_flag_and_month_tiers():
    assert P._tier("Magha", "entry") == "preferred" and P._tier("Ashadha", "entry") == "avoid" and P._tier("Chaitra", "foundation") == "disputed"


def test_verdict_has_owner_factors(chart):
    ev = P.check_moment("2027-02-10", "09:30", MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"], "griha_pravesha", chart)
    factors = {c["factor"] for c in ev["checks"]}
    assert any(f.startswith("Tara Bala") for f in factors) and any(f.startswith("Chandra Bala") for f in factors)
    assert ev["verdict"] in ("recommended", "acceptable", "weak", "not_recommended")


def test_find_dates_no_blockers_and_sorted(chart):
    res = P.find_dates("2027-01-01", "2027-02-28", MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"], "griha_pravesha", chart, top_n=5)
    assert res["days_found"] > 0
    scores = [c["score"] for c in res["candidates"]]
    assert scores == sorted(scores, reverse=True)
    for c in res["candidates"]:
        ctx = P.DayContext(CH.parse_local(c["date"], "00:00"), MUMBAI["tz"], MUMBAI["lat"], MUMBAI["lon"])
        h, m = c["best_time"].split(":")
        ev = P.evaluate(ctx, CH.parse_local(c["date"], c["best_time"]), "griha_pravesha", chart)
        assert not ev["blockers"], (c, ev["blockers"])


def test_find_dates_validation():
    with pytest.raises(VastuError):
        P.find_dates("2027-02-01", "2027-01-01", **{"tz": "Asia/Kolkata", "lat": 19, "lon": 72})
    with pytest.raises(VastuError):
        P.find_dates("2026-01-01", "2028-01-01", **{"tz": "Asia/Kolkata", "lat": 19, "lon": 72})
    with pytest.raises(VastuError):
        P.check_moment("2027-02-01", "09:00", "Asia/Kolkata", 19, 72, "wedding")


def test_rahu_mukha_covers_all_signs():
    for s in range(12):
        r = P.rahu_mukha(s)
        assert r["rahu_head_corner"] in ("NE", "NW", "SW", "SE") and r["confidence"].startswith("traditional")


# ----------------------------------------------------------------------------------------------------- personal engine
def test_scores_are_auditable_and_sum():
    ch = manual()
    res = E.direction_scores(ch, "home")
    for r in res["ranking"]:
        assert abs(sum(c["points"] for c in r["contributions"]) - r["raw_score"]) < 1e-6
    assert max(abs(r["normalized"]) for r in res["ranking"]) <= 3.0 + 1e-9


def test_lagna_sign_direction_contributes():
    ch = manual(Lagna=10.0, Moon=200.0)  # Aries lagna (E), Libra moon (W)
    res = E.direction_scores(ch, "home")
    by = {r["direction"]: r for r in res["ranking"]}
    assert any("Lagna Aries" in c["reason"] for c in by["E"]["contributions"])
    assert any("Moon sign Libra" in c["reason"] for c in by["W"]["contributions"])


def test_invalid_focus():
    with pytest.raises(VastuError):
        E.direction_scores(manual(), "love")


def test_entrance_recommendation_structure(chart):
    res = E.recommend_entrance(chart)
    assert len(res["ranking"]) == 8 and res["ranking"][0]["total"] >= res["ranking"][-1]["total"]
    ne = next(r for r in res["ranking"] if r["direction"] == "NE")
    assert any("Soma" in p["pada"] or "Jayanta" in p["pada"] for p in ne["nearest_auspicious_padas"])


def test_sleeping_never_recommends_north(chart):
    assert E.recommend_sleeping(chart)["recommended"] in ("S", "E", "W")


def test_rooms_for_person_respect_avoid(chart):
    res = E.recommend_rooms(chart, ["kitchen", "master_bedroom", "study", "pooja"])
    for r in res["rooms"]:
        assert r["recommended_zone"] not in r["avoid"]
    assert next(r for r in res["rooms"] if r["room"] == "pooja_room")["recommended_zone"] in ("NE", "E", "N")


def test_fourth_house_matches_hand_reading(chart):
    f = E.fourth_house(chart)
    assert f["fourth_house"]["sign"] == "Libra" and f["fourth_house"]["lord"] == "Venus"
    assert set(f["fourth_house"]["aspected_by"]) == {"Mercury", "Jupiter", "Saturn"}
    assert any(i["rule"] == "R1" for i in f["indications"])


def test_planet_table_dignity(chart):
    pt = E.planet_table(chart)
    assert pt["Venus"]["dignity"] == "exalted" and pt["Saturn"]["dignity"] == "own sign"
    assert pt["Saturn"]["digbala"] is True  # Saturn in 7th


def test_zone_care_flags_weak_planets():
    ch = manual(Sun=100.0, Mercury=102.0)  # Mercury 2 deg from Sun -> combust
    res = E.planetary_zone_care(ch)
    assert any(c["planet"] == "Mercury" and "combust" in c["flags"] for c in res["zones_needing_care"])


def test_household_weights_and_bedrooms(chart):
    other = manual()
    res = E.household([(chart, "head"), (other, "child")])
    assert len(res["members"]) == 2 and res["recommended_direction"] in D.DIRS8
    assert res["members"][1]["suggested_bedroom_zone"] in ("W", "NW", "N", "E")
    with pytest.raises(VastuError):
        E.household([(chart, "cousin")])
    with pytest.raises(VastuError):
        E.household([])


def test_vastu_by_name():
    r = E.vastu_by_name("Rahul")
    assert r["candidates"][0]["nakshatra"] == "Chitra" and r["candidates"][0]["pada"] == 3 and r["confidence"] == "low"
    assert E.vastu_by_name("Chandra")["candidates"][0]["nakshatra"] == "Revati"
    with pytest.raises(VastuError):
        E.vastu_by_name("123")


def test_vimshottari_total_and_order(chart):
    dashas = E.vimshottari(chart.lon["Moon"], chart.utc_dt)
    assert dashas[0]["lord"] == "Sun"  # Uttara Ashadha is ruled by the Sun
    total = sum((d["end"] - d["start"]).total_seconds() for d in dashas) / 86400 / E.YEAR_DAYS
    assert abs(total - 120.0) < 1e-6  # the nine Vimshottari mahadashas always span exactly 120 years
    for d in dashas:
        ad_sum = sum((a["end"] - a["start"]).total_seconds() for a in d["antardashas"])
        assert abs(ad_sum - (d["end"] - d["start"]).total_seconds()) < 1.0  # antardashas tile the mahadasha exactly
        assert d["antardashas"][0]["lord"] == d["lord"]  # each mahadasha opens with its own antardasha


def test_property_timing(chart):
    res = E.property_timing(chart, 2024, 2030)
    assert res["fourth_lord"] == "Venus" and "jupiter_supports_4th" in res
    for w in res["dasha_windows"]:
        assert w["start"] <= w["end"]
    with pytest.raises(VastuError):
        E.property_timing(chart, 2030, 2020)
    with pytest.raises(VastuError):
        E.property_timing(manual(), 2024, 2026)


# ----------------------------------------------------------------------------------------------------- knowledge
def test_room_rating_and_16zone_blend():
    assert K.rate_room_in_zone("kitchen", "SE")["rating"] == "ideal"
    assert K.rate_room_in_zone("kitchen", "NE")["rating"] == "avoid"
    assert K.rate_room_in_zone("toilet", "NNE")["rating"] in ("avoid", "borderline")
    assert K.rate_room_in_zone("pooja", "ENE")["rating"] in ("ideal", "acceptable", "borderline")
    with pytest.raises(VastuError):
        K.rate_room_in_zone("spaceship", "N")


def test_layout_score_and_remedies():
    lay = K.check_layout({"kitchen": "SE", "master_bedroom": "SW", "pooja_room": "NE"})
    assert lay["percent"] == 100.0 and not lay["problem_rooms"]
    bad = K.check_layout({"kitchen": "NE", "toilet": "NE"})
    assert len(bad["problem_rooms"]) == 2
    assert "structural" in K.get_remedies(room="kitchen", zone="NE")
    with pytest.raises(VastuError):
        K.get_remedies("nonsense")


def test_plot_guidance():
    r = K.plot_guidance(length=60, breadth=30, slope="NE", extension="SW", cut="north-east", road_side="E")
    ratings = {f["item"]: f["rating"] for f in r["findings"]}
    assert ratings["slope"] == "excellent" and ratings["extension"] == "avoid" and ratings["cut"] == "avoid" and ratings["shape"] == "good"
    assert K.plot_guidance(length=90, breadth=30)["findings"][0]["rating"] == "caution"
    with pytest.raises(VastuError):
        K.plot_guidance(shape="hexagon")


def test_sources_and_limitations_present():
    assert K.SOURCES and any("evidence" in l.lower() for l in K.LIMITATIONS)


# ----------------------------------------------------------------------------------------------------- MCP layer
def _call(name, args):
    from vastu_server import mcp

    r = asyncio.run(mcp.call_tool(name, args))
    if isinstance(r, tuple):
        r = r[1] if isinstance(r[1], dict) else r[0]
    if isinstance(r, dict):
        return r.get("result", r) if set(r) == {"result"} else r
    return json.loads(r[0].text)


def test_tool_registry():
    from vastu_server import mcp

    names = {t.name for t in asyncio.run(mcp.list_tools())}
    assert len(names) == 30
    for must in ("check_entrance", "ayadi_calculate", "get_personal_directions", "check_muhurta", "find_muhurta_dates", "check_house_for_person", "analyze_household"):
        assert must in names
    for t in asyncio.run(mcp.list_tools()):
        assert t.description, t.name


def test_state_tools_document_the_state():
    from vastu_server import mcp

    t = next(t for t in asyncio.run(mcp.list_tools()) if t.name == "get_personal_directions")
    assert "Birth state" in t.description


def test_tool_roundtrip_and_errors():
    r = _call("check_entrance", {"bearing": 80})
    assert r["label"] == "E4"
    with pytest.raises(Exception) as ei:
        _call("check_entrance", {})
    assert "bearing" in str(ei.value).lower() or "side" in str(ei.value).lower()
    with pytest.raises(Exception):
        _call("ayadi_calculate", {"length": -4, "breadth": 3})
    with pytest.raises(Exception):
        _call("get_birth_profile", {"state": {"date": "1990-01-01"}})


def test_house_report_end_to_end():
    r = _call("check_house_for_person", {"state": STATE, "entrance_side": "N", "entrance_pada": 2,
                                         "rooms": {"kitchen": "SE", "master_bedroom": "NE", "toilet": "NW"}, "length": 40, "breadth": 30, "height": 10})
    assert r["entrance"]["label"] == "N2" and r["entrance"]["valence"] == "inauspicious"
    pri = [f["what"] for f in r["prioritised_fixes"]]
    assert any("Main door" in w for w in pri) and any("master_bedroom in NE" in w for w in pri) and any("Ayadi" in w for w in pri)
    assert r["prioritised_fixes"] == sorted(r["prioritised_fixes"], key=lambda f: f["priority"])


def test_deterministic():
    a = _call("get_personal_directions", {"state": STATE, "focus": "home"})
    b = _call("get_personal_directions", {"state": STATE, "focus": "home"})
    assert a == b
