"""The Samudrika engine: loads the knowledge base and implements every tool as a plain method returning JSON-ready data.

samudrika_server.py wraps these methods as MCP tools. Nothing here touches the network and nothing is stored.
"""

from __future__ import annotations

import json
import os
import re
from typing import Iterable, Optional

from sm_core import (CATEGORIES, CHECK_LEVELS, DATA_DIR, STANCES, KnowledgeBase, KnowledgeError, Sources, expand_devanagari,
                     load_topic_files, normalize)
from sm_features import ASPECTS, THEMES, VERDICTS, FeatureBook, tokens_of

DISCLAIMER = (
    "These are readings of what named traditional texts SAY about body marks. They are not predictions, diagnoses or advice. "
    "No good evidence shows that body marks reveal character, fortune or length of life, and the texts disagree with each other. "
    "Do not use them to judge a person, to vet a marriage partner, or for health, hiring or legal decisions."
)

STANCE_MEANING = {
    "text": "what a named classical text says (a paraphrase, not an endorsement)",
    "tradition": "a cultural or religious teaching, or popular practice",
    "claim": "something practitioners assert",
    "science": "a result or model from psychology, anthropology or medicine",
    "critique": "a sceptical or historical-critical point",
    "method": "a procedure (how to examine or measure)",
    "guidance": "safety or usage guidance written for this server",
    "legend": "a story about origins whose accuracy is not guaranteed",
    "mixed": "contains more than one of the above; read the details",
}


def _load_json(name: str) -> dict:
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as fh:
        return json.load(fh)


