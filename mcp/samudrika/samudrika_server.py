"""Samudrika MCP server: the Indian system of bodily marks (Samudrika Shastra), with sources, comparisons and a critical view.

    python samudrika/main.py             # stdio
    python samudrika/main.py --http      # http://127.0.0.1:8090/mcp

All knowledge is local data (see sm_core.py); there are no network calls at run time and nothing is stored. Every statement carries
its stance (text / tradition / claim / science / critique / method / guidance / legend) and, where it comes from a text, a citation.
"""

from __future__ import annotations

import functools
import os
import sys
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.fastmcp import FastMCP  # noqa: E402

from sm_core import KnowledgeError  # noqa: E402
from sm_interpret import DISCLAIMER, Samudrika  # noqa: E402

INSTRUCTIONS = """Samudrika: the Indian tradition of reading bodily marks (Samudrika Shastra), with its sources, its disagreements, comparisons with Greek, Buddhist and modern palmistry traditions, and what psychology and medicine say.
How to use it well:
- To see what the classical texts say about features someone describes, call read_observations with plain phrases ("high forehead", "three long lines on the forehead", "nose like a parrot's beak"), adding sex "m" or "f" when known. Each reading carries its source and the words that triggered it.
- Always present readings as what texts SAY, never as predictions about a person. Relay the disclaimer in spirit, kindly and without alarm. Do not say a feature "means" the person will be rich, poor, long-lived or unlucky.
- For one part use lookup_feature or list_features; for a theme (kingship, wealth, longevity) use features_by_theme; for frameworks use mahapurusha_types, measure_height_in_digits, forehead_line_ages, life_periods_by_body_part, kings_marks_checklist.
- Show where texts disagree (compare_sources_on_part, textual_contradictions). Check claims with evidence_check; compare traditions with compare_traditions; check intended use with responsible_use_check.
- Refuse and redirect uses such as hiring, vetting a marriage partner (especially a woman), health or lifespan predictions, and judging children or other people without consent. The server takes written descriptions only, never images.
- If a person seems frightened by a reading, say the rules are conventions and not facts about them (topic faq_frightened_by_reading), and suggest talking to someone they trust."""

mcp = FastMCP("samudrika", instructions=INSTRUCTIONS)
APP = Samudrika()


