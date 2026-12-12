"""Core tests: grid transcription, geometry, and the published worked examples (Rao ch.26 examples 7-10, Phaladeepika XXVI Mrigashira, Wikipedia grid)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import sbc_data as D  # noqa: E402
import sbc_engine as E  # noqa: E402


def labels(cells):
    return [D.GRID_LABELS[r][c] for r, c in cells]


def struck(graha, lon, motion="mean", school="all_three", **kw):
    pc = E.pierce(graha, lon, motion, school, **kw)
    return {D.GRID_TOKENS[r][c][1] for (r, c) in pc["cells"]}, pc


# ------------------------------------------------------------------------------------------------ grid
def test_grid_counts_and_uniqueness():
    assert len(D.CELL_OF) == 81
    assert D.KIND_COUNTS == {"nakshatra": 28, "vowel": 16, "consonant": 20, "rasi": 12, "tithi": 5}
    assert sum(D.KIND_COUNTS.values()) == 81


def test_border_runs_clockwise_from_krittika():
    path = [(r, 8) for r in range(1, 8)] + [(8 - 0, c) for c in range(7, 0, -1)] + [(r, 0) for r in range(7, 0, -1)] + [(0, c) for c in range(1, 8)]
    seq = [D.GRID_TOKENS[r][c][1] for r, c in path]
    i = D.NAK28.index("Krittika")
    assert seq == D.NAK28[i:] + D.NAK28[:i]
    assert all(D.GRID_TOKENS[r][c][0] == "nakshatra" for r, c in path)


def test_corners_are_vowels_and_diagonals_hold_all_16_vowels():
    assert {D.GRID_TOKENS[r][c] for r, c in D.CORNERS} == {("vowel", v) for v in D.CORNERS.values()}
    diag = [(i, i) for i in range(9) if i != 4] + [(i, 8 - i) for i in range(9) if i != 4]
    assert len(diag) == 16
    assert all(D.GRID_TOKENS[r][c][0] == "vowel" for r, c in diag)
    assert {D.GRID_TOKENS[r][c][1] for r, c in diag} == {v for v, _ in D.VOWELS}
    # no vowel anywhere else
    assert sum(1 for r in range(9) for c in range(9) if D.GRID_TOKENS[r][c][0] == "vowel") == 16


def test_vowels_dealt_clockwise_one_per_arm():
    arms = [(0, 8), (8, 8), (8, 0), (0, 0)]  # NE, SE, SW, NW corners, then walk inward
    order = []
    for step in range(4):
        for (r, c) in arms:
            dr = 1 if r == 0 else -1
            dc = -1 if c == 8 else 1
            order.append(D.GRID_TOKENS[r + dr * step][c + dc * step][1])
    assert order == [v for v, _ in D.VOWELS]


def test_rasis_clockwise_three_per_wall():
    path = [(2, 5), (3, 6), (4, 6), (5, 6), (6, 5), (6, 4), (6, 3), (5, 2), (4, 2), (3, 2), (2, 3), (2, 4)]
    assert [D.GRID_TOKENS[r][c][1] for r, c in path] == D.SIGNS


def test_centre_and_tithi_groups():
    assert D.GRID_TOKENS[4][4] == ("tithi", "Poorna")
    assert D.GRID_TOKENS[3][4] == ("tithi", "Rikta") and D.GRID_TOKENS[4][3] == ("tithi", "Jaya")
    assert D.GRID_TOKENS[4][5] == ("tithi", "Nanda") and D.GRID_TOKENS[5][4] == ("tithi", "Bhadra")
    assert D.GROUP_TITHIS["Poorna"] == [5, 10, 15, 20, 25, 30]
    assert D.GROUP_TITHIS["Nanda"] == [1, 6, 11, 16, 21, 26]
    assert D.VARA_GROUP["Sunday"] == D.VARA_GROUP["Tuesday"] == "Nanda" and D.VARA_GROUP["Wednesday"] == "Bhadra"
    assert sorted(t for ts in D.GROUP_TITHIS.values() for t in ts) == list(range(1, 31))


def test_twenty_akshara_cells_match_avakahada():
    ring = [D.GRID_TOKENS[3][7][1], D.GRID_TOKENS[4][7][1], D.GRID_TOKENS[5][7][1], D.GRID_TOKENS[6][7][1]]
    assert [D.GRID_TOKENS[r][7][1] for r in range(2, 7)] == ["अ", "व", "क", "ह", "ड"]
    assert [D.GRID_TOKENS[7][c][1] for c in range(6, 1, -1)] == ["म", "ट", "प", "र", "त"]
    assert [D.GRID_TOKENS[r][1][1] for r in range(6, 1, -1)] == ["न", "य", "भ", "ज", "ख"]
    assert [D.GRID_TOKENS[1][c][1] for c in range(2, 7)] == ["ग", "स", "द", "च", "ल"]
    assert ring


def test_abhijit_bounds_and_28_coverage():
    b = D.NAK28_BOUNDS
    assert len(b) == 28 and b[0][1] == 0 and abs(b[-1][2] - 360) < 1e-9
    for (_, _, e1), (_, s2, _) in zip(b, b[1:]):
        assert abs(e1 - s2) < 1e-9
    assert D.nakshatra28(277)[0] == "Abhijit" and D.nakshatra28(276.6)[0] == "Uttara Ashadha" and D.nakshatra28(281)[0] == "Shravana"
    assert abs(D.ABHIJIT_START - 276.6667) < 1e-3 and abs(D.ABHIJIT_END - 280.8889) < 1e-3


def test_nakshatra_name_normalisation():
    assert D.norm_nak("Sravanam") == "Shravana" and D.norm_nak("poorvashadha") == "Purva Ashadha" and D.norm_nak("Asresha") == "Ashlesha"
    assert D.norm_nak("Dhanishtha") == "Dhanishta" and D.norm_nak("Abhijit") == "Abhijit"
    with pytest.raises(ValueError):
        D.norm_nak("Foo")


# ------------------------------------------------------------------------------------------------ geometry
@pytest.mark.parametrize("nak,left_first", [("Dhanishta", (1, 2)), ("Krittika", (2, 7)), ("Magha", (7, 6)), ("Anuradha", (6, 1))])
def test_left_diagonal_is_zodiacal_side(nak, left_first):
    rl = E.raw_lines(nak)
    assert rl["lines"]["left"][0] == left_first


def test_every_nakshatra_has_three_lines_ending_on_the_border():
    for n in D.NAK28:
        rl = E.raw_lines(n)
        for d, cells in rl["lines"].items():
            assert cells, (n, d)
            r, c = cells[-1]
            assert r in (0, 8) or c in (0, 8), (n, d)
        # front line ends on the opposite wall, in a nakshatra
        r, c = rl["lines"]["front"][-1]
        assert D.GRID_TOKENS[r][c][0] == "nakshatra"


def test_diagonal_symmetry_left_of_one_is_right_of_other():
    """A diagonal is the same set of cells whichever end it is read from."""
    for n in D.NAK28:
        rl = E.raw_lines(n)
        for d in ("left", "right"):
            end = rl["lines"][d][-1]
            if D.GRID_TOKENS[end[0]][end[1]][0] == "nakshatra":
                other = E.raw_lines(D.GRID_TOKENS[end[0]][end[1]][1])
                back = {tuple(x) for x in other["lines"]["left"]} | {tuple(x) for x in other["lines"]["right"]}
                assert rl["cell"] in back


# ------------------------------------------------------------------------------------------------ worked examples
def test_rao_example7_saturn_in_punarvasu():
    _, pc = struck("Saturn", 86.0)
    assert pc["nakshatra"] == "Punarvasu"
    front = pc["lines"]["front"]["struck"]
    assert front == ["ह (ha)", "Cancer", "औ (au)", "Bhadra: Monday/Wednesday", "अं (am)", "Scorpio", "य (ya)", "Moola"]
    assert pc["lines"]["right"]["struck"] == ["क (ka)", "Taurus", "Aries", "द (da)", "Purva Bhadrapada"]
    assert pc["lines"]["left"]["struck"] == ["ड (Da)", "म (ma)", "Uttara Phalguni"]


def test_phaladeepika_mrigashira_nine_points():
    """XXVI: a planet in Mrigashira has vedha with Cancer, a consonant, Leo, a consonant, Chitra, Revati, a consonant, a vowel and Uttara Ashadha."""
    lon = 55.0
    _, left = struck("Mars", lon, "swift", "classical_single")
    _, right = struck("Mars", lon, "retrograde", "classical_single")
    _, front = struck("Mars", lon, "mean", "classical_single")
    assert left["lines"]["left"]["struck"] == ["क (ka)", "Cancer", "Leo", "प (pa)", "Chitra"]
    assert right["lines"]["right"]["struck"] == ["अ (a)", "ल (la)", "Revati"]
    assert front["lines"]["front"]["struck"] == ["Uttara Ashadha"]
    assert 5 + 3 + 1 == 9  # the verse lists nine points in all


def test_rao_example8_kennedy_ketu_and_saturn_meet_on_jaya_thursday():
    ketu, _ = struck("Ketu", 285.0)    # Shravana
    sat, _ = struck("Saturn", 20.0)     # Bharani
    assert "Jaya" in ketu and "Jaya" in sat
    # and the janma nakshatra Dhanishta is struck by Ketu in Shravana (corner-adjacent diagonal) -- Rao: "Ketu in Sravanam"
    assert "Dhanishta" in ketu
    # Anuradha (vainasika) is struck by Saturn in Bharani and Rahu in Ashlesha
    rahu, _ = struck("Rahu", 110.0)
    assert "Anuradha" in sat and "Anuradha" in rahu


def test_rao_example9_rajiv_1984_benefic_vedhas():
    jup, _ = struck("Jupiter", 260.0)   # Purva Ashadha
    ven, _ = struck("Venus", 230.0)     # Jyeshtha
    mer, _ = struck("Mercury", 205.0)   # Vishakha
    moon, _ = struck("Moon", 285.0)     # Shravana
    assert "Nanda" in jup and "Nanda" in mer
    assert "Dhanishta" in mer and "Dhanishta" in moon
    assert "Sagittarius" in jup and "Sagittarius" in ven
    assert "Libra" in mer and "Libra" in ven


def test_rao_example10_rajiv_1989_malefic_vedhas():
    sat, _ = struck("Saturn", 260.0)    # Purva Ashadha
    rahu, _ = struck("Rahu", 295.0)     # Dhanishta
    ketu, _ = struck("Ketu", 115.0)     # Ashlesha
    mars, _ = struck("Mars", 190.0)     # Swati
    assert D.nakshatra28(190.0)[0] == "Swati"
    assert "Nanda" in sat and "Nanda" in rahu and "Nanda" in ketu
    assert "Sagittarius" in sat and "Sagittarius" in mars   # 5th house of power struck by Mars and Saturn


def test_classical_single_front_only_far_end_and_sides_skip_tithi_cells():
    # Dhanishta SE diagonal passes the Rikta and Nanda cells in the full line
    full = E.raw_lines("Dhanishta")["lines"]["left"]
    assert any(D.GRID_TOKENS[r][c][0] == "tithi" for r, c in full)
    _, pc = struck("Sun", 295.0, "mean", "classical_single")
    assert pc["directions"] == {"left": True}
    assert not any("Rikta" in x or "Nanda" in x for x in pc["lines"]["left"]["struck"])
    _, pc2 = struck("Sun", 295.0, "mean", "classical_single", sides_include_tithi_vara=True)
    assert any("Rikta" in x for x in pc2["lines"]["left"]["struck"])


def test_direction_table_per_school():
    f = E.directions_for
    assert f("Saturn", "retrograde", "classical_single") == {"right": True}
    assert f("Mars", "swift", "classical_single") == {"left": True}
    assert f("Jupiter", "mean", "classical_single") == {"front": True}
    assert f("Sun", "mean", "classical_single") == {"left": True} and f("Moon", "mean", "classical_single") == {"left": True}
    assert f("Rahu", "retrograde", "classical_single") == {"right": True} and f("Ketu", "retrograde", "classical_single") == {"right": True}
    assert set(f("Venus", "mean", "all_three")) == {"front", "left", "right"}
    p = f("Saturn", "retrograde", "predominance")
    assert p == {"front": False, "left": False, "right": True}
    assert "right" not in f("Sun", "mean", "predominance") and "left" not in f("Rahu", "retrograde", "predominance")
    with pytest.raises(E.SBCError):
        f("Sun", "mean", "nope")


def test_corner_vowel_zones():
    for vow, z in D.CORNER_ZONES.items():
        assert E.pierce("Mars", (z["from"] + z["to"]) / 2, "mean")["corner_vowel"] == vow
    assert E.pierce("Mars", 10.0, "mean")["corner_vowel"] is None
    assert E.pierce("Mars", 25.0, "mean")["corner_vowel"] == "अ"          # last quarter of Bharani
    assert E.pierce("Mars", 28.0, "mean")["corner_vowel"] == "अ"          # first quarter of Krittika
    assert E.pierce("Mars", 291.0, "mean")["corner_vowel"] == "ई"         # last pada of Shravana
    assert E.pierce("Mars", 295.0, "mean")["corner_vowel"] == "ई"         # first pada of Dhanishta


def test_extra_letters_by_nakshatra():
    assert E.pierce("Mars", 6 * 360 / 27 + 1, "mean")["extra_letters"] == []  # Punarvasu: none
    assert E.pierce("Mars", 5 * 360 / 27 + 1, "mean")["extra_letters"] == ["घ", "छ", "ङ", "त्र"]          # Ardra
    assert "ण" in E.pierce("Mars", 12 * 360 / 27 + 1, "mean")["extra_letters"]                            # Hasta
    assert "ध" in E.pierce("Mars", 19 * 360 / 27 + 1, "mean")["extra_letters"]                            # Purva Ashadha
    assert "झ" in E.pierce("Mars", 25 * 360 / 27 + 1, "mean")["extra_letters"]                            # Uttara Bhadrapada
