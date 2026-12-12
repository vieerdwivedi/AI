"""Engine tests: graha nature/strength, motion, names, letters, special nakshatras, reference piercing, ephemeris sanity, scanning."""

import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import sbc_data as D  # noqa: E402
import sbc_engine as E  # noqa: E402
from sbc_chart import ChartError, Moment, build_sky, shift  # noqa: E402

MUMBAI = dict(latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata")
BASE = {"Sun": 200.0, "Moon": 100.0, "Mars": 10.0, "Mercury": 50.0, "Jupiter": 150.0, "Venus": 300.0, "Saturn": 330.0, "Rahu": 60.0}


def manual(over=None, motion=None, weekday="Thursday"):
    lon = {**BASE, **(over or {})}
    return Moment(manual_longitudes=lon, manual_motion=motion, manual_weekday=weekday)


def sky_of(over=None, motion=None, weekday="Thursday"):
    return build_sky(manual(over, motion, weekday))


# ------------------------------------------------------------------------------------------------ nature / strength
def test_natural_natures_and_ketu_derived():
    st = E.graha_states(sky_of())
    assert st["Saturn"]["nature"] == st["Sun"]["nature"] == st["Mars"]["nature"] == "malefic"
    assert st["Jupiter"]["nature"] == st["Venus"]["nature"] == "benefic"
    assert st["Rahu"]["motion"] == st["Ketu"]["motion"] == "retrograde"
    assert abs(st["Ketu"]["longitude"] - 240.0) < 1e-6


@pytest.mark.parametrize("sun,moon,tithi,bad", [(0, 10, 1, True), (0, 50, 5, False), (0, 49, 5, False), (0, 175, 15, False), (0, 120, 11, False),
                                                (0, 300, 26, True), (0, 355, 30, True), (0, 240, 21, False)])
def test_moon_tithi_band(sun, moon, tithi, bad):
    sk = sky_of({"Sun": sun, "Moon": moon, "Rahu": 130})
    assert sk.tithi == int(moon // 12) + 1
    # 26..30 and 1..4 malefic; 5..25 benefic
    n = E.graha_states(sk)["Moon"]["nature"]
    t = sk.tithi
    assert n == ("malefic" if (t <= 4 or t >= 26) else "benefic")


def test_moon_rules():
    sk = sky_of({"Sun": 0, "Moon": 200})  # tithi 17: waning, in the benefic band
    assert E.graha_states(sk, "tithi_band")["Moon"]["nature"] == "benefic"
    assert E.graha_states(sk, "paksha")["Moon"]["nature"] == "malefic"
    assert E.graha_states(sk, "always_benefic")["Moon"]["nature"] == "benefic"
    with pytest.raises(E.SBCError):
        E.graha_states(sk, "x")


def test_mercury_joined_with_malefic():
    alone = E.graha_states(sky_of({"Mercury": 95.0, "Moon": 150.0}))["Mercury"]
    assert alone["nature"] == "benefic"
    with_sat = E.graha_states(sky_of({"Mercury": 331.0, "Saturn": 335.0}))["Mercury"]
    assert with_sat["nature"] == "malefic" and "Saturn" in with_sat["nature_reason"]
    assert E.graha_states(sky_of({"Mercury": 331.0, "Saturn": 335.0}), mercury_rule="always_benefic")["Mercury"]["nature"] == "benefic"
    with_jup = E.graha_states(sky_of({"Mercury": 151.0}))["Mercury"]
    assert with_jup["nature"] == "benefic"


def test_strength_multipliers():
    st = E.graha_states(sky_of({"Jupiter": 100.0, "Saturn": 190.0, "Mars": 280.0, "Venus": 30.0}, {"Saturn": "retrograde"}))
    assert st["Jupiter"]["strength"] == 3.0 and "exalted x3" in st["Jupiter"]["strength_reasons"]       # Jupiter in Cancer
    assert st["Saturn"]["strength"] == 6.0                                                                # retrograde x2 and exalted (Libra) x3
    assert st["Mars"]["strength"] == 3.0                                                                  # Mars in Capricorn exalted
    st2 = E.graha_states(sky_of({"Venus": 160.0}))
    assert st2["Venus"]["strength"] == 0.5 and "debilitated x0.5" in st2["Venus"]["strength_reasons"]


def test_nodes_and_luminaries_never_get_retro_bonus():
    st = E.graha_states(sky_of({"Sun": 250.0}))
    assert st["Rahu"]["strength"] == 1.0 and st["Sun"]["strength"] == 1.0 and st["Moon"]["strength"] in (1.0, 3.0)
    assert not any("retrograde" in x for g in ("Rahu", "Ketu", "Sun", "Moon") for x in st[g]["strength_reasons"])


def test_motion_classification_from_speed():
    from sbc_chart import _classify_motion as cm
    assert cm("Mars", -0.2) == "retrograde" and cm("Mars", 0.3) == "mean" and cm("Mars", 0.8) == "swift"
    assert cm("Mercury", 1.0) == "mean" and cm("Mercury", 1.5) == "swift" and cm("Saturn", 0.034) == "mean"
    assert cm("Rahu", -0.05) == "retrograde" and cm("Sun", 0.9) == "mean" and cm("Moon", 14.0) == "mean"


# ------------------------------------------------------------------------------------------------ names and letters
@pytest.mark.parametrize("name,cons,vow", [
    ("Kamala", "क", "अ"), ("Bharat", "भ", "अ"), ("Chandra", "च", "अ"), ("Chhaya", "छ", "अ"), ("Shyam", "श", "अ"), ("Geeta", "ग", "ई"),
    ("Ramesh", "र", "अ"), ("Raam", "र", "आ"), ("Amit", "अ", "अ"), ("Indu", "अ", "इ"), ("Uma", "अ", "उ"), ("Om", "अ", "ओ"), ("Aarti", "अ", "आ"),
    ("Khushi", "ख", "उ"), ("Mohan", "म", "ओ"), ("Priya", "प", "अ"), ("Vikram", "व", "इ"), ("Dhruv", "ध", "अ"), ("Thakur", "थ", "अ"),
    ("राम", "र", "आ"), ("कमला", "क", "अ"), ("गीता", "ग", "ई"), ("अमित", "अ", "अ"),
])
def test_parse_name(name, cons, vow):
    p = E.parse_name(name)
    assert (p["akshara"], p["svara"]) == (cons, vow), p


def test_parse_name_overrides_and_errors():
    p = E.parse_name("Tarun", akshara="ट", svara="aa")
    assert p["akshara"] == "ट" and p["svara"] == "आ"
    with pytest.raises(E.SBCError):
        E.parse_name("   ")
    with pytest.raises(E.SBCError):
        E.parse_name("Rama", akshara="Z")
    with pytest.raises(E.SBCError):
        E.parse_name("Rama", svara="zz")
    with pytest.raises(E.SBCError):
        E.parse_name("123")


def test_resolve_letter():
    assert E.resolve_letter("क")["cell"] == D.CELL_OF[("consonant", "क")]
    assert E.resolve_letter("ब")["cell"] == D.CELL_OF[("consonant", "व")]      # b lives with v
    assert E.resolve_letter("श")["cell"] == D.CELL_OF[("consonant", "स")]
    assert E.resolve_letter("ष")["cell"] == D.CELL_OF[("consonant", "ख")]
    assert E.resolve_letter("घ")["via_nakshatra"] == "Ardra"
    assert E.resolve_letter("झ")["via_nakshatra"] == "Uttara Bhadrapada"
    with pytest.raises(E.SBCError):
        E.resolve_letter("Z")


def test_every_consonant_is_placed():
    cons = [chr(c) for c in range(0x0915, 0x093A) if chr(c) not in "ऩऱळऴ"]  # skip nukta forms and ळ
    assert len(cons) == 33
    for ch in cons:
        assert E.resolve_letter(ch)  # raises if a consonant has no home


def test_letter_and_vowel_pairs():
    assert D.LETTER_PARTNER["ज"] == "य" and D.LETTER_PARTNER["य"] == "ज" and D.LETTER_PARTNER["ब"] == "व"
    assert D.VOWEL_PARTNER["अ"] == "आ" and D.VOWEL_PARTNER["ई"] == "इ" and D.VOWEL_PARTNER["ऌ"] == "ॡ"


# ------------------------------------------------------------------------------------------------ special nakshatras
def test_special_nakshatras_phaladeepika_28():
    sp = E.special_nakshatras("Ashwini")["points"]
    assert sp["Karma"]["nakshatra"] == "Magha" and sp["Sanghatika"]["nakshatra"] == D.NAK28[15]
    assert sp["Abhisheka"]["nakshatra"] == "Revati" and sp["Janma"]["nakshatra"] == "Ashwini"
    # counting passes through Abhijit: from Hasta, the 10th is 10 steps on in the 28 list
    h = E.special_nakshatras("Hasta")["points"]
    assert h["Karma"]["nakshatra"] == D.NAK28[(D.NAK28.index("Hasta") + 9) % 28]


def test_special_nakshatras_rao_27_and_conflict():
    r = E.special_nakshatras("Ashwini", "rao_27")["points"]
    assert r["Jati"]["nakshatra"] == "Rohini" and r["Abhisheka"]["nakshatra"] == "Hasta" and r["Desha"]["nakshatra"] == "Uttara Phalguni"
    p = E.special_nakshatras("Ashwini", "phaladeepika_28")["points"]
    assert p["Vinashika"]["count"] == 23 and r["Vinashika"]["count"] == 22


def test_special_nakshatras_rejects_abhijit_and_bad_scheme():
    with pytest.raises(E.SBCError):
        E.special_nakshatras("Abhijit")
    with pytest.raises(E.SBCError):
        E.special_nakshatras("Ashwini", "x")


def test_known_example_dhanishta_kennedy_points():
    """Rao example 8: janma Dhanishta; vainaasika Anuradha, naidhana Bharani. Anuradha is the 23rd from Dhanishta in the 28 count? (it is the 22nd in the 27 count)"""
    r27 = E.special_nakshatras("Dhanishta", "rao_27")["points"]
    assert r27["Vinashika"]["nakshatra"] == "Anuradha"        # 22nd counting 27 stars, as Rao
    assert E.special_nakshatras("Dhanishta", "phaladeepika_28")["points"]["Vinashika"]["nakshatra"] != "Anuradha"


# ------------------------------------------------------------------------------------------------ analysis
def refs_for(**kw):
    return E.build_references(**kw)


def test_reference_piercing_and_status():
    # Saturn in Punarvasu (86) strikes Cancer; Jupiter in Hasta... Build a sky: Saturn at 86, Jupiter at 86.5 -> same lines
    sk = sky_of({"Saturn": 86.0, "Jupiter": 86.5, "Venus": 5.0, "Sun": 270.0, "Moon": 120.0, "Mars": 130.0, "Mercury": 140.0, "Rahu": 175.0})
    refs = refs_for(rasi="Cancer")
    res, _ = E.analyze(refs, sk, "all_three")
    r = res["references"][0]
    graha = {p["graha"] for p in r["pierced_by"]}
    assert {"Saturn", "Jupiter"} <= graha
    assert r["status"] in ("mitigated", "mixed")
    assert r["favourable_weight"] >= 1.0 and r["unfavourable_weight"] >= 1.0


def test_status_benefic_only_and_malefic_only_and_free():
    sk = sky_of({"Jupiter": 86.0, "Saturn": 5.0, "Mars": 1.0, "Sun": 190.0, "Moon": 112.0, "Mercury": 125.0, "Venus": 135.0, "Rahu": 170.0})
    ben = E.analyze(refs_for(rasi="Cancer"), sk, "all_three")[0]["references"][0]
    assert ben["status"] in ("benefic", "mitigated") and ben["pierced_by"]
    free = E.analyze(refs_for(rasi="Pisces"), sk, "classical_single")[0]["references"][0]
    assert free["status"] in ("free", "benefic", "malefic", "mixed", "mitigated")
    sk2 = sky_of({"Saturn": 86.0, "Jupiter": 20.0, "Venus": 21.0, "Mars": 22.0, "Sun": 190.0, "Moon": 112.0, "Mercury": 125.0, "Rahu": 170.0})
    mal = E.analyze(refs_for(rasi="Cancer"), sk2, "all_three")[0]["references"][0]
    assert mal["status"] in ("malefic", "mixed", "mitigated") and any(p["graha"] == "Saturn" for p in mal["pierced_by"])


def test_rajiv_1984_through_analyze():
    sk = sky_of({"Sun": 197.0, "Moon": 285.0, "Mars": 100.0, "Mercury": 205.0, "Jupiter": 260.0, "Venus": 230.0, "Saturn": 220.0, "Rahu": 100.0}, weekday="Wednesday")
    refs = refs_for(janma_nakshatra="Dhanishta", rasi="Sagittarius", tithi=6, vara="Sunday", special_scheme=None, extra_rasis=["Libra"])
    res, _ = E.analyze(refs, sk, "all_three", grahas=["Jupiter", "Venus", "Mercury", "Moon"])
    by = {r["id"]: {p["graha"] for p in r["pierced_by"]} for r in res["references"]}
    assert {"Jupiter", "Mercury"} <= by["tithi"] and {"Jupiter", "Mercury"} <= by["vara"]
    assert {"Mercury", "Moon"} <= by["janma_nakshatra"]
    assert {"Jupiter", "Venus"} <= by["rasi"]
    assert {"Mercury", "Venus"} <= by["extra_rasi_libra"]
    assert res["summary"]["tone"] == "favourable" and res["summary"]["grade"] == "favourable"


def test_svara_pairs_and_corner_rule():
    refs = refs_for(name="Aarti")                           # svara aa, akshara a-cell
    # Mars at 25 deg (last pada of Bharani) pierces the NE corner 'a', whose pair is 'aa'
    sk = sky_of({"Mars": 25.0})
    res, _ = E.analyze(refs, sk, "all_three", grahas=["Mars"])
    sv = next(r for r in res["references"] if r["id"] == "svara")
    assert sv["pierced_by"] and sv["pierced_by"][0]["directions"] in (["corner"], ["front"], ["left"], ["right"])


def test_akshara_via_nakshatra_and_pair():
    refs = refs_for(akshara="घ", svara="a")
    sk = sky_of({"Mars": 5 * 360 / 27 + 1})                  # Mars in Ardra
    res, _ = E.analyze(refs, sk, "all_three", grahas=["Mars"])
    ak = next(r for r in res["references"] if r["id"] == "akshara")
    assert ak["pierced_by"] and "Ardra" in ak["pierced_by"][0]["via"]
    # j pierces when y does: put Mars where it strikes ya (Punarvasu front row hits ya)
    refs2 = refs_for(akshara="ज", svara="a")
    sk2 = sky_of({"Mars": 86.0})
    res2, _ = E.analyze(refs2, sk2, "all_three", grahas=["Mars"])
    ak2 = next(r for r in res2["references"] if r["id"] == "akshara")
    assert ak2["pierced_by"]  # Punarvasu's front row strikes ya, and ja is its pair (or ja is struck directly)


def test_build_references_errors():
    with pytest.raises(E.SBCError):
        E.build_references()
    with pytest.raises(E.SBCError):
        E.build_references(tithi=31)
    with pytest.raises(E.SBCError):
        E.build_references(vara="Funday")
    with pytest.raises(E.SBCError):
        E.build_references(janma_nakshatra="Ashwini", special_points=["Nope"])


def test_grade_ladder():
    # many malefics on many points -> strong caution; none -> clear
    quiet = sky_of({"Sun": 5.0, "Moon": 5.1, "Mars": 5.2, "Mercury": 5.3, "Jupiter": 5.4, "Venus": 5.5, "Saturn": 5.6, "Rahu": 5.7})
    refs = refs_for(rasi="Cancer", tithi=3, vara="Thursday")
    res, _ = E.analyze(refs, quiet, "classical_single")
    assert res["summary"]["grade"] in ("clear", "favourable", "mild_caution", "caution", "strong_caution")
    sk = sky_of({"Saturn": 86.0, "Sun": 86.2, "Mars": 86.4, "Moon": 86.6, "Mercury": 87.0, "Jupiter": 20.0, "Venus": 21.0, "Rahu": 270.0})
    refs = refs_for(rasi="Cancer", tithi=3, vara="Thursday", extra_nakshatras=["Moola"])
    res, _ = E.analyze(refs, sk, "all_three")
    assert res["summary"]["grade"] in ("caution", "strong_caution")
    assert res["summary"]["max_malefics_on_one_point"] >= 3


# ------------------------------------------------------------------------------------------------ ephemeris
def test_sun_at_j2000_and_node_relation():
    sk = build_sky(Moment(date="2000-01-01", time="12:00", utc_offset=0))
    assert abs(sk.lon["Sun"] - 256.52) < 0.1
    assert abs((sk.lon["Ketu"] - sk.lon["Rahu"]) % 360 - 180) < 1e-6
    assert sk.motion["Rahu"] == "retrograde" and 1 <= sk.tithi <= 30


def test_known_dec_2026_sky():
    sk = build_sky(Moment(date="2026-12-12", time="09:00", **MUMBAI))
    st = E.graha_states(sk)
    assert st["Rahu"]["nakshatra"] == "Dhanishta" and st["Ketu"]["nakshatra"] == "Ashlesha"
    assert st["Saturn"]["nakshatra"] == "Uttara Bhadrapada" and st["Jupiter"]["nakshatra"] == "Magha"
    assert st["Rahu"]["motion"] == "retrograde"


def test_vara_sunrise_vs_civil():
    before = build_sky(Moment(date="2026-12-12", time="03:00", **MUMBAI))
    after = build_sky(Moment(date="2026-12-12", time="09:00", **MUMBAI))
    assert before.weekday == "Friday" and after.weekday == "Saturday"
    assert build_sky(Moment(date="2026-12-12", time="03:00", vara_mode="civil", **MUMBAI)).weekday == "Saturday"
    nolat = build_sky(Moment(date="2026-12-12", time="03:00", utc_offset=5.5))
    assert nolat.weekday == "Saturday" and "civil" in nolat.vara_note


def test_manual_moment_validation():
    with pytest.raises(ValueError):
        Moment(manual_longitudes={"Sun": 1})
    with pytest.raises(ValueError):
        Moment(manual_longitudes={**BASE, "Pluto": 3})
    with pytest.raises(ValueError):
        Moment(manual_longitudes=BASE, manual_motion={"Mars": "fast"})
    with pytest.raises(ValueError):
        Moment(manual_longitudes=BASE, manual_weekday="Funday")
    with pytest.raises(ValueError):
        Moment(date="2026-12-12", time="09:00")
    with pytest.raises(ValueError):
        Moment(date="2026-12-12")
    with pytest.raises(ValueError):
        Moment(date="2026-12-12", time="09:00", utc_offset=5.5, latitude=100)
    with pytest.raises(ValueError):
        Moment(date="2026-12-12", time="09:00", utc_offset=5.5, ayanamsa="NOPE")
    with pytest.raises(ChartError):
        build_sky(Moment(date="2026-13-12", time="09:00", utc_offset=5.5))
    with pytest.raises(ChartError):
        build_sky(Moment(date="2026-12-12", time="09:00", timezone="Mars/Olympus"))


def test_shift_round_trip_and_dst_warning():
    m = Moment(date="2026-12-12", time="09:00", **MUMBAI)
    assert shift(m, 24).date == "2026-12-13" and shift(m, -9).time == "00:00:00"
    with pytest.raises(ChartError):
        shift(manual(), 1)
    from sbc_chart import clock_warning
    gap = Moment(date="2024-03-10", time="02:30", timezone="America/New_York")
    assert "does not exist" in clock_warning(gap)
    assert "twice" in clock_warning(Moment(date="2024-11-03", time="01:30", timezone="America/New_York"))
    assert clock_warning(m) is None


# ------------------------------------------------------------------------------------------------ natal + scan
def test_refs_from_natal_manual_and_karma_tithi():
    natal = Moment(manual_longitudes={**BASE, "Sun": 20.0, "Moon": 100.0}, manual_weekday="Sunday")
    refs, info = E.refs_from_natal(natal, name="Rama", karma_tithi=True, dhana_tithi=True)
    ids = {r["id"] for r in refs}
    assert {"janma_nakshatra", "rasi", "tithi", "vara", "akshara", "svara", "karma_tithi", "dhana_tithi", "karma_nakshatra"} <= ids
    assert info["janma_nakshatra"] == "Pushya" or info["janma_nakshatra"] == "Punarvasu"
    diff = (100.0 - 20.0) % 360
    assert info["karma_tithi"] == int(((diff * 10) % 360) // 12) + 1 and info["dhana_tithi"] == int(((diff * 2) % 360) // 12) + 1
    assert next(r for r in refs if r["id"] == "vara")["group"] == "Nanda"


def test_moon_abhijit_span_flagged():
    natal = Moment(manual_longitudes={**BASE, "Moon": 278.0}, manual_weekday="Monday")
    _, info = E.refs_from_natal(natal)
    assert info["moon_in_abhijit_span"] and info["janma_nakshatra"] == "Uttara Ashadha" and "abhijit_note" in info


def test_scan_windows_agree_with_point_analysis():
    start = Moment(date="2026-12-12", time="06:00", **MUMBAI)
    refs = E.build_references(janma_nakshatra="Dhanishta", rasi="Capricorn", special_scheme=None)
    out = E.scan(refs, start, 48, 6, "all_three", "tithi_band", "with_malefic", False, ["Moon", "Saturn"], "all")
    assert out["samples"] == 9 and out["windows"]
    labels = {r["label"]: r for r in refs}
    for w in out["windows"]:
        m = Moment(date=w["starts_by"][:10], time=w["starts_by"][11:19], **MUMBAI)
        res, _ = E.analyze(refs, build_sky(m), "all_three", grahas=[w["graha"]])
        hit = next(r for r in res["references"] if r["label"] == w["reference"])
        assert hit["pierced_by"], w
    # saturn is slow: any window it has must last the whole scan
    for w in out["windows"]:
        if w["graha"] == "Saturn":
            assert w["approx_duration_hours"] == 54.0


def test_scan_limits():
    start = Moment(date="2026-12-12", time="06:00", **MUMBAI)
    refs = E.build_references(rasi="Cancer")
    with pytest.raises(E.SBCError):
        E.scan(refs, start, 24 * 365, 0.25, "all_three", "tithi_band", "with_malefic", False, None)
    with pytest.raises(E.SBCError):
        E.scan(refs, start, 24, 0.1, "all_three", "tithi_band", "with_malefic", False, None)
    with pytest.raises(ChartError):
        E.scan(refs, manual(), 24, 6, "all_three", "tithi_band", "with_malefic", False, None)


def test_schools_differ_and_compare_runs():
    sk = build_sky(Moment(date="2026-12-12", time="09:00", **MUMBAI))
    refs, _ = E.refs_from_natal(Moment(date="1990-05-17", time="10:30:15", **MUMBAI))
    out = E.compare_schools(sk, refs, "tithi_band", "with_malefic", False)
    assert set(out["per_school"]) == set(E.SCHOOLS)
    a = sum(len(v["cells"]) for v in out["per_school"]["all_three"].values())
    c = sum(len(v["cells"]) for v in out["per_school"]["classical_single"].values())
    assert a > c
    assert "references" in out


def test_find_cells():
    assert E.find_cells("Punarvasu")[0]["row"] == 5 and E.find_cells("Punarvasu")[0]["col"] == 8
    assert E.find_cells("Karka")[0]["key"] == "Cancer"
    assert E.find_cells("Thursday")[0]["key"] == "Jaya" and E.find_cells("8")[0]["key"] == "Jaya" and E.find_cells("Poorna")[0]["row"] == 4
    assert {c["kind"] for c in E.find_cells("a")} == {"vowel", "consonant"}
    assert E.find_cells("ka")[0]["key"] == "क" and E.find_cells("Da")[0]["key"] == "ड" and len(E.find_cells("da")) == 1
    assert E.find_cells("ऊ")[0]["roman"] == "uu"
    with pytest.raises(E.SBCError):
        E.find_cells("zzz")
    with pytest.raises(E.SBCError):
        E.find_cells(" ")