def _safe(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except (KnowledgeError, ValueError, TypeError) as exc:
            return {"error": str(exc)}
    return wrapper


def tool(fn):
    return mcp.tool()(_safe(fn))


# ------------------------------------------------------------------ orientation
@tool
def samudrika_overview() -> dict:
    """What this server covers, how every statement is labelled (text, tradition, science, critique...), its limits and which tools to start with."""
    return APP.overview()


@tool
def server_health() -> dict:
    """Self-check: counts of topics, features, parts and sources, and any data problems found by validation."""
    return APP.health()


@tool
def list_topics(category: Optional[str] = None) -> dict:
    """List topic ids and titles, optionally for one category.

    Categories: foundations, origins, texts, framework, face, hand, body, mahapurusha, women, timing, buddhist, jain, world, science, critique, ethics, practice, glossary, faq, case.
    """
    return APP.list_topics(category)


@tool
def get_topic(topic_id: str) -> dict:
    """Full text of one topic by id (for example 'forehead_reading', 'pancha_mahapurusha', 'bias_in_the_texts'), with its stance, sources and related topics."""
    return APP.get_topic(topic_id)


@tool
def search_knowledge(query: str, category: Optional[str] = None, stance: Optional[str] = None, limit: int = 8) -> dict:
    """Ranked keyword search over all topics (English, Sanskrit transliteration or Hindi/Marathi words). Optionally filter by category or stance (text, tradition, claim, science, critique, method, guidance, legend, mixed)."""
    return APP.search(query, category, stance, limit)


@tool
def list_sources(check: Optional[str] = None) -> dict:
    """The bibliography. Each source says how it was checked: registry (a catalogue/DOI record was seen), web (a page was opened) or reference (background knowledge, not re-checked)."""
    return APP.list_sources(check)


@tool
def get_source(key: str) -> dict:
    """One source in full: citation, link, check level and a note on exactly what part of it was read."""
    return APP.get_source(key)


@tool
def glossary(term: Optional[str] = None) -> dict:
    """Meaning of a Samudrika term (lakshana, shubha, angula, unmana, urna, kendra...). Without a term, lists the terms covered."""
    return APP.glossary(term)


# ------------------------------------------------------------------ feature dictionary and the main reader
@tool
def read_observations(description: str = "", observations: Optional[list[str]] = None, sex: Optional[str] = None) -> dict:
    """Match described features to what the classical texts say about them.

    Give a description in plain words and/or a list of short observations, for example "high forehead; three long lines on the forehead; arms reaching the knees; nose like a parrot's beak". Optional sex: 'm' (men's chapter) or 'f' (women's marks); leave out to see both.
    Returns each reading with its text citation, the words it matched on, texts that disagree, a count of good/bad-marked entries (not a score of the person), which of the twelve classical aspects were covered, and a disclaimer. Present results as what the texts say, never as a prediction.
    """
    return APP.read_observations(description, observations, sex)


@tool
def lookup_feature(query: str, sex: Optional[str] = None, limit: int = 12) -> dict:
    """Look up the dictionary for a body part ('forehead', 'palm lines', 'नाक') to see all variants, or a phrase ('parrot nose', 'half moon forehead') to see the closest entries. Optional sex 'm' or 'f'."""
    return APP.lookup_feature(query, sex, limit)


@tool
def list_features(part: Optional[str] = None, sex: Optional[str] = None, verdict: Optional[str] = None, theme: Optional[str] = None, limit: int = 60) -> dict:
    """Browse the feature dictionary. With no part, lists the body parts, verdict values (shubha, ashubha, mixed) and themes. With a part, lists its variants, optionally filtered by sex, verdict or theme."""
    return APP.list_features(part, sex, verdict, theme, limit)


@tool
def features_by_theme(theme: str, sex: Optional[str] = None) -> dict:
    """All dictionary entries whose reading concerns a theme (kingship, wealth, poverty, learning, longevity, children, comfort, valour, great-man...), grouped by body part, with a verdict tally."""
    return APP.features_by_theme(theme, sex)


@tool
def examination_checklist() -> dict:
    """The twelve things Brihat Samhita 68.1 says to examine (body, complexion, voice, strength, joints, gloss, colour, face, height, weight, disposition, gait), the order of the body and which hand to read."""
    return APP.examination_checklist()


# ------------------------------------------------------------------ classical frameworks
@tool
def mahapurusha_types(name: Optional[str] = None) -> dict:
    """The five great men of Brihat Samhita ch. 69 (Hamsa/Jupiter, Shasha/Saturn, Rucaka/Mars, Bhadra/Mercury, Malavya/Venus): body marks, palm marks, realm, length of life, attendants, and the chapter's own internal discrepancies. Optionally one type by name."""
    return APP.mahapurusha_types(name)


@tool
def measure_height_in_digits(height_digits: Optional[float] = None, arm_span_digits: Optional[float] = None, height_cm: Optional[float] = None,
                             finger_width_cm: Optional[float] = None, arm_span_cm: Optional[float] = None) -> dict:
    """Classify a height by the Brihat Samhita's rule (108, 96 or 84 of one's own finger-breadths) and compare it with the great-man figures.

    Give height_digits (and optionally arm_span_digits), or height_cm with finger_width_cm (the breadth of your own finger) and optionally arm_span_cm.
    """
    return APP.measure_height_in_digits(height_digits, arm_span_digits, height_cm, finger_width_cm, arm_span_cm)


@tool
def forehead_line_ages(pattern: Optional[str] = None) -> dict:
    """What the Brihat Samhita and the Garuda Purana each say about forehead-line patterns and length of life (for example 'three lines'), shown side by side. No study supports any of it."""
    return APP.forehead_line_ages(pattern)


@tool
def life_periods_by_body_part(age: Optional[float] = None, part: Optional[str] = None) -> dict:
    """The classical scheme (Brihat Samhita 70.24-26) linking ten body regions to ten 12-year periods of life. Give an age to see its region, or a body part to see its period."""
    return APP.life_periods_by_body_part(age, part)


@tool
def kings_marks_checklist(source: Optional[str] = None) -> dict:
    """The numbered lists of a king's marks (three broad, three deep, six high, seven red... in the Brihat Samhita; thirteen lists in the Agni Purana). Optional source: 'brihat_samhita' or 'agni'."""
    return APP.kings_marks_checklist(source)


# ------------------------------------------------------------------ comparison, evidence, safe use
@tool
def compare_sources_on_part(part: str) -> dict:
    """For one body part, group the dictionary entries by the text they come from (Brihat Samhita, Garuda Purana, Agni Purana, Buddhist suttas) so agreements and disagreements are visible."""
    return APP.compare_sources_on_part(part)


@tool
def textual_contradictions(topic: Optional[str] = None) -> dict:
    """Places where the texts disagree with each other (forehead-line ages, great-man measures, palms alike, chapter numbering...). Optional topic filter."""
    return APP.textual_contradictions(topic)


@tool
def evidence_check(claim: str) -> dict:
    """What research says about a claim such as 'the life line shows how long I will live', 'face shows character', 'palm creases show illness' or 'my reading was accurate'. Returns an evidence status, the relevant topics and sources."""
    return APP.evidence_check(claim)


@tool
def compare_traditions(query: str) -> dict:
    """Best-matching topics per tradition (Indian Samudrika, Buddhist 32 marks, Jain, Greek/Chinese/European physiognomy, science and critique) for a query such as 'animal resemblance' or 'palm lines'."""
    return APP.compare_traditions(query)


@tool
def responsible_use_check(purpose: str) -> dict:
    """Check an intended use (for example 'screening job candidates', 'curious about my palm', 'matching a bride') and get a verdict (fine / proceed with caution / not appropriate) with reasons and safer alternatives."""
    return APP.responsible_use_check(purpose)


@tool
def timeline(tradition: Optional[str] = None) -> dict:
    """Dated landmarks from Babylonian omen tablets and the Greek Physiognomonica through the Brihat Samhita, Samudrika-tilaka, Lavater and Cheiro to the 2019 life-line study. Optional tradition: indian, buddhist, jain, world, science, scholarship, modern."""
    return APP.timeline(tradition)


# ------------------------------------------------------------------ resources and prompts
@mcp.resource("samudrika://overview")
def overview_resource() -> str:
    """Overview of the Samudrika server."""
    o = APP.overview()
    return o["what_it_covers"] + "\n\n" + "\n".join("- " + s for s in o["start_here"]) + "\n\n" + o["disclaimer"]


@mcp.resource("samudrika://topic/{topic_id}")
def topic_resource(topic_id: str) -> str:
    """A topic as plain text."""
    t = APP.get_topic(topic_id)
    lines = [t["title"], f"[{t['category']} | stance: {t['stance']}]", "", t["summary"]]
    lines += ["", *[f"- {d}" for d in t.get("details", [])]]
    if t.get("sources"):
        lines += ["", "Sources: " + ", ".join(t["sources"])]
    return "\n".join(lines)


@mcp.resource("samudrika://source/{key}")
def source_resource(key: str) -> str:
    """A bibliography entry as plain text."""
    s = APP.get_source(key)
    return f"{s['citation']}\nChecked: {s['check']} ({s['check_meaning']})\n{s.get('note', '')}"


@mcp.prompt()
def read_my_features(description: str, sex: str = "") -> str:
    """Guided prompt for a careful, sourced reading of features the person describes."""
    return (f"Call read_observations with this description: {description!r}" + (f" and sex {sex!r}" if sex else "") +
            ". Present each result as what a named text says, with its citation, and mention where texts disagree. "
            "Do not predict anything about the person. End with one sentence on the evidence (evidence_check) and keep the tone kind.")


@mcp.prompt()
def explain_samudrika_critically(topic: str = "Samudrika Shastra") -> str:
    """Guided prompt for a balanced explanation: tradition, texts, evidence and ethics."""
    return (f"Explain {topic} in four short parts using the tools: what the tradition and its texts say (search_knowledge, get_topic), where the texts "
            "disagree (textual_contradictions), what research shows (evidence_check), and how to use it responsibly (responsible_use_check). "
            "Keep every claim tied to a source and its stance.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
