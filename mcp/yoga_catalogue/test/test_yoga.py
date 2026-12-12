"""Offline tests for the Yoga Catalogue MCP server (engine + the real FastMCP server object, in-process).

Run:  python mcp/yoga_catalogue/test/test_yoga.py        (or: pytest mcp/yoga_catalogue/test)
"""

import asyncio
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yoga_engine as eng  # noqa: E402
from yoga_data import GOALS, LEVELS, POSES, SEQUENCES  # noqa: E402


class DataIntegrity(unittest.TestCase):
    def test_slugs_unique_and_references_resolve(self):
        slugs = {p.slug for p in POSES}
        self.assertEqual(len(slugs), len(POSES))
        for p in POSES:
            for c in p.counterposes:
                self.assertIn(c, slugs, f"{p.slug} -> {c}")
            self.assertTrue(p.cautions, f"{p.slug} needs at least one caution")
            self.assertTrue(p.steps and p.benefits)
        for s in SEQUENCES:
            for slug, secs, _ in s.steps:
                self.assertIn(slug, slugs, f"{s.slug} -> {slug}")
                self.assertGreater(secs, 0)

    def test_enums_valid(self):
        from yoga_data import CATEGORIES
        for p in POSES:
            self.assertIn(p.category, CATEGORIES)
            self.assertIn(p.difficulty, LEVELS)
            self.assertTrue(set(p.goals) <= set(GOALS), p.slug)


