"""Catalogue logic: lookup, search, filtering and sequence building.

No MCP dependency, so it can be unit-tested and reused.
"""
from __future__ import annotations

import difflib
import re
from typing import Optional

from yoga_data import (CATEGORIES, DISCLAIMER, GOALS, LEVELS, POSES, SEQUENCES,
                       Pose, Sequence)

_BY_SLUG = {p.slug: p for p in POSES}
_SEQ_BY_SLUG = {s.slug: s for s in SEQUENCES}

TRANSITION_SECONDS = 20

# Practice phases derived from pose category (Savasana is special-cased as "final").
_PHASE = {
    "mobility": "warmup", "seated": "warmup",
    "standing": "main", "balance": "main", "core": "main",
    "arm_balance": "main", "inversion": "main", "backbend": "main",
    "forward_bend": "cooldown", "hip_opener": "cooldown", "twist": "cooldown",
    "supine": "cooldown", "restorative": "cooldown",
}
_LEVEL_RANK = {lvl: i for i, lvl in enumerate(LEVELS)}

# Flow-only moves that make sense inside a vinyasa, not as standalone holds.
_TRANSITIONS = {"halfway-lift", "chaturanga", "upward-salute"}
_CALMING_GOALS = {"relax", "sleep", "stress_relief"}
# Categories allowed as non-goal "top-up" poses in calming practices.
_CALMING_FILL = {"mobility", "seated", "forward_bend", "hip_opener", "twist",
                 "supine", "restorative"}
# Main-phase flow order by category.
_MAIN_ORDER = {"standing": 0, "balance": 1, "core": 2, "arm_balance": 3,
               "inversion": 4, "backbend": 5}
# Cooldown flow order: standing/kneeling -> seated -> supine -> legs up.
_COOLDOWN_POSITION = {
    "standing-forward-fold": 0, "wide-legged-forward-fold": 0, "low-lunge": 0, "garland": 0,
    "childs-pose": 1, "pigeon": 1,
    "happy-baby": 3, "reclined-bound-angle": 3, "supine-twist": 4, "legs-up-the-wall": 5,
}  # anything else (seated poses) defaults to 2


def _phase(p: Pose) -> str:
    return "final" if p.slug == "savasana" else _PHASE[p.category]


class CatalogueError(ValueError):
    """Raised for invalid user input; message is safe to show to the user."""


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower().replace("'", "")).strip()


def _validate(value: Optional[str], allowed: tuple[str, ...], label: str) -> Optional[str]:
    if value is None or value == "":
        return None
    v = value.strip().lower().replace(" ", "_").replace("-", "_")
    if v not in allowed:
        raise CatalogueError(f"Unknown {label} '{value}'. Valid: {', '.join(allowed)}")
    return v


def get_pose(identifier: str) -> Pose:
    """Resolve a pose by slug, English name, Sanskrit name or alias (fuzzy)."""
    if not identifier or not identifier.strip():
        raise CatalogueError("Pose name must not be empty.")
    key = _norm(identifier)
    slug_key = key.replace(" ", "-")
    if slug_key in _BY_SLUG:
        return _BY_SLUG[slug_key]
    names: dict[str, Pose] = {}
    for p in POSES:
        for n in (p.name, p.sanskrit, *p.aliases):
            names[_norm(n)] = p
    if key in names:
        return names[key]
    close = difflib.get_close_matches(key, list(names), n=1, cutoff=0.75)
    if close:
        return names[close[0]]
    suggestions = sorted({names[c].name for c in difflib.get_close_matches(key, list(names), n=3, cutoff=0.4)})
    hint = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
    raise CatalogueError(f"No pose found for '{identifier}'.{hint}")


def list_poses(category: Optional[str] = None, difficulty: Optional[str] = None,
               focus: Optional[str] = None, goal: Optional[str] = None,
               limit: int = 50) -> list[dict]:
    category = _validate(category, CATEGORIES, "category")
    difficulty = _validate(difficulty, LEVELS, "difficulty")
    goal = _validate(goal, GOALS, "goal")
    limit = max(1, min(int(limit), 100))
    focus_n = _norm(focus) if focus else None
    out = []
    for p in POSES:
        if category and p.category != category:
            continue
        if difficulty and p.difficulty != difficulty:
            continue
        if goal and goal not in p.goals:
            continue
        if focus_n and not any(focus_n in _norm(f) for f in p.focus):
            continue
        out.append(p.summary())
        if len(out) >= limit:
            break
    return out


def search_poses(query: str, limit: int = 10) -> list[dict]:
    """Rank poses by keyword match across names, focus areas, benefits and steps."""
    if not query or not query.strip():
        raise CatalogueError("Search query must not be empty.")
    limit = max(1, min(int(limit), 50))
    terms = [t for t in _norm(query).split() if len(t) > 1]
    if not terms:
        raise CatalogueError("Search query must contain letters or digits.")
    scored = []
    for p in POSES:
        score = 0
        name_blob = _norm(" ".join((p.name, p.sanskrit, *p.aliases)))
        focus_blob = _norm(" ".join(p.focus))
        goal_blob = _norm(" ".join(p.goals)).replace("_", " ")
        benefit_blob = _norm(" ".join(p.benefits))
        other_blob = _norm(" ".join((p.category, p.difficulty, *p.steps)))
        for t in terms:
            if t in name_blob:
                score += 5
            if t in focus_blob:
                score += 3
            if t in goal_blob:
                score += 2
            if t in benefit_blob:
                score += 2
            if t in other_blob:
                score += 1
        if score:
            scored.append((score, p))
    scored.sort(key=lambda sp: (-sp[0], sp[1].name))
    return [dict(p.summary(), score=s) for s, p in scored[:limit]]


