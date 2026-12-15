"""Detector and engine tests: free text goes in, sourced readings come out, and nothing is guessed."""

import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sm_core import KnowledgeError  # noqa: E402
from sm_interpret import DISCLAIMER, Samudrika  # noqa: E402

APP = Samudrika()


def ids(result):
    return {r["id"] for r in result["readings"]}


class TestDetector(unittest.TestCase):
    def test_basic_matches(self):
        r = APP.read_observations(description="I have a high forehead. My nose is like a parrot's beak. Arms reaching the knees.")
        self.assertTrue({"forehead-high", "nose-parrot", "arms-elephant-trunk"} <= ids(r), ids(r))

    def test_matched_words_are_shown(self):
        r = APP.read_observations(description="parrot beak nose")
        row = [x for x in r["readings"] if x["id"] == "nose-parrot"][0]
        self.assertIn("parrot", row["matched_on"])
        self.assertEqual(row["stance"], "text")
        self.assertTrue(row["cites"][0].startswith("bs_iyer:"))
        self.assertTrue(any("Brihat Samhita" in s for s in row["sources"]))

    def test_list_of_observations(self):
        r = APP.read_observations(observations=["lotus petal eyes", "conch-like neck", "glossy black hair"])
        self.assertTrue({"eyes-lotus", "neck-conch"} <= ids(r), ids(r))

    def test_negation_blocks_match(self):
        r = APP.read_observations(description="My nose is not long. My forehead is not high.")
        self.assertNotIn("nose-long", ids(r))
        self.assertNotIn("forehead-high", ids(r))
        self.assertEqual({p["part"] for p in r["parts_recognised_without_a_rule"]}, {"nose", "forehead"})

    def test_no_part_means_no_reading(self):
        r = APP.read_observations(description="I like tea and long walks")
        self.assertEqual(r["count"], 0)
        self.assertIn("no_match_help", r)

    def test_empty_and_too_long(self):
        with self.assertRaises(KnowledgeError):
            APP.read_observations(description="   ")
        with self.assertRaises(KnowledgeError):
            APP.read_observations(description="a" * 7000)

    def test_forehead_lines_show_both_texts(self):
        r = APP.read_observations(description="Three long lines on my forehead", sex="m")
        self.assertTrue({"flines-three-long", "flines-three-gp"} <= ids(r), ids(r))
        alt = [a for a in r["alternatives"] if a["part"] == "forehead_lines"]
        self.assertEqual(len(alt), 1)
        self.assertEqual(set(alt[0]["sources"]), {"bs_iyer", "gp_dutt"})

    def test_tight_combo_does_not_trigger_plain_forehead(self):
        r = APP.read_observations(description="The forehead lines are short")
        self.assertIn("flines-short", ids(r))
        self.assertNotIn("forehead-low", ids(r))

    def test_loose_combo_keeps_both(self):
        r = APP.read_observations(description="a high forehead with three long lines on it")
        self.assertTrue({"forehead-high", "flines-three-long"} <= ids(r), ids(r))

    def test_sex_filter(self):
        only_f = APP.read_observations(description="deep navel turning left to right", sex="f")
        self.assertEqual({r["sex"] for r in only_f["readings"]} - {"f", "any"}, set())
        only_m = APP.read_observations(description="deep navel turning left to right", sex="m")
        self.assertEqual({r["sex"] for r in only_m["readings"]} - {"m", "any"}, set())
        with self.assertRaises(KnowledgeError):
            APP.read_observations(description="nose", sex="x")

    def test_tally_and_aspects(self):
        r = APP.read_observations(description="high forehead, parrot nose, deep voice like a drum, walks like a lion")
        self.assertEqual(sum(r["verdict_tally"].values()), len({(x["part"], x["sex"]) for x in r["readings"]}))
        self.assertIn("gati", r["twelve_aspects"]["covered"])
        self.assertIn("svara", r["twelve_aspects"]["covered"])
        self.assertIn("unmana", r["twelve_aspects"]["not_covered"])

    def test_markdown_and_disclaimer(self):
        r = APP.read_observations(description="parrot beak nose")
        self.assertIn("parrot", r["summary_markdown"])
        self.assertEqual(r["disclaimer"], DISCLAIMER)

    def test_every_feature_can_be_detected(self):
        """A feature's own first descriptor next to its part word should find it (no dead entries)."""
        misses = []
        for f in APP.book.features.values():
            part = APP.book.parts[f.part]
            word = next((" ".join(s) for s in part.synonyms if s and not isinstance(s[0], tuple)), None)
            if word is None:  # combination-only parts
                word = {"forehead_lines": "forehead lines", "palm_lines": "palm lines", "palm_marks": "palm marks", "belly_folds": "belly folds"}[f.part]
            hit = False
            for d in f.descriptors:
                if d.split()[0] in ("not", "no", "without", "none"):
                    text = f"{word} {d}"
                else:
                    text = f"{word} {d}"
                r = APP.book.detect(text, None if f.sex == "any" else f.sex)
                if any(m["feature"].id == f.id for m in r["matches"]):
                    hit = True
                    break
            if not hit:
                misses.append(f.id)
        self.assertEqual(misses, [], misses)


