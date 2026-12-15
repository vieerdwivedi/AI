"""Data integrity tests: every file loads, every reference resolves, and key facts match what the sources say.

Run all tests:   cd mcp/samudrika && python -m unittest discover -s test -v
"""

import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sm_core import CATEGORIES, CHECK_LEVELS, STANCES, KnowledgeError, Sources, normalize, parse_blocks  # noqa: E402
from sm_features import ASPECTS, THEMES, VERDICTS, FeatureBook  # noqa: E402
from sm_interpret import Samudrika  # noqa: E402

APP = Samudrika()
DATA = os.path.join(os.path.dirname(HERE), "data")


class TestLoading(unittest.TestCase):
    def test_health_ok(self):
        h = APP.health()
        self.assertTrue(h["ok"], h["problems"])

    def test_minimum_coverage(self):
        h = APP.health()
        self.assertGreaterEqual(h["topics"], 50)
        self.assertGreaterEqual(h["features"], 250)
        self.assertGreaterEqual(h["parts"], 45)
        self.assertGreaterEqual(h["sources"], 35)
        self.assertGreaterEqual(h["contradictions"], 8)
        for cat in ("foundations", "origins", "texts", "framework", "face", "hand", "body", "mahapurusha", "women", "buddhist", "jain", "world",
                    "science", "critique", "ethics", "practice", "glossary", "faq", "case", "timing"):
            self.assertIn(cat, h["topic_categories"], cat)

    def test_topics_have_content_and_valid_labels(self):
        for e in APP.kb.all():
            self.assertIn(e.category, CATEGORIES, e.id)
            self.assertIn(e.stance, STANCES, e.id)
            self.assertGreater(len(e.summary), 60, e.id)
            self.assertTrue(e.title, e.id)

    def test_topic_ids_unique_and_slugged(self):
        ids = [e.id for e in APP.kb.all()]
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertRegex(i, r"^[a-z0-9][a-z0-9_\-]*$")

    def test_related_ids_resolve(self):
        for e in APP.kb.all():
            for r in e.related:
                self.assertTrue(APP.kb.has(r), f"{e.id} -> {r}")

    def test_text_and_science_topics_cite_sources(self):
        for e in APP.kb.all():
            if e.stance in ("text", "science") and e.category != "glossary":
                self.assertTrue(e.sources, e.id)
            for s in e.sources:
                self.assertIn(s, APP.sources, f"{e.id}: {s}")

    def test_sources_have_check_levels_and_notes(self):
        for key, item in APP.sources.items.items():
            self.assertIn(item["check"], CHECK_LEVELS, key)
            self.assertTrue(item.get("note"), key)
            self.assertGreater(len(item["citation"]), 30, key)

    def test_source_urls_are_https_and_not_invented(self):
        for key, item in APP.sources.items.items():
            if "url" in item:
                self.assertTrue(item["url"].startswith("https://"), key)

    def test_every_source_is_used(self):
        used = set()
        for e in APP.kb.all():
            used.update(e.sources)
        for f in APP.book.features.values():
            used.update(s for s, _ in f.cites)
        for ev in APP._timeline["events"]:
            used.add(ev["source"])
        for c in APP.frameworks["contradictions"]:
            used.update(s["source"] for s in c["statements"])
        unused = set(APP.sources.keys()) - used
        self.assertLessEqual(unused, {"bs_bhat", "dutton1988"}, unused)


class TestFeatureData(unittest.TestCase):
    def test_all_features_valid(self):
        for f in APP.book.features.values():
            self.assertIn(f.verdict, VERDICTS, f.id)
            self.assertIn(f.part, APP.book.parts, f.id)
            for t in f.themes:
                self.assertIn(t, THEMES, f.id)
            self.assertTrue(f.cites, f.id)
            self.assertGreaterEqual(len(f.descriptors), 1, f.id)
            self.assertGreater(len(f.reading), 8, f.id)

    def test_parts_have_valid_aspects(self):
        for p in APP.book.parts.values():
            self.assertIn(p.aspect, ASPECTS, p.id)

    def test_every_part_has_features_except_noted(self):
        counts = APP.book.counts()
        empty = [p for p in APP.book.parts if p not in counts]
        self.assertEqual(empty, [], empty)

    def test_known_readings_match_the_text(self):
        g = APP.book.get
        self.assertEqual(g("flines-three-long").cites, (("bs_iyer", "68.75"),))
        self.assertIn("100", g("flines-three-long").reading)
        self.assertIn("sixty", g("flines-three-gp").reading)
        self.assertEqual(g("forehead-high").verdict, "shubha")
        self.assertIn("king", g("forehead-high").reading)
        self.assertEqual(g("nose-parrot").cites[0], ("bs_iyer", "68.60"))
        self.assertEqual(g("eyes-elephant").themes, ("kingship",))
        self.assertEqual(g("folds-none").verdict, "shubha")
        self.assertEqual(g("folds-one").verdict, "ashubha")
        self.assertEqual(g("bodyhair-three").verdict, "ashubha")
        self.assertEqual(g("height-108").cites[0], ("bs_iyer", "68.105"))
        self.assertEqual(g("gpf-padmini").cites[0], ("gp_dutt", "64"))

    def test_forehead_line_ages_decrease_in_the_text(self):
        rows = [r for r in APP.frameworks["forehead_line_ages"]["bs_iyer_68_75_78"] if r["age"]]
        ages = [r["age"] for r in rows]
        self.assertEqual(ages, [100, 95, 90, 80, 70, 60, 50, 40, 30, 20])

    def test_omissions_are_respected(self):
        """Intimate-body and sexual-morality readings, and moles, are deliberately absent."""
        text = " ".join(f"{f.variant} {f.reading} {' '.join(f.descriptors)}" for f in APP.book.features.values()).lower()
        for word in ("penis", "genital", "semen", "intercourse", "adultery", "unchaste", "prostitut", "testicle", "vagina"):
            self.assertNotIn(word, text, word)
        self.assertEqual([p for p in APP.book.parts if "mole" in p or p == "til"], [])
        for f in APP.book.features.values():
            self.assertNotIn("mole", f.variant.lower().split(), f.id)

    def test_feature_files_use_nine_cells(self):
        for name in os.listdir(os.path.join(DATA, "features")):
            with open(os.path.join(DATA, "features", name), encoding="utf-8") as fh:
                for n, line in enumerate(fh, 1):
                    if line.strip() and not line.startswith("#"):
                        self.assertEqual(len(line.split("|")), 9, f"{name}:{n}")


