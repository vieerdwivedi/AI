"""Feature dictionary and free-text detector for the Samudrika MCP.

A Feature is one variant of one body part ("forehead: low") with what a named text says about it. The dictionary is loaded from
data/features/*.txt, one pipe-separated line per variant:

    id | part | sex | variant | descriptors (;) | verdict | themes (;) | reading | cite

The detector is deliberately simple and transparent. It finds a body part in a sentence (via the synonyms in data/parts.txt), then looks
for the variant's descriptor words near it. It reports exactly which words it matched on so a person can reject a false match. It does
not guess: no match means no reading.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Iterable, Optional

from sm_core import DATA_DIR, KnowledgeError, Sources, normalize

VERDICTS = ("shubha", "ashubha", "mixed")
SEXES = ("m", "f", "any")
THEMES = (
    "kingship", "wealth", "poverty", "learning", "longevity", "short-life", "children", "childlessness", "comfort", "hardship",
    "good-character", "bad-character", "popularity", "generosity", "valour", "ritual", "theft", "deceit", "miserliness", "gluttony",
    "violent-death", "unnatural-death", "strength", "power", "command", "office", "meditation", "marriage", "widowhood", "family-loss",
    "lucky", "unlucky", "great-man", "charity", "health", "inheritance", "fortune-neutral",
)
ASPECTS = ("kshetra", "mrja", "svara", "sara", "samhati", "sneha", "varna", "anuka", "unmana", "mana", "prakriti", "gati")

NEGATIONS = {"not", "no", "never", "without", "hardly", "neither", "nor", "isnt", "arent", "dont", "doesnt", "wasnt", "nothing", "lack", "lacks"}
WINDOW = 5  # tokens either side of the part words


def stem(tok: str) -> str:
    """Very light stemmer so 'lines'/'line', 'eyes'/'eye', 'curved'/'curve' meet."""
    t = tok
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 4 and t.endswith("es") and t[-3] in "sxz":
        return t[:-2]
    if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    if len(t) > 5 and t.endswith("ed"):
        t = t[:-2]
    elif len(t) > 6 and t.endswith("ing"):
        t = t[:-3]
    return t


STOP = {"the", "a", "an", "of", "is", "are", "was", "were", "be", "my", "his", "her", "their", "its", "has", "have", "had", "with", "on", "it", "i", "and", "also"}


def raw_tokens(text: str) -> list[str]:
    """Lower-cased words without filler words (kept in original form, for showing what was matched)."""
    text = normalize(text).replace("'", "")
    return [t for t in re.findall(r"[a-z0-9]+", text) if t not in STOP]


def tokens_of(text: str) -> list[str]:
    return [stem(t) for t in raw_tokens(text)]


def split_sentences(text: str) -> list[str]:
    return [s for s in re.split(r"[.;!?\n]+", text) if s.strip()]


@dataclass(frozen=True)
class Part:
    id: str
    aspect: str
    label: str
    synonyms: tuple  # each a tuple of stemmed tokens; a synonym with '+' is a tuple of tuples (all must appear close together)


@dataclass(frozen=True)
class Feature:
    id: str
    part: str
    sex: str
    variant: str
    descriptors: tuple      # raw strings
    verdict: str
    themes: tuple
    reading: str
    cites: tuple            # ((source_key, locator), ...)

    def to_dict(self, sources: Optional[Sources] = None) -> dict:
        d = {
            "id": self.id, "part": self.part, "sex": self.sex, "variant": self.variant, "verdict": self.verdict,
            "themes": list(self.themes), "text_says": self.reading,
            "cites": [f"{s}:{loc}" if loc else s for s, loc in self.cites],
        }
        if sources is not None:
            d["sources"] = [sources.short(s) + (f", {loc}" if loc else "") for s, loc in self.cites]
        return d


def _parse_cites(raw: str) -> tuple:
    out = []
    for piece in raw.split(","):
        piece = piece.strip()
        if not piece:
            continue
        if ":" in piece:
            s, loc = piece.split(":", 1)
            out.append((s.strip(), loc.strip()))
        else:
            out.append((piece, ""))
    return tuple(out)


def _syn_tokens(s: str):
    s = s.strip().lower()
    if "+" in s:
        return tuple(tuple(tokens_of(x)) for x in s.split("+") if x.strip())
    return tuple(tokens_of(s))


class FeatureBook:
    def __init__(self, data_dir: Optional[str] = None) -> None:
        data_dir = data_dir or DATA_DIR
        self.parts: dict[str, Part] = {}
        self.features: dict[str, Feature] = {}
        self._by_part: dict[str, list[Feature]] = {}
        self._desc_tokens: dict[str, list[tuple]] = {}
        self._load_parts(os.path.join(data_dir, "parts.txt"))
        fdir = os.path.join(data_dir, "features")
        for name in sorted(os.listdir(fdir)):
            if name.endswith(".txt"):
                self._load_features(os.path.join(fdir, name))

    # -- loading ----------------------------------------------------------------------------------
    def _load_parts(self, path: str) -> None:
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                cells = [c.strip() for c in line.split("|")]
                if len(cells) != 4:
                    raise KnowledgeError(f"parts.txt:{n}: expected 4 cells, got {len(cells)}")
                pid, aspect, label, syn = cells
                if aspect not in ASPECTS:
                    raise KnowledgeError(f"parts.txt:{n}: unknown aspect {aspect!r}")
                if pid in self.parts:
                    raise KnowledgeError(f"parts.txt:{n}: duplicate part {pid!r}")
                synonyms = tuple(_syn_tokens(s) for s in syn.split(";") if s.strip())
                self.parts[pid] = Part(pid, aspect, label, synonyms)

    def _load_features(self, path: str) -> None:
        base = os.path.basename(path)
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                cells = [c.strip() for c in line.split("|")]
                if len(cells) != 9:
                    raise KnowledgeError(f"{base}:{n}: expected 9 cells, got {len(cells)}")
                fid, part, sex, variant, desc, verdict, themes, reading, cite = cells
                if part not in self.parts:
                    raise KnowledgeError(f"{base}:{n}: feature {fid}: unknown part {part!r}")
                if sex not in SEXES:
                    raise KnowledgeError(f"{base}:{n}: feature {fid}: bad sex {sex!r}")
                if verdict not in VERDICTS:
                    raise KnowledgeError(f"{base}:{n}: feature {fid}: bad verdict {verdict!r}")
                if fid in self.features:
                    raise KnowledgeError(f"{base}:{n}: duplicate feature id {fid!r}")
                theme_t = tuple(t.strip() for t in themes.split(";") if t.strip())
                for t in theme_t:
                    if t not in THEMES:
                        raise KnowledgeError(f"{base}:{n}: feature {fid}: unknown theme {t!r}")
                descs = tuple(d.strip() for d in desc.split(";") if d.strip())
                if not descs:
                    raise KnowledgeError(f"{base}:{n}: feature {fid}: no descriptors")
                f = Feature(fid, part, sex, variant, descs, verdict, theme_t, reading, _parse_cites(cite))
                if not f.cites:
                    raise KnowledgeError(f"{base}:{n}: feature {fid}: no citation")
                self.features[fid] = f
                self._by_part.setdefault(part, []).append(f)
                self._desc_tokens[fid] = [tuple(tokens_of(d)) for d in descs]

    # -- simple access ----------------------------------------------------------------------------
    def __len__(self) -> int:
        return len(self.features)

    def get(self, fid: str) -> Feature:
        if fid not in self.features:
            raise KnowledgeError(f"unknown feature id {fid!r}")
        return self.features[fid]

    def resolve_part(self, name: str) -> Optional[str]:
        """Part id from an id, label or any synonym (single-word synonyms only for loose names)."""
        key = normalize(name).strip().replace(" ", "_")
        if key in self.parts:
            return key
        toks = tuple(tokens_of(name))
        if not toks:
            return None
        for p in self.parts.values():
            if tuple(tokens_of(p.label)) == toks:
                return p.id
        for p in self.parts.values():
            for syn in p.synonyms:
                if syn and not isinstance(syn[0], tuple) and syn == toks:
                    return p.id
        return None

    def variants_of(self, part: str, sex: Optional[str] = None) -> list[Feature]:
        out = list(self._by_part.get(part, []))
        if sex in ("m", "f"):
            out = [f for f in out if f.sex in (sex, "any")]
        return out

    def filter(self, part: Optional[str] = None, sex: Optional[str] = None, verdict: Optional[str] = None, theme: Optional[str] = None) -> list[Feature]:
        out = list(self.features.values())
        if part:
            out = [f for f in out if f.part == part]
        if sex in ("m", "f"):
            out = [f for f in out if f.sex in (sex, "any")]
        if verdict:
            out = [f for f in out if f.verdict == verdict]
        if theme:
            out = [f for f in out if theme in f.themes]
        return out

    def counts(self) -> dict:
        by_part: dict[str, int] = {}
        for f in self.features.values():
            by_part[f.part] = by_part.get(f.part, 0) + 1
        return dict(sorted(by_part.items()))

    # -- detection --------------------------------------------------------------------------------
    @staticmethod
    def _find_seq(toks: list[str], seq: tuple, start: int = 0) -> list[int]:
        n = len(seq)
        if n == 0:
            return []
        return [i for i in range(start, len(toks) - n + 1) if tuple(toks[i:i + n]) == seq]

    def _part_spans(self, toks: list[str]) -> list[tuple[str, int, int]]:
        spans: list[tuple[str, int, int]] = []
        for p in self.parts.values():
            for syn in p.synonyms:
                if syn and isinstance(syn[0], tuple):  # '+' combination
                    pos = []
                    ok = True
                    for piece in syn:
                        hits = self._find_seq(toks, piece)
                        if not hits:
                            ok = False
                            break
                        pos.append((hits[0], hits[0] + len(piece) - 1))
                    if ok:
                        lo = min(a for a, _ in pos)
                        hi = max(b for _, b in pos)
                        if hi - lo <= 6:
                            spans.append((p.id, lo, hi))
                else:
                    for i in self._find_seq(toks, syn):
                        spans.append((p.id, i, i + len(syn) - 1))
        # one part keeps all its spans; combination parts (palm_lines, forehead_lines, palm_marks, belly_folds) also swallow the plain
        # part word they contain so 'forehead lines' does not also trigger every forehead variant
        combo_ranges = [(pid, a, b) for pid, a, b in spans if pid in ("forehead_lines", "palm_lines", "palm_marks", "belly_folds") and b - a <= 2]
        out = []
        for pid, a, b in spans:
            if pid in ("forehead", "palm", "belly", "abdomen") and any(a >= ca and b <= cb for cpid, ca, cb in combo_ranges if cpid != pid):
                continue
            out.append((pid, a, b))
        return out

    def detect(self, text: str, sex: Optional[str] = None) -> dict:
        """Find features named in free text. Returns matches and parts that were recognised but had no matching variant."""
        matches: dict[str, dict] = {}
        recognised: dict[str, str] = {}
        for sentence in split_sentences(text):
            raws = raw_tokens(sentence)
            toks = [stem(t) for t in raws]
            if not toks:
                continue
            for pid, a, b in self._part_spans(toks):
                recognised.setdefault(pid, sentence.strip())
                lo, hi = max(0, a - WINDOW), min(len(toks), b + 1 + WINDOW)
                for f in self.variants_of(pid, sex):
                    best = None
                    n_hit = 0
                    for dtoks in self._desc_tokens[f.id]:
                        if not dtoks:
                            continue
                        for i in self._find_seq(toks[lo:hi], dtoks):
                            s = lo + i
                            pre = toks[max(0, s - 3):s]
                            if dtoks[0] not in NEGATIONS and any(t in NEGATIONS for t in pre):
                                continue
                            n_hit += 1
                            if best is None or len(dtoks) > len(best[0]):
                                best = (dtoks, s, " ".join(raws[s:s + len(dtoks)]))
                            break
                    if best:
                        score = len(best[0]) + 0.5 * (n_hit - 1)
                        cur = matches.get(f.id)
                        if cur is None or score > cur["score"]:
                            matches[f.id] = {"feature": f, "score": score, "matched_on": best[2], "in": sentence.strip()}
        for m in matches.values():
            recognised.pop(m["feature"].part, None)
        grouped: dict[str, list[dict]] = {}
        for m in sorted(matches.values(), key=lambda m: (-m["score"], m["feature"].id)):
            grouped.setdefault(m["feature"].part, []).append(m)
        results = []
        for part, ms in grouped.items():
            results.extend(ms[:5])
        return {"matches": results, "recognised_without_rule": recognised}

    # -- free-text lookup -------------------------------------------------------------------------
    def search_variants(self, query: str, sex: Optional[str] = None, limit: int = 12) -> list[tuple[float, Feature]]:
        q = set(tokens_of(query))
        if not q:
            return []
        scored = []
        for f in self.features.values():
            if sex in ("m", "f") and f.sex not in (sex, "any"):
                continue
            bag = set(tokens_of(f.variant)) | set(tokens_of(f.reading)) | set(tokens_of(" ".join(f.descriptors))) | set(tokens_of(f.part.replace("_", " ")))
            hit = q & bag
            if not hit:
                continue
            score = len(hit) / len(q) + 0.1 * len(hit)
            if q <= bag:
                score += 1.0
            scored.append((score, f))
        scored.sort(key=lambda x: (-x[0], x[1].id))
        return scored[:limit]

    # -- validation -------------------------------------------------------------------------------
    def validate(self, sources: Sources) -> list[str]:
        problems: list[str] = []
        for f in self.features.values():
            for s, _loc in f.cites:
                if s not in sources:
                    problems.append(f"feature {f.id}: source {s!r} not in sources.json")
            if len(f.reading) < 8:
                problems.append(f"feature {f.id}: reading too short")
        for p in self.parts.values():
            if not p.synonyms:
                problems.append(f"part {p.id}: no synonyms")
        return problems