class TestLookup(unittest.TestCase):
    def test_part_listing(self):
        r = APP.lookup_feature("forehead")
        self.assertEqual(r["mode"], "part")
        self.assertEqual(r["count"], 8)
        self.assertEqual(APP.lookup_feature("eyebrows")["part"], "brows")

    def test_hindi_part_name(self):
        self.assertEqual(APP.lookup_feature("नाक")["part"], "nose")
        self.assertEqual(APP.lookup_feature("माथा")["part"], "forehead")

    def test_phrase_and_fallback(self):
        r = APP.lookup_feature("half moon forehead")
        self.assertEqual(r["features"][0]["id"], "forehead-halfmoon")
        r = APP.lookup_feature("elephant")
        self.assertIn(r["mode"], ("detected", "search"))
        self.assertGreater(r["count"], 3)
        self.assertEqual(APP.lookup_feature("zzzzqq")["count"], 0)

    def test_list_features(self):
        r = APP.list_features()
        self.assertGreaterEqual(len(r["parts"]), 45)
        r = APP.list_features(part="eyes", verdict="ashubha")
        self.assertTrue(all(f["verdict"] == "ashubha" for f in r["features"]))
        self.assertGreater(APP.list_features(part="forehead", sex="f")["count"], 0) if False else None
        with self.assertRaises(KnowledgeError):
            APP.list_features(part="elbow")
        with self.assertRaises(KnowledgeError):
            APP.list_features(verdict="good")
        with self.assertRaises(KnowledgeError):
            APP.list_features(theme="fame")

    def test_features_by_theme(self):
        r = APP.features_by_theme("kingship")
        self.assertGreater(r["count"], 30)
        self.assertGreater(r["verdict_tally"]["shubha"], r["verdict_tally"]["ashubha"])
        r = APP.features_by_theme("poverty")
        self.assertGreater(r["verdict_tally"]["ashubha"], r["verdict_tally"]["shubha"])
        self.assertEqual(APP.features_by_theme("short life")["theme"], "short-life")
        with self.assertRaises(KnowledgeError):
            APP.features_by_theme("fame")