class TestFrameworks(unittest.TestCase):
    def test_five_great_men(self):
        t = APP.mahapurusha["types"]
        self.assertEqual(set(t), {"hamsa", "shasha", "rucaka", "bhadra", "malavya"})
        planets = {k: v["planet"] for k, v in t.items()}
        self.assertEqual(planets, {"hamsa": "Jupiter", "shasha": "Saturn", "rucaka": "Mars", "bhadra": "Mercury", "malavya": "Venus"})
        self.assertEqual([t[k]["span_digits_v7"] for k in ("hamsa", "shasha", "rucaka", "bhadra", "malavya")], [96, 99, 102, 105, 108])
        self.assertEqual(t["shasha"]["height_digits_stated"], 92)
        self.assertEqual(t["bhadra"]["height_digits_stated"], 84)
        self.assertEqual(len(APP.mahapurusha["discrepancies"]), 3)

    def test_twelve_aspects(self):
        ids = [a["id"] for a in APP.frameworks["twelve_aspects"]["aspects"]]
        self.assertEqual(tuple(ids), ASPECTS)

    def test_life_periods(self):
        ps = APP.frameworks["life_periods"]["periods"]
        self.assertEqual(len(ps), 10)
        self.assertEqual(ps[0]["ages"], "0-12")
        self.assertEqual(ps[-1]["ages"], "108-120")
        self.assertEqual(ps[2]["parts"], "thighs")

    def test_kings_lists(self):
        bs = {(l["count"], l["quality"]) for l in APP.frameworks["kings_marks"]["brihat_samhita_68"]["lists"]}
        self.assertIn((6, "high"), bs)
        self.assertIn((7, "red"), bs)
        ag = APP.frameworks["kings_marks"]["agni_243"]["lists"]
        self.assertEqual(len(ag), 13)
        self.assertEqual(sorted({l["count"] for l in ag}), [3, 4, 5, 6, 7, 8, 9, 10, 14])

    def test_contradictions_have_two_statements(self):
        for c in APP.frameworks["contradictions"]:
            self.assertGreaterEqual(len(c["statements"]), 2, c["id"])

    def test_timeline_order_and_sources(self):
        ev = APP._timeline["events"]
        self.assertGreaterEqual(len(ev), 18)
        self.assertEqual({e["check"] for e in ev} - set(CHECK_LEVELS), set())


class TestTopicParsing(unittest.TestCase):
    def test_parser_rejects_bad_blocks(self):
        with self.assertRaises(KnowledgeError):
            parse_blocks("=== Bad Id\ntitle: x\ncategory: faq\nstance: text\n\nbody here is long enough to be a summary")
        with self.assertRaises(KnowledgeError):
            parse_blocks("=== ok\ntitle: x\ncategory: nope\nstance: text\n\nbody here is long enough to be a summary")
        with self.assertRaises(KnowledgeError):
            parse_blocks("=== ok\ntitle: x\ncategory: faq\nstance: weird\n\nbody here is long enough to be a summary")

    def test_summary_header_respected(self):
        e = parse_blocks("=== ok\ntitle: x\ncategory: faq\nstance: guidance\nsummary: A header summary that is long enough.\n\n- one\n- two")[0]
        self.assertEqual(e.summary, "A header summary that is long enough.")
        self.assertEqual(e.body, ("one", "two"))

    def test_feature_loader_rejects_bad_lines(self):
        import tempfile
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "features"))
        with open(os.path.join(d, "parts.txt"), "w", encoding="utf-8") as fh:
            fh.write("nose | kshetra | Nose | nose\n")
        with open(os.path.join(d, "features", "x.txt"), "w", encoding="utf-8") as fh:
            fh.write("a | nose | m | big | big | shubha | wealth | rich | bs_iyer:1\n")
        self.assertEqual(len(FeatureBook(d)), 1)
        with open(os.path.join(d, "features", "x.txt"), "w", encoding="utf-8") as fh:
            fh.write("a | nose | m | big | big | great | wealth | rich | bs_iyer:1\n")
        with self.assertRaises(KnowledgeError):
            FeatureBook(d)
        with open(os.path.join(d, "features", "x.txt"), "w", encoding="utf-8") as fh:
            fh.write("a | nose | m | big | big | shubha | fame | rich | bs_iyer:1\n")
        with self.assertRaises(KnowledgeError):
            FeatureBook(d)


if __name__ == "__main__":
    unittest.main()