def counterposes(identifier: str) -> dict:
    p = get_pose(identifier)
    return {
        "pose": p.summary(),
        "counterposes": [_BY_SLUG[c].summary() for c in p.counterposes],
        "note": "Counterposes are gentle follow-ups that release or balance the pose.",
    }


def list_categories() -> dict:
    counts = {c: 0 for c in CATEGORIES}
    for p in POSES:
        counts[p.category] += 1
    return {"categories": counts, "difficulties": list(LEVELS), "goals": list(GOALS),
            "total_poses": len(POSES), "total_sequences": len(SEQUENCES)}


def sequence_summary(seq: Sequence) -> dict:
    return {"slug": seq.slug, "name": seq.name, "level": seq.level,
            "duration_minutes": seq.duration_minutes, "goals": list(seq.goals),
            "description": seq.description, "pose_count": len(seq.steps)}


def list_sequences(goal: Optional[str] = None, level: Optional[str] = None) -> list[dict]:
    goal = _validate(goal, GOALS, "goal")
    level = _validate(level, LEVELS, "level")
    return [sequence_summary(s) for s in SEQUENCES
            if (not goal or goal in s.goals) and (not level or s.level == level)]


def get_sequence(identifier: str) -> dict:
    key = _norm(identifier).replace(" ", "-")
    seq = _SEQ_BY_SLUG.get(key)
    if seq is None:
        for s in SEQUENCES:
            if _norm(s.name) == _norm(identifier):
                seq = s
                break
    if seq is None:
        raise CatalogueError(
            f"No sequence found for '{identifier}'. Available: {', '.join(_SEQ_BY_SLUG)}")
    d = sequence_summary(seq)
    d["steps"] = [{"pose": _BY_SLUG[slug].name, "slug": slug,
                   "sanskrit": _BY_SLUG[slug].sanskrit, "seconds": sec, "note": note}
                  for slug, sec, note in seq.steps]
    d["disclaimer"] = DISCLAIMER
    return d


def build_sequence(goal: str, level: str = "beginner", duration_minutes: int = 20) -> dict:
    """Compose a practice for a goal/level/duration: warm-up, main, cool-down, Savasana."""
    goal = _validate(goal, GOALS, "goal")
    if goal is None:
        raise CatalogueError(f"A goal is required. Valid: {', '.join(GOALS)}")
    level = _validate(level, LEVELS, "level") or "beginner"
    try:
        duration_minutes = int(duration_minutes)
    except (TypeError, ValueError):
        raise CatalogueError("duration_minutes must be a whole number.")
    if not 5 <= duration_minutes <= 90:
        raise CatalogueError("duration_minutes must be between 5 and 90.")

    max_rank = _LEVEL_RANK[level]
    calming = goal in _CALMING_GOALS

    def relevant(p: Pose) -> bool:
        return goal in p.goals

    def usable(p: Pose) -> bool:
        if _LEVEL_RANK[p.difficulty] > max_rank or p.slug in _TRANSITIONS or p.slug == "savasana":
            return False
        if calming and not relevant(p):
            return p.category in _CALMING_FILL and "energize" not in p.goals
        return True

    def base_hold(p: Pose) -> int:
        # Long meditation-style seats are only held long when they serve the goal.
        return p.hold_seconds if relevant(p) or p.category != "seated" else 45

    total = duration_minutes * 60
    final_secs = max(60 if total <= 600 else 120, min(300, int(total * 0.12)))
    available = total - final_secs
    budgets = {"warmup": available * 0.2, "main": available * 0.45, "cooldown": available * 0.35}

    eligible = [p for p in POSES if usable(p)]
    steps: list[tuple[Pose, int]] = []
    for phase in ("warmup", "main", "cooldown"):
        pool = [p for p in eligible if _phase(p) == phase]
        # goal-relevant poses first, then gentler ones; others top up the time budget
        pool.sort(key=lambda p: (not relevant(p), _LEVEL_RANK[p.difficulty], p.slug))
        spent = 0.0
        chosen: list[Pose] = []
        for p in pool:
            cost = base_hold(p) + TRANSITION_SECONDS
            if chosen and spent + cost > budgets[phase]:
                continue
            chosen.append(p)
            spent += cost
        if phase == "warmup":
            chosen.sort(key=lambda p: (p.category != "seated", p.slug))
        elif phase == "main":
            chosen.sort(key=lambda p: (_MAIN_ORDER.get(p.category, 9), p.slug))
        else:
            chosen.sort(key=lambda p: (_COOLDOWN_POSITION.get(p.slug, 2), p.slug))
        steps.extend((p, base_hold(p)) for p in chosen)

    # Stretch holds to use spare time; calming practices may hold longer (restorative style).
    cap = 3.0 if calming else 2.0
    holds = sum(h for _, h in steps)
    trans = TRANSITION_SECONDS * len(steps)
    if steps and holds + trans < available:
        factor = min(cap, (available - trans) / max(1, holds))
        steps = [(p, max(5, int(round(h * factor / 5.0) * 5))) for p, h in steps]

    steps.append((_BY_SLUG["savasana"], final_secs))
    est = sum(h for _, h in steps) + TRANSITION_SECONDS * (len(steps) - 1)
    result = {
        "goal": goal, "level": level, "requested_minutes": duration_minutes,
        "estimated_minutes": round(est / 60, 1),
        "steps": [{"pose": p.name, "slug": p.slug, "sanskrit": p.sanskrit,
                   "phase": _phase(p), "seconds": h,
                   "caution": p.cautions[0] if p.cautions else None} for p, h in steps],
        "disclaimer": DISCLAIMER,
    }
    if est < total * 0.85:
        result["note"] = ("The catalogue has fewer matching poses than this duration needs. "
                          "Hold poses longer, repeat each side, or add breathing practice to fill the time.")
    return result