class EngineTests(unittest.TestCase):
    def test_get_pose_resolution(self):
        for q, slug in [("downward-dog", "downward-dog"), ("Downward-Facing Dog", "downward-dog"),
                        ("Adho Mukha Svanasana", "downward-dog"), ("down dog", "downward-dog"),
                        ("child's pose", "childs-pose"), ("Vrksasanaa", "tree"),
                        ("Tadasana", "mountain"), ("shavasana", "savasana")]:
            with self.subTest(q=q):
                self.assertEqual(eng.get_pose(q).slug, slug)

    def test_get_pose_errors(self):
        with self.assertRaises(eng.CatalogueError):
            eng.get_pose("")
        with self.assertRaisesRegex(eng.CatalogueError, "No pose found"):
            eng.get_pose("zzzzqqq")

    def test_list_filters(self):
        self.assertTrue(all(p["difficulty"] == "advanced" for p in eng.list_poses(difficulty="advanced")))
        self.assertEqual({p["category"] for p in eng.list_poses(category="balance")}, {"balance"})
        self.assertTrue(all("hips" in " ".join(p["focus"]) for p in eng.list_poses(focus="hips")))
        self.assertEqual(len(eng.list_poses(limit=3)), 3)
        self.assertTrue(eng.list_poses(category="Hip Opener"))
        self.assertTrue(eng.list_poses(goal="sleep"))
        for bad in ({"category": "nonsense"}, {"difficulty": "expert"}, {"goal": "bogus"}):
            with self.subTest(bad=bad), self.assertRaises(eng.CatalogueError):
                eng.list_poses(**bad)

    def test_search(self):
        res = eng.search_poses("tight hips", 6)
        self.assertTrue({"garland", "butterfly", "happy-baby"} <= {r["slug"] for r in res})
        scores = [r["score"] for r in res]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(eng.search_poses("downward")[0]["slug"], "downward-dog")
        self.assertEqual(eng.search_poses("zzzzqq"), [])
        for bad in ("   ", "!!!"):
            with self.assertRaises(eng.CatalogueError):
                eng.search_poses(bad)

    def test_counterposes_and_categories(self):
        self.assertEqual([p["slug"] for p in eng.counterposes("headstand")["counterposes"]], ["childs-pose"])
        self.assertEqual(eng.counterposes("savasana")["counterposes"], [])
        r = eng.list_categories()
        self.assertEqual(r["total_poses"], len(POSES))
        self.assertEqual(sum(r["categories"].values()), len(POSES))

    def test_sequences(self):
        self.assertEqual(len(eng.list_sequences()), len(SEQUENCES))
        self.assertTrue(all("sleep" in s["goals"] for s in eng.list_sequences(goal="sleep")))
        self.assertEqual(eng.get_sequence("Evening Wind-Down")["steps"][-1]["slug"], "savasana")
        self.assertEqual(eng.get_sequence("sun-salutation-a")["pose_count"], 11)
        with self.assertRaises(eng.CatalogueError):
            eng.get_sequence("nope")

    def test_build_sequence_all_combinations(self):
        rank = {l: i for i, l in enumerate(LEVELS)}
        by_slug = {p.slug: p for p in POSES}
        order = {"warmup": 0, "main": 1, "cooldown": 2, "final": 3}
        calming = {"relax", "sleep", "stress_relief"}
        for goal in GOALS:
            for level in LEVELS:
                for minutes in (10, 20, 45, 60):
                    with self.subTest(goal=goal, level=level, minutes=minutes):
                        r = eng.build_sequence(goal, level, minutes)
                        slugs = [s["slug"] for s in r["steps"]]
                        self.assertEqual(slugs[-1], "savasana")
                        self.assertGreaterEqual(len(slugs), 3)
                        self.assertEqual(len(slugs), len(set(slugs)))
                        self.assertTrue(all(rank[by_slug[s].difficulty] <= rank[level] for s in slugs))
                        phases = [order[s["phase"]] for s in r["steps"]]
                        self.assertEqual(phases, sorted(phases))
                        self.assertLessEqual(abs(r["estimated_minutes"] - minutes), max(3, minutes * 0.35))
                        if goal in calming:  # calming practices never include energizing work
                            for s in slugs:
                                p = by_slug[s]
                                self.assertTrue(goal in p.goals or "energize" not in p.goals, s)

    def test_build_sequence_validation(self):
        for kwargs in ({"goal": ""}, {"goal": "bogus"}, {"goal": "relax", "duration_minutes": 2},
                       {"goal": "relax", "duration_minutes": 200}, {"goal": "relax", "duration_minutes": "abc"},
                       {"goal": "relax", "level": "pro"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(eng.CatalogueError):
                eng.build_sequence(**kwargs)


class ServerObject(unittest.TestCase):
    """Uses the real mcp SDK (FastMCP) in-process; try_client.py covers the wire protocol."""

    @classmethod
    def setUpClass(cls):
        from yoga_server import mcp
        cls.mcp = mcp

    def test_registration(self):
        tools = {t.name for t in asyncio.run(self.mcp.list_tools())}
        self.assertEqual(tools, {"list_categories", "list_poses", "search_poses", "get_pose",
                                 "get_counterposes", "list_sequences", "get_sequence", "build_practice"})
        templates = {t.uriTemplate for t in asyncio.run(self.mcp.list_resource_templates())}
        self.assertEqual(templates, {"yoga://pose/{slug}", "yoga://sequence/{slug}"})
        resources = {str(r.uri) for r in asyncio.run(self.mcp.list_resources())}
        self.assertEqual(resources, {"yoga://poses", "yoga://sequences"})
        self.assertEqual({p.name for p in asyncio.run(self.mcp.list_prompts())}, {"plan_practice"})

    def test_tool_schemas_have_descriptions(self):
        for t in asyncio.run(self.mcp.list_tools()):
            self.assertTrue(t.description, t.name)

    def test_call_tool_and_errors(self):
        out = asyncio.run(self.mcp.call_tool("get_pose", {"name": "Adho Mukha Svanasana"}))
        text = json.dumps(out, default=lambda o: getattr(o, "text", str(o)))
        self.assertIn("downward-dog", text)
        with self.assertRaises(Exception) as cm:
            asyncio.run(self.mcp.call_tool("get_pose", {"name": "zzz not a pose zzz"}))
        self.assertIn("No pose found", str(cm.exception))

    def test_resources(self):
        def read(uri):
            return "".join(c.content for c in asyncio.run(self.mcp.read_resource(uri)))
        self.assertEqual(len(json.loads(read("yoga://poses"))), len(POSES))
        self.assertEqual(json.loads(read("yoga://pose/tree"))["sanskrit"], "Vrksasana")
        self.assertEqual(len(json.loads(read("yoga://sequences"))), len(SEQUENCES))
        self.assertEqual(json.loads(read("yoga://sequence/back-care"))["slug"], "back-care")

    def test_prompt(self):
        res = asyncio.run(self.mcp.get_prompt("plan_practice", {"goal": "strength", "limitations": "sore wrists"}))
        self.assertIn("sore wrists", res.messages[0].content.text)


if __name__ == "__main__":
    unittest.main(verbosity=1)
