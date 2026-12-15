"""Extra tests: lagna/house references, special-name aliases, Naidhana, more of Rao's examples, ephemeris options (true node, ayanamsas)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import sbc_data as D  # noqa: E402
import sbc_engine as E  # noqa: E402
import sbc_server as S  # noqa: E402
from sbc_chart import Moment, build_sky  # noqa: E402

MUMBAI = dict(latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata")
NATAL = Moment(date="1990-05-17", time="10:30:15", **MUMBAI)
BASE = {"Sun": 200.0, "Moon": 100.0, "Mars": 10.0, "Mercury": 50.0, "Jupiter": 150.0, "Venus": 300.0, "Saturn": 330.0, "Rahu": 60.0}


def hit(graha, lon, target_key, motion="mean"):
    pc = E.pierce(graha, lon, motion, "all_three")
    return any(D.GRID_TOKENS[r][c][1] == target_key for r, c in pc["cells"])


# ------------------------------------------------------------------------------------------------ Rao example 8 (Kennedy Jr.) in full
def test_kennedy_remaining_points():
    assert hit("Mars", 190.0, "Capricorn")        # Mars in Swati strikes Capricorn, the house of accidents
    assert hit("Ketu", 285.0, "Capricorn")        # Ketu in Shravana too
    assert hit("Rahu", 110.0, "Dhanishta")        # Rahu in Ashlesha strikes the janma star
    assert hit("Ketu", 285.0, "Dhanishta")
    assert hit("Saturn", 20.0, "Anuradha") and hit("Rahu", 110.0, "Anuradha")


def test_kennedy_special_stars_from_dhanishta():
    sp = E.special_nakshatras("Dhanishta", "rao_27")["points"]
    assert sp["Naidhana"]["nakshatra"] == "Bharani"      # naidhana (7th) = Bharani, where Saturn stood
    assert sp["Vinashika"]["nakshatra"] == "Anuradha"    # vainasika
    assert E.special_nakshatras("Dhanishta")["points"]["Naidhana"]["nakshatra"] == "Bharani"


def test_rajiv_special_stars_from_purva_phalguni():
    """Example 10: Purva Ashadha is the karma star and Dhanishta the abhisheka star of a Purva Phalguni native (27-star count)."""
    sp = E.special_nakshatras("Purva Phalguni", "rao_27")["points"]
    assert sp["Karma"]["nakshatra"] == "Purva Ashadha" and sp["Abhisheka"]["nakshatra"] == "Dhanishta"


def test_names_are_normalised():
    assert D.norm_special("Vainasika") == "Vinashika" and D.norm_special("vadha") == "Naidhana" and D.norm_special("Abhiseka") == "Abhisheka"
    with pytest.raises(ValueError):
        D.norm_special("zzz")
    refs = E.build_references(janma_nakshatra="Dhanishta", special_scheme="rao_27", special_points=["Vainaasika", "Naidhana", "Abhisheka"])
    labels = [r["label"] for r in refs]
    assert any("Vinashika nakshatra Anuradha" in x for x in labels) and any("Naidhana nakshatra Bharani" in x for x in labels) and any("Abhisheka nakshatra" in x for x in labels)
    with pytest.raises(E.SBCError):
        E.build_references(janma_nakshatra="Dhanishta", special_points=["zzz"])
    with pytest.raises(E.SBCError):  # Jati exists in both schemes but 'Sampat' only in the 28 scheme
        E.build_references(janma_nakshatra="Dhanishta", special_scheme="rao_27", special_points=["Sampat"])


# ------------------------------------------------------------------------------------------------ lagna and houses
def test_lagna_is_computed_with_a_place():
    sk = build_sky(NATAL)
    assert sk.lagna is not None and D.SIGNS[int(sk.lagna // 30)] == "Cancer"
    assert build_sky(Moment(date="1990-05-17", time="10:30:15", utc_offset=5.5)).lagna is None


def test_lagna_reference_and_houses():
    refs, info = E.refs_from_natal(NATAL, houses=[10, 5])
    by = {r["id"]: r for r in refs}
    assert by["lagna_rasi"]["rasi"] == "Cancer" and info["lagna"]["sign"] == "Cancer"
    assert by["house_10"]["rasi"] == "Aries" and by["house_5"]["rasi"] == "Scorpio" and by["house_10"]["house"] == 10
    refs2, info2 = E.refs_from_natal(NATAL, include_lagna=False)
    assert "lagna_rasi" not in {r["id"] for r in refs2} and info2["lagna"]["sign"] == "Cancer"


def test_lagna_missing_note_and_house_errors():
    nomap = Moment(date="1990-05-17", time="10:30:15", utc_offset=5.5)
    refs, info = E.refs_from_natal(nomap)
    assert "lagna_rasi" not in {r["id"] for r in refs} and "lagna_note" in info
    with pytest.raises(E.SBCError):
        E.refs_from_natal(nomap, houses=[10])
    with pytest.raises(E.SBCError):
        E.refs_from_natal(NATAL, houses=[13])


def test_manual_lagna():
    m = Moment(manual_longitudes=BASE, manual_weekday="Monday", manual_lagna=275.0)
    refs, info = E.refs_from_natal(m, houses=[1, 7])
    by = {r["id"]: r for r in refs}
    assert info["lagna"]["sign"] == "Capricorn" and by["house_7"]["rasi"] == "Cancer" and by["lagna_rasi"]["rasi"] == "Capricorn"
    assert Moment(manual_longitudes=BASE, manual_lagna=-10).manual_lagna == 350.0


def test_houses_through_server_tools():
    transit = Moment(date="2026-12-12", time="09:00", **MUMBAI)
    out = S.analyze_transit_vedha(transit, natal=NATAL, houses=[10])
    ids = {r["id"] for r in out["references"]}
    assert {"lagna_rasi", "house_10"} <= ids and out["natal"]["lagna"]["sign"] == "Cancer"
    out2 = S.get_natal_references(NATAL, houses=[2, 11], special_points=["Naidhana", "Vainasika"])
    assert {"house_2", "house_11", "naidhana_nakshatra", "vinashika_nakshatra"} <= {r["id"] for r in out2["references"]}
    with pytest.raises(ValueError, match="needs a `natal`"):
        S.analyze_transit_vedha(transit, rasi="Cancer", houses=[10])
    with pytest.raises(ValueError):
        S.analyze_transit_vedha(transit, natal=NATAL, special_points=["nonsense"])
    s = S.scan_vedha_calendar(transit, days=1, step_hours=12, natal=NATAL, houses=[10], grahas=["Moon"])
    assert any("House 10" in r or "Lagna" in r for r in s["references"])
    m = S.check_muhurta(transit, natal=NATAL, houses=[10])
    assert any(r["id"] == "house_10" for r in m["references"])


# ------------------------------------------------------------------------------------------------ ephemeris options
def test_true_node_differs_from_mean_but_stays_close():
    a = build_sky(Moment(date="2026-12-12", time="09:00", node_type="mean", **MUMBAI))
    b = build_sky(Moment(date="2026-12-12", time="09:00", node_type="true", **MUMBAI))
    d = abs((a.lon["Rahu"] - b.lon["Rahu"] + 180) % 360 - 180)
    assert 0.0 < d < 2.0
    assert abs((b.lon["Ketu"] - b.lon["Rahu"]) % 360 - 180) < 1e-6


@pytest.mark.parametrize("ay", ["LAHIRI", "RAMAN", "KP", "FAGAN_BRADLEY", "TRUE_CITRA", "krishnamurti", "yukteshwar"])
def test_ayanamsa_options_shift_the_sky(ay):
    base = build_sky(Moment(date="2026-12-12", time="09:00", **MUMBAI))
    other = build_sky(Moment(date="2026-12-12", time="09:00", ayanamsa=ay, **MUMBAI))
    assert abs(other.lon["Sun"] - base.lon["Sun"]) < 3.5 or ay == "FAGAN_BRADLEY"
    assert 20 < other.ayanamsa_value < 28.5


def test_ayanamsa_aliases_and_errors():
    assert Moment(date="2026-12-12", time="09:00", utc_offset=0, ayanamsa="kp").ayanamsa == "KRISHNAMURTI"
    assert Moment(date="2026-12-12", time="09:00", utc_offset=0, ayanamsa="Fagan Bradley").ayanamsa == "FAGAN_BRADLEY"
    with pytest.raises(ValueError):
        Moment(date="2026-12-12", time="09:00", utc_offset=0, node_type="odd")
    with pytest.raises(ValueError):
        Moment(date="2026-12-12", time="09:00", utc_offset=0, vara_mode="lunar")


def test_now_moment_runs_and_is_current():
    sk = build_sky(Moment(now=True, **MUMBAI))
    assert sk.utc.endswith("UTC") and 1 <= sk.tithi <= 30 and sk.weekday in D.VARA_LORDS


def test_polar_latitude_does_not_crash():
    sk = build_sky(Moment(date="2026-06-21", time="12:00", latitude=78.2, longitude=15.6, utc_offset=2))
    assert sk.weekday in D.VARA_LORDS and set(sk.lon) == set(D.GRAHAS)


# ------------------------------------------------------------------------------------------------ fuzz
def test_fuzz_random_skies_never_crash_and_stay_consistent():
    import random
    rnd = random.Random(20261215)
    refs = E.build_references(janma_nakshatra="Rohini", rasi="Leo", name="Tara", tithi=9, vara="Friday", extra_nakshatras=["Abhijit"], extra_rasis=["Pisces"])
    for _ in range(150):
        lon = {g: rnd.uniform(0, 360) for g in D.PLANETS}
        lon["Rahu"] = rnd.uniform(0, 360)
        motion = {g: rnd.choice(["retrograde", "swift", "mean"]) for g in ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")}
        sk = build_sky(Moment(manual_longitudes=lon, manual_motion=motion, manual_weekday=rnd.choice(list(D.VARA_LORDS))))
        for school in E.SCHOOLS:
            for moon_rule in ("tithi_band", "paksha", "always_benefic"):
                for incl in (False, True):
                    res, pcs = E.analyze(refs, sk, school, moon_rule, rnd.choice(["with_malefic", "always_benefic"]), incl)
                    assert res["summary"]["grade"] in ("clear", "favourable", "mild_caution", "caution", "strong_caution")
                    assert res["summary"]["tone"] in ("quiet", "favourable", "unfavourable", "mixed")
                    for r in res["references"]:
                        assert r["status"] in ("free", "benefic", "malefic", "mixed", "mitigated")
                        assert (r["status"] == "free") == (not r["pierced_by"])
        # lines are subsets of the geometry; all_three is a superset of classical_single and predominance
        for g in D.GRAHAS:
            a = E.pierce(g, sk.lon[g], sk.motion[g], "all_three")["cells"]
            c = E.pierce(g, sk.lon[g], sk.motion[g], "classical_single", True)["cells"]
            p = E.pierce(g, sk.lon[g], sk.motion[g], "predominance")["cells"]
            assert set(c) <= set(a) and set(p) <= set(a)
            assert 1 <= len(E.pierce(g, sk.lon[g], sk.motion[g], "classical_single")["cells"]) <= 9