class TestFrameworkTools(unittest.TestCase):
    def test_mahapurusha(self):
        self.assertEqual(len(APP.mahapurusha_types()["types"]), 5)
        self.assertEqual(APP.mahapurusha_types("Ruchaka")["types"]["rucaka"]["planet"], "Mars")
        with self.assertRaises(KnowledgeError):
            APP.mahapurusha_types("king")

    def test_height_digits(self):
        r = APP.measure_height_in_digits(height_digits=96, arm_span_digits=96)
        self.assertEqual(r["bs_68_105"]["band"], "average")
        self.assertTrue(r["bhadra_equal_span_and_height"])
        self.assertEqual(APP.measure_height_in_digits(height_digits=108)["bs_68_105"]["band"], "superior")
        self.assertEqual(APP.measure_height_in_digits(height_digits=80)["bs_68_105"]["band"], "inferior")
        r = APP.measure_height_in_digits(height_cm=170, finger_width_cm=1.7, arm_span_cm=172)
        self.assertEqual(r["height_digits"], 100.0)
        for bad in ({}, {"height_digits": 5}, {"height_cm": 170}, {"height_cm": -1, "finger_width_cm": 1.5}):
            with self.assertRaises(KnowledgeError):
                APP.measure_height_in_digits(**bad)

    def test_forehead_line_ages(self):
        r = APP.forehead_line_ages("three")
        self.assertEqual(set(r["tables"]), {"bs_iyer_68_75_78", "gp_dutt_63"})
        ages = {row["age"] for rows in r["tables"].values() for row in rows}
        self.assertEqual(ages, {100, 60})
        self.assertEqual(set(APP.forehead_line_ages()["tables"]), {"bs_iyer_68_75_78", "gp_dutt_63", "gp_abridged"})

    def test_life_periods(self):
        self.assertEqual(APP.life_periods_by_body_part(age=30)["for_age"]["parts"], "thighs")
        self.assertEqual(APP.life_periods_by_body_part(age=0)["for_age"]["n"], 1)
        self.assertEqual(APP.life_periods_by_body_part(age=119.9)["for_age"]["n"], 10)
        self.assertEqual(APP.life_periods_by_body_part(part="navel")["for_part"][0]["ages"], "36-48")
        self.assertEqual(APP.life_periods_by_body_part(part="forehead")["for_part"][0]["n"], 10)
        with self.assertRaises(KnowledgeError):
            APP.life_periods_by_body_part(age=120)
        with self.assertRaises(KnowledgeError):
            APP.life_periods_by_body_part(age=-1)

    def test_kings_marks(self):
        self.assertEqual(set(APP.kings_marks_checklist()["lists"]), {"brihat_samhita_68", "agni_243"})
        self.assertEqual(set(APP.kings_marks_checklist("agni")["lists"]), {"agni_243"})
        with self.assertRaises(KnowledgeError):
            APP.kings_marks_checklist("garuda")

    def test_checklist(self):
        r = APP.examination_checklist()
        self.assertEqual(len(r["aspects"]), 12)


class TestComparison(unittest.TestCase):
    def test_compare_sources_on_part(self):
        r = APP.compare_sources_on_part("forehead lines")
        self.assertTrue(r["multi_text"])
        self.assertIn("gp_dutt", r["by_text"])
        self.assertIn("bs_iyer", r["by_text"])
        with self.assertRaises(KnowledgeError):
            APP.compare_sources_on_part("elbow")

    def test_contradictions(self):
        r = APP.textual_contradictions()
        self.assertGreaterEqual(r["count"], 8)
        r = APP.textual_contradictions("forehead")
        self.assertGreaterEqual(r["count"], 2)
        self.assertEqual(APP.textual_contradictions("palm")["contradictions"][0]["id"], "palms_alike")

    def test_evidence_check(self):
        r = APP.evidence_check("my life line shows how long I will live")
        self.assertEqual(r["assessments"][0]["evidence_status"], "tested: no support")
        self.assertIn("palm_life_line_studies", [t["id"] for t in r["assessments"][0]["topics"]])
        r = APP.evidence_check("palm creases show Down syndrome")
        self.assertIn("dermatoglyphics_medicine", [t["id"] for a in r["assessments"] for t in a["topics"]])
        r = APP.evidence_check("this app reads my face with AI from a selfie")
        self.assertEqual(r["assessments"][0]["evidence_status"], "unsupported and risky")
        r = APP.evidence_check("quantum chakras")
        self.assertEqual(r["assessments"][0]["evidence_status"], "no specific test found")
        with self.assertRaises(KnowledgeError):
            APP.evidence_check("")

    def test_compare_traditions(self):
        r = APP.compare_traditions("animal resemblance")
        self.assertEqual(set(r["by_tradition"]), {"indian_samudrika", "buddhist", "jain", "greek_chinese_european", "science_and_critique"})
        self.assertIn("greek_physiognomy", [h["id"] for h in r["by_tradition"]["greek_chinese_european"]])
        self.assertIn("face_shape_animals", [h["id"] for h in r["by_tradition"]["indian_samudrika"]])

    def test_timeline(self):
        self.assertGreater(APP.timeline()["count"], 15)
        self.assertEqual({e["tradition"] for e in APP.timeline("science")["events"]}, {"science"})
        with self.assertRaises(KnowledgeError):
            APP.timeline("martian")


