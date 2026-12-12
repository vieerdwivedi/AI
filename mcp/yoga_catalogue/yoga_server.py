"""Yoga Catalogue MCP server.

A local, offline catalogue of yoga poses (asanas) and sequences, exposed as MCP tools, resources and a prompt.
No web APIs at run time, no randomness, no stored sessions. General wellness information, not medical advice.

Run as a script (NOT `python -m`) so the folder name `mcp` does not shadow the official `mcp` SDK:

    python mcp/yoga_catalogue/main.py            # stdio
    python mcp/yoga_catalogue/main.py --http     # streamable-http on 127.0.0.1:8090/mcp
"""

from __future__ import annotations

import json
from typing import Optional

from mcp.server.fastmcp import FastMCP

import yoga_engine as eng
from yoga_data import DISCLAIMER, POSES, SEQUENCES

mcp = FastMCP(
    "yoga-catalogue",
    instructions=(
        "Catalogue of yoga poses (asanas) and sequences. Start with `list_categories`, then `search_poses` or `list_poses` to explore, "
        "`get_pose` for full detail (steps, benefits, cautions, counterposes), `get_counterposes` for gentle follow-ups, "
        "`list_sequences` / `get_sequence` for curated practices, and `build_practice` to compose a practice for a goal, level and duration. "
        "When advising someone, always surface a pose's cautions and remind them this is general wellness information, not medical advice."
    ),
)


# ------------------------------------------------------------------ tools
@mcp.tool()
def list_categories() -> dict:
    """List pose categories (with counts), difficulty levels, and supported goals."""
    return eng.list_categories()


@mcp.tool()
def list_poses(category: Optional[str] = None, difficulty: Optional[str] = None,
               focus: Optional[str] = None, goal: Optional[str] = None,
               limit: int = 50) -> dict:
    """List poses, optionally filtered.

    Args:
        category: standing, balance, seated, forward_bend, backbend, twist, inversion,
            arm_balance, core, hip_opener, mobility, supine, restorative.
        difficulty: beginner, intermediate or advanced.
        focus: body area to match, e.g. "hamstrings", "shoulders", "hips".
        goal: energize, relax, flexibility, strength, balance, back_care, hips,
            stress_relief, sleep, posture or focus.
        limit: maximum results (1-100, default 50).
    """
    poses = eng.list_poses(category, difficulty, focus, goal, limit)
    return {"count": len(poses), "poses": poses}


@mcp.tool()
def search_poses(query: str, limit: int = 10) -> dict:
    """Keyword search across pose names (English/Sanskrit), body areas, goals and benefits.

    Args:
        query: e.g. "tight hips", "balance", "Trikonasana", "shoulders".
        limit: maximum results (1-50, default 10).
    """
    results = eng.search_poses(query, limit)
    return {"query": query, "count": len(results), "results": results}


@mcp.tool()
def get_pose(name: str) -> dict:
    """Get full details for a pose: steps, benefits, cautions, counterposes, hold time.

    Args:
        name: slug, English name, Sanskrit name or common alias
            (e.g. "downward-dog", "Adho Mukha Svanasana", "child's pose"). Minor typos are tolerated.
    """
    pose = eng.get_pose(name).to_dict()
    pose["disclaimer"] = DISCLAIMER
    return pose


@mcp.tool()
def get_counterposes(name: str) -> dict:
    """Get gentle follow-up poses that release or balance the given pose."""
    return eng.counterposes(name)


@mcp.tool()
def list_sequences(goal: Optional[str] = None, level: Optional[str] = None) -> dict:
    """List curated yoga sequences, optionally filtered by goal and/or level."""
    seqs = eng.list_sequences(goal, level)
    return {"count": len(seqs), "sequences": seqs}


@mcp.tool()
def get_sequence(name: str) -> dict:
    """Get a curated sequence step by step (slug or name, e.g. "evening-wind-down")."""
    return eng.get_sequence(name)


@mcp.tool()
def build_practice(goal: str, level: str = "beginner", duration_minutes: int = 20) -> dict:
    """Compose a practice (warm-up, main work, cool-down, Savasana) for a goal.

    Args:
        goal: energize, relax, flexibility, strength, balance, back_care, hips,
            stress_relief, sleep, posture or focus.
        level: beginner, intermediate or advanced (poses above this level are excluded).
        duration_minutes: 5 to 90.
    """
    return eng.build_sequence(goal, level, duration_minutes)


# --------------------------------------------------------------- resources
@mcp.resource("yoga://poses")
def poses_resource() -> str:
    """Summary of every pose in the catalogue (JSON)."""
    return json.dumps([p.summary() for p in POSES], indent=2)


@mcp.resource("yoga://pose/{slug}")
def pose_resource(slug: str) -> str:
    """Full details for one pose (JSON), by slug."""
    return json.dumps(eng.get_pose(slug).to_dict(), indent=2)


@mcp.resource("yoga://sequences")
def sequences_resource() -> str:
    """Summary of all curated sequences (JSON)."""
    return json.dumps([eng.sequence_summary(s) for s in SEQUENCES], indent=2)


@mcp.resource("yoga://sequence/{slug}")
def sequence_resource(slug: str) -> str:
    """A curated sequence, step by step (JSON), by slug."""
    return json.dumps(eng.get_sequence(slug), indent=2)


# ----------------------------------------------------------------- prompts
@mcp.prompt()
def plan_practice(goal: str = "relax", level: str = "beginner", minutes: int = 20,
                  limitations: str = "none") -> str:
    """Ask the assistant to plan a safe, personalised practice using this catalogue."""
    return (
        f"Plan a {minutes}-minute {level} yoga practice focused on '{goal}'. "
        f"Stated limitations or injuries: {limitations}. "
        "Use the yoga-catalogue tools: call build_practice for a base, then get_pose for the "
        "cautions of each pose and swap out anything that conflicts with the limitations. "
        "Present it as an ordered list with hold times and one-line cues, include counterposes "
        "where relevant, and end with a reminder that this is general wellness information, "
        "not medical advice."
    )
