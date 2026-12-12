"""Custom tools for the sample agent (loaded through `[tools] custom_module = tools/custom_tools.py`).

The framework calls register(registry, workspace). `workspace` is the sandbox folder from `[tools] workspace`;
every file operation below stays inside it. (A plain `register(registry)` also works if you don't need it.)

A tool is a function. Return a string (or anything str()-able) as the result; raise an exception to report an
error to the model. List the tool's name in `[tools] enabled` to switch it on.
"""
import re
from pathlib import Path

TEXT_SUFFIXES = {".txt", ".md", ".csv", ".json", ".log"}
MAX_MATCHES = 20
MAX_NOTE_CHARS = 20_000


def register(registry, workspace):
    workspace = Path(workspace).resolve()

    def inside(path: Path) -> bool:
        """True if the real path (after following symlinks) is within the workspace."""
        try:
            return path.resolve().is_relative_to(workspace)
        except OSError:
            return False

    @registry.register("word_count", "Count the words and characters in a text.", {"text": "the text to analyse"})
    def word_count(text: str):
        return f"{len(str(text).split())} words, {len(str(text))} characters"

    @registry.register("search_files", "Case-insensitive search inside the workspace's text files; returns file:line matches.",
                       {"query": "text to look for"})
    def search_files(query: str):
        needle = str(query).strip().lower()
        if not needle:
            raise ValueError("query is empty")
        hits = []
        for path in sorted(workspace.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES or not inside(path):
                continue  # skip non-text files and symlinks that point outside the workspace
            try:
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            except OSError:
                continue
            for number, line in enumerate(lines, 1):
                if needle in line.lower():
                    hits.append(f"{path.relative_to(workspace)}:{number}: {line.strip()[:120]}")
                    if len(hits) >= MAX_MATCHES:
                        return "\n".join(hits) + f"\n(showing the first {MAX_MATCHES} matches only)"
        return "\n".join(hits) or "no matches"

    @registry.register("write_note", "Save a markdown note into workspace/notes/ (the user is asked for permission first).",
                       {"title": "short title", "text": "the note body"})
    def write_note(title: str, text: str):
        title, text = str(title).strip(), str(text)
        if not title or not text.strip():
            raise ValueError("a note needs a title and some text")
        if len(text) > MAX_NOTE_CHARS:
            raise ValueError(f"note is too long (max {MAX_NOTE_CHARS} characters)")
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50] or "note"  # no path characters survive
        folder = workspace / "notes"
        folder.mkdir(exist_ok=True)
        path, n = folder / f"{slug}.md", 2
        while path.exists():  # never overwrite an existing note
            path, n = folder / f"{slug}-{n}.md", n + 1
        if not inside(path):
            raise PermissionError("notes folder resolves outside the workspace")
        path.write_text(f"# {title}\n\n{text.strip()}\n", encoding="utf-8")
        return f"saved {path.relative_to(workspace)}"