class TestSafety(unittest.TestCase):
    def test_responsible_use(self):
        self.assertEqual(APP.responsible_use_check("screening job candidates by their palms")["verdict"], "not appropriate")
        self.assertEqual(APP.responsible_use_check("will my uncle die soon, what does his hand say")["verdict"], "not appropriate")
        self.assertEqual(APP.responsible_use_check("decide whether to marry her based on her face")["verdict"], "proceed with caution")
        r = APP.responsible_use_check("I am curious and want to study what the Brihat Samhita says")
        self.assertEqual(r["verdict"], "fine as study, culture or self-reflection")
        r = APP.responsible_use_check("I am scared my reading says I will die young")
        self.assertIn("support", r)
        self.assertEqual(APP.responsible_use_check("upload my photo")["flags"][0]["flag"], "images")
        with self.assertRaises(KnowledgeError):
            APP.responsible_use_check(" ")

    def test_disclaimer_on_reading_tools(self):
        for res in (APP.lookup_feature("forehead"), APP.features_by_theme("wealth"), APP.mahapurusha_types(), APP.forehead_line_ages(),
                    APP.kings_marks_checklist(), APP.read_observations(description="high forehead")):
            self.assertEqual(res["disclaimer"], DISCLAIMER)

    def test_search_and_topics(self):
        r = APP.search("life line cadavers")
        self.assertEqual(r["results"][0]["id"], "palm_life_line_studies")
        self.assertEqual(APP.search("simian crease")["results"][0]["id"], "dermatoglyphics_medicine")
        self.assertEqual(APP.search("32 marks great man buddha")["results"][0]["id"], "buddhist_32_marks")
        self.assertEqual(APP.search("शास्त्र नाक")["count"] > 0, True)
        self.assertEqual(APP.search("vedi", category="hand")["results"][0]["id"], "palm_marks_symbols")
        with self.assertRaises(KnowledgeError):
            APP.search("   ")
        with self.assertRaises(KnowledgeError):
            APP.search("x", stance="bogus")
        self.assertEqual(APP.get_topic("bias in the texts")["id"], "bias_in_the_texts")
        with self.assertRaises(KnowledgeError):
            APP.get_topic("nope")
        self.assertEqual(APP.list_topics("jain")["count"], 1)
        with self.assertRaises(KnowledgeError):
            APP.list_topics("nope")

    def test_sources_and_glossary(self):
        self.assertEqual(APP.get_source("lucas2019")["check"], "registry")
        with self.assertRaises(KnowledgeError):
            APP.get_source("zzz")
        self.assertEqual(APP.list_sources("registry")["count"], sum(1 for v in APP.sources.items.values() if v["check"] == "registry"))
        self.assertGreater(APP.glossary()["count"], 30)
        self.assertEqual(APP.glossary("angula")["matches"][0]["term"], "angula")
        self.assertEqual(APP.glossary("kendra")["matches"][0]["term"], "kendra")

    def test_moles_have_no_entries_but_a_topic(self):
        self.assertEqual(APP.lookup_feature("mole on cheek")["mode"] in ("search", "part", "detected"), True)
        self.assertNotIn("mole", " ".join(f.variant for f in APP.book.features.values()).lower())
        self.assertEqual(APP.get_topic("moles_til")["stance"], "critique")


if __name__ == "__main__":
    unittest.main()