class Samudrika:
    TOOL_NAMES = (
        "samudrika_overview", "server_health", "list_topics", "get_topic", "search_knowledge", "list_sources", "get_source", "glossary",
        "lookup_feature", "list_features", "features_by_theme", "read_observations", "examination_checklist",
        "mahapurusha_types", "measure_height_in_digits", "forehead_line_ages", "life_periods_by_body_part", "kings_marks_checklist",
        "compare_sources_on_part", "textual_contradictions", "evidence_check", "compare_traditions", "responsible_use_check", "timeline",
    )

    def __init__(self) -> None:
        self.sources = Sources()
        self.kb = KnowledgeBase()
        self.kb.add(load_topic_files())
        self.book = FeatureBook()
        self.frameworks = _load_json("frameworks.json")
        self.mahapurusha = _load_json("mahapurusha.json")
        self._timeline = _load_json("timeline.json")

    # ------------------------------------------------------------------------------------------ health / overview
    def health(self) -> dict:
        problems = list(self.kb.validate(self.sources))
        problems = [p for p in problems if not any(f"related id {t!r}" in p for t in self.TOOL_NAMES)]
        problems += self.book.validate(self.sources)
        for key, item in self.sources.items.items():
            if item["check"] not in CHECK_LEVELS:
                problems.append(f"source {key}: bad check level")
        if len(self.mahapurusha.get("types", {})) != 5:
            problems.append("mahapurusha.json must hold exactly five types")
        for c in self.frameworks.get("contradictions", []):
            for s in c["statements"]:
                if s["source"] not in self.sources:
                    problems.append(f"contradiction {c['id']}: unknown source {s['source']!r}")
        for ev in self._timeline.get("events", []):
            if ev["source"] not in self.sources:
                problems.append(f"timeline: unknown source {ev['source']!r}")
        for e in self.kb.all():
            if e.stance in ("text", "science") and e.category != "glossary" and not e.sources:
                problems.append(f"topic {e.id}: stance {e.stance} but no sources")
        return {
            "ok": not problems, "problems": problems[:50], "server": "samudrika",
            "topics": len(self.kb), "topic_categories": self.kb.categories(),
            "features": len(self.book), "parts": len(self.book.parts), "features_by_part": self.book.counts(),
            "sources": len(self.sources.keys()), "tools": len(self.TOOL_NAMES),
            "mahapurusha_types": len(self.mahapurusha["types"]), "contradictions": len(self.frameworks["contradictions"]),
            "timeline_events": len(self._timeline["events"]),
        }

    def overview(self) -> dict:
        return {
            "name": "Samudrika",
            "what_it_covers": (
                "Samudrika Shastra, the Indian system of reading bodily marks (lakshana): the classical rules of the Brihat Samhita "
                "(chapters on men, the five great men and women), the Agni and Garuda Puranas, the Buddhist 32 marks of a Great Man, "
                "how the tradition compares with Greek physiognomy and modern palmistry, and what psychology and medicine say."
            ),
            "how_readings_are_labelled": STANCE_MEANING,
            "start_here": [
                "read_observations: describe features in plain words and get what the texts say about each (with sources).",
                "lookup_feature / list_features / features_by_theme: browse the feature dictionary.",
                "mahapurusha_types, measure_height_in_digits, forehead_line_ages, life_periods_by_body_part, kings_marks_checklist: the classical frameworks.",
                "compare_sources_on_part and textual_contradictions: see where the texts disagree.",
                "evidence_check, compare_traditions, responsible_use_check: science, other traditions and safe use.",
                "search_knowledge then get_topic for the long-form topics; list_sources and get_source for the bibliography.",
            ],
            "counts": {"topics": len(self.kb), "features": len(self.book), "sources": len(self.sources.keys())},
            "limits": [
                "Text descriptions only: the server never receives or analyses images.",
                "Nothing is stored and there are no network calls at run time.",
                "Readings of intimate body parts and sexual-morality or harm-to-relatives claims in the sources are not reproduced.",
                "Moles (til) have no entries: no mole readings were found in the chapters read.",
                "Verse numbers are Iyer's translation (ch. 68 men, 69 five great men, 70 women); other editions are one lower.",
            ],
            "disclaimer": DISCLAIMER,
        }

    # ------------------------------------------------------------------------------------------ knowledge base
    def list_topics(self, category: Optional[str] = None) -> dict:
        if category:
            if category not in CATEGORIES:
                raise KnowledgeError(f"unknown category {category!r}; choose from {', '.join(CATEGORIES)}")
            entries = self.kb.by_category(category)
        else:
            entries = self.kb.all()
        return {"count": len(entries), "categories": self.kb.categories(),
                "topics": [{"id": e.id, "title": e.title, "category": e.category, "stance": e.stance} for e in entries]}

    def get_topic(self, topic_id: str) -> dict:
        e = self.kb.get(topic_id)
        d = e.to_dict()
        d["stance_meaning"] = STANCE_MEANING[e.stance]
        d["source_details"] = [{"key": s, "short": self.sources.short(s), "check": self.sources.items[s]["check"]} for s in e.sources if s in self.sources]
        return d

    def search(self, query: str, category: Optional[str] = None, stance: Optional[str] = None, limit: int = 8) -> dict:
        if not (query or "").strip():
            raise KnowledgeError("query is empty")
        if category and category not in CATEGORIES:
            raise KnowledgeError(f"unknown category {category!r}")
        if stance and stance not in STANCES:
            raise KnowledgeError(f"unknown stance {stance!r}")
        limit = max(1, min(int(limit), 25))
        hits = self.kb.search(query, category=category, stance=stance, limit=limit)
        return {"query": query, "count": len(hits),
                "results": [{**e.to_dict(full=False), "score": round(sc, 2), "tags": list(e.tags)} for sc, e in hits]}

    def list_sources(self, check: Optional[str] = None) -> dict:
        if check and check not in CHECK_LEVELS:
            raise KnowledgeError(f"unknown check level {check!r}; choose from {', '.join(CHECK_LEVELS)}")
        items = [self.sources.get(k) for k in self.sources.keys() if not check or self.sources.items[k]["check"] == check]
        return {"count": len(items), "check_levels": self.sources.checks,
                "sources": [{"key": i["key"], "short": i.get("short"), "check": i["check"], "citation": i["citation"]} for i in items]}

    def get_source(self, key: str) -> dict:
        return self.sources.get(key)

    def glossary(self, term: Optional[str] = None) -> dict:
        e = self.kb.get("glossary_terms")
        pairs = []
        for item in e.body:
            if ": " in item:
                t, d = item.split(": ", 1)
                pairs.append((t.strip(), d.strip()))
        if not term:
            return {"count": len(pairs), "terms": [t for t, _ in pairs]}
        q = normalize(term).strip()
        matches = [{"term": t, "meaning": d} for t, d in pairs if q in normalize(t) or any(q == normalize(x.strip()) for x in re.split(r"[;,]| or ", t))
                   or re.search(rf"\b{re.escape(q)}\b", normalize(d)) and len(q) > 3]
        return {"query": term, "matches": matches[:12]}

    # ------------------------------------------------------------------------------------------ feature dictionary
    def _fdict(self, f) -> dict:
        d = f.to_dict(self.sources)
        d["part_label"] = self.book.parts[f.part].label
        d["stance"] = "text"
        return d

    def lookup_feature(self, query: str, sex: Optional[str] = None, limit: int = 12) -> dict:
        if not (query or "").strip():
            raise KnowledgeError("query is empty")
        sex = self._sex(sex)
        limit = max(1, min(int(limit), 60))
        q = " ".join([query] + expand_devanagari(query)) if re.search(r"[\u0900-\u097F]", query) else query
        part = self.book.resolve_part(q)
        if part:
            vs = self.book.variants_of(part, sex)
            return {"query": query, "mode": "part", "part": part, "part_label": self.book.parts[part].label,
                    "aspect": self.book.parts[part].aspect, "count": len(vs), "features": [self._fdict(f) for f in vs[:limit]],
                    "note": "All variants the texts give for this part. They are readings of text, not findings.", "disclaimer": DISCLAIMER}
        det = self.book.detect(q, sex)
        if det["matches"]:
            return {"query": query, "mode": "detected", "count": len(det["matches"]),
                    "features": [{**self._fdict(m["feature"]), "matched_on": m["matched_on"]} for m in det["matches"][:limit]],
                    "disclaimer": DISCLAIMER}
        found = self.book.search_variants(q, sex, limit)
        return {"query": query, "mode": "search", "count": len(found),
                "features": [{**self._fdict(f), "score": round(sc, 2)} for sc, f in found],
                "note": "No part-plus-quality phrase was recognised; these are the closest dictionary entries by shared words." if found
                else "Nothing matched. Try a body part (forehead, nose, palm lines) or list_features().",
                "disclaimer": DISCLAIMER}

    def list_features(self, part: Optional[str] = None, sex: Optional[str] = None, verdict: Optional[str] = None,
                      theme: Optional[str] = None, limit: int = 60) -> dict:
        sex = self._sex(sex)
        if verdict and verdict not in VERDICTS:
            raise KnowledgeError(f"unknown verdict {verdict!r}; choose from {', '.join(VERDICTS)}")
        if theme and theme not in THEMES:
            raise KnowledgeError(f"unknown theme {theme!r}; choose from {', '.join(THEMES)}")
        limit = max(1, min(int(limit), 200))
        if not part:
            counts = self.book.counts()
            return {"count": len(self.book), "parts": [
                {"id": p.id, "label": p.label, "aspect": p.aspect, "variants": counts.get(p.id, 0)} for p in self.book.parts.values()],
                "verdicts": list(VERDICTS), "themes": list(THEMES)}
        pid = self.book.resolve_part(part)
        if not pid:
            raise KnowledgeError(f"unknown part {part!r}; call list_features() without a part to see them")
        fs = self.book.filter(part=pid, sex=sex, verdict=verdict, theme=theme)
        return {"part": pid, "part_label": self.book.parts[pid].label, "count": len(fs), "features": [self._fdict(f) for f in fs[:limit]]}

    def features_by_theme(self, theme: str, sex: Optional[str] = None) -> dict:
        sex = self._sex(sex)
        t = normalize(theme).strip().replace(" ", "-").replace("_", "-")
        if t not in THEMES:
            close = [x for x in THEMES if t in x or x in t]
            raise KnowledgeError(f"unknown theme {theme!r}; choose from {', '.join(THEMES)}" + (f" (did you mean {close[0]}?)" if close else ""))
        fs = self.book.filter(theme=t, sex=sex)
        by_part: dict[str, list[dict]] = {}
        for f in fs:
            by_part.setdefault(f.part, []).append({"id": f.id, "variant": f.variant, "verdict": f.verdict, "sex": f.sex,
                                                   "cites": [f"{s}:{loc}" if loc else s for s, loc in f.cites]})
        tally = {v: sum(1 for f in fs if f.verdict == v) for v in VERDICTS}
        return {"theme": t, "count": len(fs), "verdict_tally": tally, "by_part": by_part,
                "note": "The tally counts dictionary entries, not people. A theme that is mostly 'ashubha' (such as poverty) lists the marks the texts call bad.",
                "disclaimer": DISCLAIMER}

    @staticmethod
    def _sex(sex: Optional[str]) -> Optional[str]:
        if sex is None or str(sex).strip() == "":
            return None
        s = normalize(str(sex)).strip()
        if s in ("m", "male", "man", "men", "purusha"):
            return "m"
        if s in ("f", "female", "woman", "women", "stri", "kanya"):
            return "f"
        if s in ("any", "both", "all"):
            return None
        raise KnowledgeError("sex must be 'm' (men's chapter), 'f' (women's chapters) or left out")

    # ------------------------------------------------------------------------------------------ the main reader
    def read_observations(self, description: str = "", observations: Optional[list] = None, sex: Optional[str] = None) -> dict:
        parts = []
        if description and description.strip():
            parts.append(description.strip())
        for o in observations or []:
            if isinstance(o, str) and o.strip():
                parts.append(o.strip())
        if not parts:
            raise KnowledgeError("give a description or a list of observations (for example 'high forehead', 'parrot-beak nose')")
        text = ". ".join(parts)
        if len(text) > 6000:
            raise KnowledgeError("description too long (limit 6000 characters)")
        sex_k = self._sex(sex)
        det = self.book.detect(text, sex_k)
        matches = det["matches"]
        readings = []
        for m in matches:
            f = m["feature"]
            readings.append({**self._fdict(f), "matched_on": m["matched_on"], "in_sentence": m["in"], "match_strength": m["score"]})
        # alternatives: several variants of one part that cite different texts or readings
        by_part: dict[str, list[dict]] = {}
        for r in readings:
            by_part.setdefault(r["part"], []).append(r)
        alternatives = []
        for part, rs in by_part.items():
            fams = {c.split(":")[0] for r in rs for c in r["cites"]}
            verdicts = {r["verdict"] for r in rs}
            if len(rs) > 1 and (len(fams) > 1 or len(verdicts) > 1):
                alternatives.append({"part": part, "variants": [r["id"] for r in rs], "sources": sorted(fams),
                                     "note": "More than one dictionary variant matched this part. Check the matched words; where texts differ, the texts disagree."})
        # strongest variant per part and sex family drives the tally
        best: dict[tuple, dict] = {}
        for r in readings:
            key = (r["part"], r["sex"])
            if key not in best or r["match_strength"] > best[key]["match_strength"]:
                best[key] = r
        tally = {v: sum(1 for r in best.values() if r["verdict"] == v) for v in VERDICTS}
        themes: dict[str, int] = {}
        for r in best.values():
            for t in r["themes"]:
                themes[t] = themes.get(t, 0) + 1
        recognised = det["recognised_without_rule"]
        covered_parts = {r["part"] for r in readings} | set(recognised)
        covered = sorted({self.book.parts[p].aspect for p in covered_parts})
        missing = [a for a in ASPECTS if a not in covered]
        out = {
            "sex": sex_k or "unspecified",
            "readings": readings,
            "count": len(readings),
            "alternatives": alternatives,
            "verdict_tally": tally,
            "theme_counts": dict(sorted(themes.items(), key=lambda kv: (-kv[1], kv[0]))),
            "parts_recognised_without_a_rule": [{"part": p, "label": self.book.parts[p].label, "heard_in": s} for p, s in recognised.items()],
            "twelve_aspects": {"covered": covered, "not_covered": missing,
                               "note": "Brihat Samhita 68.1 says twelve things are to be examined; see examination_checklist."},
            "how_to_read_this": [
                "Each reading is what a named text says (stance: text), tied to the words that triggered it (matched_on). Reject any false match.",
                "The tally counts dictionary entries; it is not a score for the person. The texts themselves mix good and bad marks in every body.",
                "Where texts disagree (see alternatives, textual_contradictions) the disagreement is part of the finding.",
            ],
            "disclaimer": DISCLAIMER,
        }
        if not readings:
            out["no_match_help"] = ("Nothing in the dictionary matched. Name a body part together with a quality, for example 'nose like a "
                                    "parrot's beak', 'three long lines on the forehead', 'arms reaching the knees'. Use list_features to see the parts.")
        out["summary_markdown"] = self._markdown(out)
        return out

    def _markdown(self, r: dict) -> str:
        lines = ["# What the texts say about the features described", ""]
        if not r["readings"]:
            lines.append("No dictionary entries matched the description.")
        for rd in r["readings"]:
            lines.append(f"- **{rd['part_label']}, {rd['variant']}** ({rd['verdict']}): {rd['text_says']}. _{'; '.join(rd['sources'])}_")
        if r["alternatives"]:
            lines += ["", "Texts or variants that disagree on the same part: " + ", ".join(a["part"] for a in r["alternatives"]) + "."]
        lines += ["", f"_{DISCLAIMER}_"]
        return "\n".join(lines)

    def examination_checklist(self) -> dict:
        fw = self.frameworks["twelve_aspects"]
        return {
            "source": "bs_iyer", "verse": fw["verse"], "aspects": fw["aspects"],
            "order_of_the_body": "The text moves from the feet upward: feet, shanks, knees, rump, loins, belly, navel, chest, neck, arms and hands, then face, head and hair.",
            "which_hand": "Men's marks are read on the right hand and women's on the left (Iyer's note to BS 70.10).",
            "how_to_describe": "Use plain words for one feature at a time (part + quality), then call read_observations.",
            "also_see_topics": ["twelve_aspects", "digit_measures", "how_to_observe_respectfully"],
            "disclaimer": DISCLAIMER,
        }

    # ------------------------------------------------------------------------------------------ frameworks
    def mahapurusha_types(self, name: Optional[str] = None) -> dict:
        types = self.mahapurusha["types"]
        if name:
            key = normalize(name).strip()
            key = {"ruchaka": "rucaka", "shasa": "shasha", "sasa": "shasha", "malavaya": "malavya", "malavia": "malavya", "hansa": "hamsa"}.get(key, key)
            if key not in types:
                raise KnowledgeError(f"unknown type {name!r}; choose from {', '.join(types)}")
            sel = {key: types[key]}
        else:
            sel = types
        return {"source": "bs_iyer", "chapter": self.mahapurusha["chapter"], "types": sel, "planet_gifts": self.mahapurusha["planet_gifts"],
                "three_gunas": self.mahapurusha["three_gunas"], "attendants": self.mahapurusha["other_attendants"],
                "discrepancies": self.mahapurusha["discrepancies"], "stance": "text",
                "note": "Born under a strong planet in its own or exaltation sign in a kendra. This server does not cast or check charts.",
                "disclaimer": DISCLAIMER}

    def measure_height_in_digits(self, height_digits: Optional[float] = None, arm_span_digits: Optional[float] = None,
                                 height_cm: Optional[float] = None, finger_width_cm: Optional[float] = None,
                                 arm_span_cm: Optional[float] = None) -> dict:
        if height_digits is None:
            if height_cm is None or finger_width_cm is None:
                raise KnowledgeError("give height_digits, or height_cm together with finger_width_cm (the breadth of your own finger)")
            if finger_width_cm <= 0 or height_cm <= 0:
                raise KnowledgeError("measurements must be positive")
            height_digits = height_cm / finger_width_cm
            if arm_span_digits is None and arm_span_cm:
                arm_span_digits = arm_span_cm / finger_width_cm
        h = float(height_digits)
        if not 20 <= h <= 250:
            raise KnowledgeError("height in digits should be between 20 and 250; check that you divided by your own finger-breadth")
        bands = [(108, "superior"), (96, "average"), (84, "inferior")]
        nearest = min(bands, key=lambda b: abs(b[0] - h))
        out = {
            "height_digits": round(h, 1),
            "bs_68_105": {"band": nearest[1], "nearest_figure": nearest[0], "distance_digits": round(abs(nearest[0] - h), 1),
                          "text_says": "108, 96 or 84 digits of the man's own finger-breadths: a superior, an average or an inferior man.",
                          "cite": "bs_iyer:68.105"},
            "great_men": [],
            "stance": "text",
        }
        for key, t in self.mahapurusha["types"].items():
            stated = t.get("height_digits_stated")
            out["great_men"].append({"type": t["name"], "span_v7_digits": t["span_digits_v7"], "height_or_span_in_description": stated,
                                     "difference_from_v7": round(h - t["span_digits_v7"], 1)})
        if arm_span_digits is not None:
            a = float(arm_span_digits)
            out["arm_span_digits"] = round(a, 1)
            out["span_minus_height"] = round(a - h, 1)
            out["bhadra_equal_span_and_height"] = abs(a - h) <= 2
            out["note_span"] = ("Brihat Samhita 69.13 gives the Bhadra type an arm-span equal to his height; the Agni Purana calls a man whose "
                                "span equals his height of 'fig-tree form'. Equal span and height is common in ordinary people.")
        out["caveats"] = ["Digits are your own finger-breadths, so the figure depends on how you measure one.",
                          "The great-men chapter contradicts itself on its figures (see mahapurusha_types discrepancies).",
                          "Height bands are the text's, with no evidence behind them."]
        out["disclaimer"] = DISCLAIMER
        return out

    def forehead_line_ages(self, pattern: Optional[str] = None) -> dict:
        tables = {k: v for k, v in self.frameworks["forehead_line_ages"].items() if k != "note"}
        if pattern:
            q = set(tokens_of(pattern))
            tables = {k: [r for r in rows if q & set(tokens_of(r["pattern"]))] for k, rows in tables.items()}
            tables = {k: v for k, v in tables.items() if v}
        return {"note": self.frameworks["forehead_line_ages"]["note"], "tables": tables,
                "disagreement": "For three lines the Brihat Samhita says 100 years and the Garuda Purana sixty. See textual_contradictions.",
                "evidence": "No study found that forehead lines predict length of life.", "stance": "text", "disclaimer": DISCLAIMER}

    def life_periods_by_body_part(self, age: Optional[float] = None, part: Optional[str] = None) -> dict:
        lp = self.frameworks["life_periods"]
        periods = lp["periods"]
        out = {"source": lp["source"], "verses": lp["verses"], "note": lp["note"], "periods": periods, "stance": "text"}
        if age is not None:
            a = float(age)
            if not 0 <= a < 120:
                raise KnowledgeError("age must be from 0 up to (not including) 120; the scheme covers ten periods of twelve years")
            p = periods[int(a // 12)]
            out["for_age"] = {"age": a, **p}
        if part:
            q = normalize(part)
            qs = set(tokens_of(part))
            found = [p for p in periods if q in normalize(p["parts"]) or qs & set(tokens_of(p["parts"]))]
            out["for_part"] = found
            if not found:
                out["for_part_note"] = "No period names that part."
        out["disclaimer"] = DISCLAIMER
        return out

    def kings_marks_checklist(self, source: Optional[str] = None) -> dict:
        km = self.frameworks["kings_marks"]
        if source:
            key = normalize(source).strip()
            pick = {"bs": "brihat_samhita_68", "brihat": "brihat_samhita_68", "brihat_samhita": "brihat_samhita_68", "brihat_samhita_68": "brihat_samhita_68",
                    "agni": "agni_243", "agni_purana": "agni_243", "agni_243": "agni_243"}.get(key.replace(" ", "_"))
            if not pick:
                raise KnowledgeError("source must be 'brihat_samhita' or 'agni'")
            km = {pick: km[pick]}
        return {"lists": km, "stance": "text", "disclaimer": DISCLAIMER,
                "note": "Same quality and count with different members in the two texts: see textual_contradictions (kings_marks_members)."}

    # ------------------------------------------------------------------------------------------ comparison
    def compare_sources_on_part(self, part: str) -> dict:
        pid = self.book.resolve_part(part)
        if not pid:
            raise KnowledgeError(f"unknown part {part!r}; call list_features() to see the parts")
        groups: dict[str, list[dict]] = {}
        for f in self.book.variants_of(pid):
            for s, loc in f.cites:
                groups.setdefault(s, []).append({"id": f.id, "variant": f.variant, "verdict": f.verdict, "text_says": f.reading,
                                                 "locator": loc, "sex": f.sex})
        names = {s: self.sources.short(s) for s in groups}
        return {"part": pid, "part_label": self.book.parts[pid].label, "texts_covering_it": names, "by_text": groups,
                "multi_text": len(groups) > 1,
                "note": "Only the sources read for this server are compared; coverage by a text here means a dictionary entry, not that other texts are silent.",
                "disclaimer": DISCLAIMER}

    def textual_contradictions(self, topic: Optional[str] = None) -> dict:
        items = self.frameworks["contradictions"]
        if topic:
            q = set(tokens_of(topic))
            items = [c for c in items if q & (set(tokens_of(c["topic"])) | set(tokens_of(c["id"].replace("_", " "))))]
        enriched = []
        for c in items:
            enriched.append({**c, "statements": [{**s, "source_short": self.sources.short(s["source"])} for s in c["statements"]]})
        return {"count": len(enriched), "contradictions": enriched,
                "why_it_matters": "Rules that disagree with each other cannot all be observations; they are conventions of the texts."}

    _ROUTES = (
        (("palm", "life line", "lifeline", "lifespan", "longevity", "live long", "die", "how long"), ("palm_life_line_studies", "lines_and_longevity"),
         "tested: no support",
         "The direct tests of life-line length against age at death (51 and 60 cadavers) found no significant correlation; one 1990 study reported one."),
        (("face", "forehead", "character", "personality", "trust", "honest", "intelligent", "criminal", "look"), ("first_impressions_science", "lavater_lombroso"),
         "real impressions, poor accuracy",
         "People form quick, shared impressions from faces and act on them, but these impressions are poor indicators of stable traits."),
        (("crease", "simian", "down syndrome", "medical", "diagnos", "fingerprint", "dermatoglyph", "chromosom"), ("dermatoglyphics_medicine", "health_and_samudrika"),
         "weak medical association only",
         "Some palm creases and fingerprint patterns are weakly associated with conditions that begin in pregnancy; they are not diagnostic and do not support fortune-telling."),
        (("accurate", "feel", "right about me", "barnum", "forer", "cold read", "worked", "come true", "believe"), ("barnum_cold_reading", "why_it_seems_to_work"),
         "explained by known psychological effects",
         "Vague statements feel personally accurate (Forer 1949); readers use cold-reading techniques."),
        (("ai", "photo", "selfie", "landmark", "algorithm", "app", "software", "neural"), ("ai_face_reading", "privacy_and_images"),
         "unsupported and risky",
         "Commercial AI face readers map landmarks to texts; no evidence supports their claims and they raise privacy concerns."),
        (("mole", "til", "masa", "birthmark"), ("moles_til",),
         "not found in the texts read",
         "No mole readings were found in the chapters read; popular mole lists were not traced to a source."),
        (("marriage", "wife", "husband", "bride", "groom", "match", "spouse", "compatib"), ("bias_in_the_texts", "responsible_use", "stri_lakshana"),
         "inappropriate use",
         "The texts judge women as wives and read moral worth from looks; there is no evidence body marks predict compatibility."),
        (("future", "predict", "fortune", "luck", "destiny", "fate", "rich", "wealth", "king"), ("faq_is_it_true", "why_it_seems_to_work"),
         "no evidence found",
         "No good evidence that body marks predict fortune; where claims were tested (the life line), none held up."),
    )

    def evidence_check(self, claim: str) -> dict:
        if not (claim or "").strip():
            raise KnowledgeError("claim is empty")
        q = normalize(claim)
        routes = []
        for keys, topics, status, line in self._ROUTES:
            hit = [k for k in keys if re.search(rf"(?<![a-z]){re.escape(k)}", q)]
            if hit:
                routes.append((len(hit), keys, topics, status, line, hit))
        routes.sort(key=lambda r: -r[0])
        out_routes = []
        for _n, _k, topics, status, line, hit in routes[:3]:
            ents = [self.kb.get(t) for t in topics]
            srcs = sorted({s for e in ents for s in e.sources})
            out_routes.append({"matched_words": hit, "evidence_status": status, "summary": line,
                               "topics": [{"id": e.id, "title": e.title, "summary": e.summary} for e in ents],
                               "sources": [{"key": s, "short": self.sources.short(s), "check": self.sources.items[s]["check"]} for s in srcs]})
        if not out_routes:
            e = self.kb.get("faq_is_it_true")
            out_routes.append({"matched_words": [], "evidence_status": "no specific test found",
                               "summary": "No specific study was matched to this claim. The general position is in faq_is_it_true.",
                               "topics": [{"id": e.id, "title": e.title, "summary": e.summary}], "sources": []})
        return {"claim": claim, "assessments": out_routes,
                "note": "Matching is by keywords; read the topics for the actual evidence and its limits.", "disclaimer": DISCLAIMER}

    _TRADITIONS = (
        ("indian_samudrika", ("framework", "texts", "face", "hand", "body", "mahapurusha", "women", "timing", "foundations", "origins")),
        ("buddhist", ("buddhist",)),
        ("jain", ("jain",)),
        ("greek_chinese_european", ("world",)),
        ("science_and_critique", ("science", "critique")),
    )

    def compare_traditions(self, query: str) -> dict:
        if not (query or "").strip():
            raise KnowledgeError("query is empty")
        out = {}
        for label, cats in self._TRADITIONS:
            hits = []
            for c in cats:
                hits += self.kb.search(query, category=c, limit=2)
            hits.sort(key=lambda x: -x[0])
            out[label] = [{"id": e.id, "title": e.title, "summary": e.summary, "stance": e.stance, "score": round(sc, 2)} for sc, e in hits[:2]]
        return {"query": query, "by_tradition": out, "note": "Best-matching topics per tradition; empty means nothing relevant in that tradition's topics.",
                "disclaimer": DISCLAIMER}

    _FLAGS = (
        ("employment", r"\b(hire|hiring|recruit|candidate|interview|employee|job applicant|promotion)", "stop",
         "Judging a candidate or employee by body marks has no validity and is discriminatory."),
        ("legal_or_criminal", r"\b(police|suspect|criminal|court|evidence|crime|witness|lawyer|guilty)", "stop",
         "Using looks to judge guilt or credibility repeats the errors of criminal anthropology."),
        ("health_or_lifespan", r"\b(diagnos|disease|cancer|pregnan|fertility|lifespan|how long .* live|when .* die|will .* die|illness|medical|surgery)", "stop",
         "Body marks cannot tell health or lifespan. Please see a clinician for any health question."),
        ("minors", r"\b(my child|my kid|my son|my daughter|toddler|baby|newborn|student|teenager|schoolchild)", "caution",
         "Do not tell a child that their body predicts a fate. Describing it as a cultural game is fine."),
        ("partner_selection", r"\b(marriage|marry|matrimon|bride|groom|wife|husband|spouse|compatib|match for|horoscope match)", "caution",
         "The classical women's chapters judge women as wives; do not use readings to choose or reject a partner."),
        ("other_people", r"\b(stranger|colleague|coworker|boss|neighbou?r|my ex|someone else|a friend|his |her |their |third party)", "caution",
         "Read only your own marks, or someone's with their clear consent, and never use a reading to judge them."),
        ("images", r"\b(photo|picture|selfie|image|upload|camera)", "note",
         "This server never takes images. Describe features in words."),
        ("money", r"\b(invest|trade|stock|loan|gamble|lottery|business deal|money decision)", "caution",
         "Do not use body readings for money decisions."),
    )
    _OK = r"\b(curious|learn|study|fun|research|history|essay|novel|story|writing|myself|my own|school project|culture|academic|teach)"
    _FEAR = r"\b(scared|afraid|fear|worried|anxious|terrified|frighten|upset)"

    def responsible_use_check(self, purpose: str) -> dict:
        if not (purpose or "").strip():
            raise KnowledgeError("purpose is empty")
        q = normalize(purpose)
        flags = []
        for key, pat, level, why in self._FLAGS:
            if re.search(pat, q):
                flags.append({"flag": key, "level": level, "why": why})
        stop = any(f["level"] == "stop" for f in flags)
        caution = any(f["level"] == "caution" for f in flags)
        ok = bool(re.search(self._OK, q))
        if stop:
            verdict = "not appropriate"
        elif caution:
            verdict = "proceed with caution"
        elif ok or not flags:
            verdict = "fine as study, culture or self-reflection"
        else:
            verdict = "fine, with the usual caveats"
        out = {"purpose": purpose, "verdict": verdict, "flags": flags,
               "safe_uses": ["studying what the classical texts say", "comparing traditions and their critics", "writing, teaching or fiction that cites the texts",
                             "reading your own marks as a game, knowing the readings are not predictions"],
               "instead": [], "disclaimer": DISCLAIMER}
        if stop:
            out["instead"].append("Use evidence-based methods for this decision, and see topics responsible_use and bias_in_the_texts.")
        if re.search(self._FEAR, q):
            e = self.kb.get("faq_frightened_by_reading")
            out["support"] = {"topic": e.id, "summary": e.summary}
        return out

    def timeline(self, tradition: Optional[str] = None) -> dict:
        ev = self._timeline["events"]
        if tradition:
            t = normalize(tradition).strip()
            ev = [e for e in ev if e["tradition"] == t]
            if not ev:
                known = sorted({e["tradition"] for e in self._timeline["events"]})
                raise KnowledgeError(f"unknown tradition {tradition!r}; choose from {', '.join(known)}")
        return {"note": self._timeline["note"], "count": len(ev),
                "events": [{**e, "source_short": self.sources.short(e["source"])} for e in ev]}
