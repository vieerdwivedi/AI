"""Data integrity: tables are complete, consistent and cross-checked against each other."""
import lk_data as D
import lk_knowledge as K
import lk_search as S


def test_planet_tables_complete():
    for table in (D.FRIENDSHIP, D.PAKKA_GHAR, D.EXALTED, D.DEBILITATED, D.PLANET_INFO, D.HINDI, K.REMEDY_THEMES):
        assert set(table) == set(D.PLANETS)


def test_friendship_partitions_the_other_eight():
    for p, row in D.FRIENDSHIP.items():
        groups = row["friends"] + row["enemies"] + row["neutral"]
        assert len(groups) == len(set(groups)) == 8, p
        assert set(groups) == set(D.PLANETS) - {p}, p


def test_friendship_known_one_sided_entries():
    # documented one-sided relations (Lesson 2): Mercury sees Moon as enemy while Moon counts Mercury a friend
    assert "Moon" in D.FRIENDSHIP["Mercury"]["enemies"]
    assert "Mercury" in D.FRIENDSHIP["Moon"]["friends"]
    assert "Venus" in D.FRIENDSHIP["Sun"]["enemies"] and "Sun" in D.FRIENDSHIP["Venus"]["enemies"]


def test_houses_ranges():
    for table in (D.PAKKA_GHAR, D.EXALTED, D.DEBILITATED, D.EXALTED_ALT):
        for p, hs in table.items():
            assert hs and all(1 <= h <= 12 for h in hs), p
    assert sorted(D.HOUSE_SIGN) == list(range(1, 13)) == sorted(D.HOUSE_LORD) == sorted(D.HOUSE_THEMES) == sorted(D.AWAKENING_PLANET)
    assert D.HOUSE_SIGN[1] == "Aries" and D.HOUSE_SIGN[12] == "Pisces"


def test_kaal_purush_lords_follow_sign_rulership():
    assert D.HOUSE_LORD[1][0] == "Mars" and D.HOUSE_LORD[8][0] == "Mars"
    assert D.HOUSE_LORD[2][0] == D.HOUSE_LORD[7][0] == "Venus"
    assert D.HOUSE_LORD[3][0] == D.HOUSE_LORD[6][0] == "Mercury"
    assert D.HOUSE_LORD[4] == ["Moon"] and D.HOUSE_LORD[5] == ["Sun"]
    assert D.HOUSE_LORD[9][0] == D.HOUSE_LORD[12][0] == "Jupiter"
    assert D.HOUSE_LORD[10][0] == D.HOUSE_LORD[11][0] == "Saturn"


def test_exaltation_and_debilitation_are_opposite_houses_for_classical_seven():
    for p in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]:
        assert (D.EXALTED[p][0] + 6 - 1) % 12 + 1 == D.DEBILITATED[p][0], p


def test_cycle_is_35_years_and_matches_fruition_ages():
    assert sum(y for _, y in D.CYCLE_35) == 35
    assert [p for p, _ in D.CYCLE_35] == ["Saturn", "Rahu", "Ketu", "Jupiter", "Sun", "Moon", "Venus", "Mars", "Mercury"]
    start = 0
    for planet, years in D.CYCLE_35:
        first = start + 1
        expected = first if first >= 16 else first + 35  # Saturn/Rahu/Ketu slots come before 16, so they awaken in the second cycle
        assert D.FRUITION_AGES[planet][0] == expected, planet
        assert D.FRUITION_AGES[planet][1] >= expected
        start += years
    assert D.FRUITION_AGES["Saturn"][0] == 36 and D.FRUITION_AGES["Rahu"][0] == 42 and D.FRUITION_AGES["Ketu"][0] == 48


def test_rin_rules_valid():
    ids = [r["id"] for r in D.RIN_RULES]
    assert len(ids) == len(set(ids)) == 9
    for r in D.RIN_RULES:
        assert r["planet"] in D.PLANETS and set(r["trigger"]) <= set(D.PLANETS)
        assert r["houses"] and all(1 <= h <= 12 for h in r["houses"])
        assert r["tier"] in ("B", "C", "V")


def test_rin_trigger_planets_are_not_friends_of_owner_for_core_rules():
    """The mechanism read in sources: a debt forms when planets hostile to the debt's planet sit in its houses."""
    for rid in ("pitru", "stri", "ajanma"):
        r = next(x for x in D.RIN_RULES if x["id"] == rid)
        for t in r["trigger"]:
            if rid == "pitru":
                assert t in D.FRIENDSHIP["Jupiter"]["enemies"] or t == "Rahu"
            if rid == "stri":
                assert t in D.FRIENDSHIP["Venus"]["enemies"]


def test_masnui_pairs_valid_and_unique():
    seen = set()
    for m in D.MASNUI:
        a, b = m["pair"]
        assert a in D.PLANETS and b in D.PLANETS and a != b
        key = frozenset(m["pair"])
        assert key not in seen
        seen.add(key)


def test_drishti_rows_and_sleep_targets_consistent():
    for r in D.DRISHTI_ROWS:
        assert 1 <= r["from"] <= 12 and all(1 <= t <= 12 for t in r["to"]) and r["strength"] in (25, 50, 100)
    for h, ts in D.SLEEP_TARGETS.items():
        assert 1 <= h <= 12 and all(1 <= t <= 12 for t in ts)
    for r in D.DRISHTI_ROWS:
        assert D.SLEEP_TARGETS[r["from"]] == r["to"]


def test_history_volumes():
    assert [v["year"] for v in K.HISTORY["volumes"]] == [1939, 1940, 1941, 1942, 1952]


def test_glossary_concepts_sources_present():
    for t in ("teva", "kaal purush", "pakka ghar", "rin", "soya hua grah", "masnui grah", "grahphal", "rashiphal", "varshphal"):
        assert t in K.GLOSSARY and len(K.GLOSSARY[t]) > 30
    for c in K.CONCEPTS.values():
        assert c["body"] and c["title"]
    assert len({s["id"] for s in K.SOURCES}) == len(K.SOURCES) >= 10
    assert K.LIMITS and any("varshphal" in l.lower() for l in K.LIMITS)


def test_remedy_themes_are_marked_and_safe():
    banned = ("sacrifice", "kill", "harm an", "poison", "blood")
    for p, items in K.REMEDY_THEMES.items():
        assert len(items) >= 3
        for theme, origin in items:
            assert origin in ("read", "recalled")
            assert not any(b in theme.lower() for b in banned), theme
    assert "never harm" in K.REMEDY_DISCLAIMER.lower()


def test_search_finds_core_topics():
    assert S.search("pitru debt ancestors")["results"][0]["id"] == "pitru"
    assert any(r["id"] == "masnui grah" for r in S.search("artificial planet")["results"])
    assert S.search("roop chand joshi author")["results"]
    assert S.search("")["results"] == []
    assert all(r["kind"] == "rin" for r in S.search("debt", kinds=["rin"])["results"])
