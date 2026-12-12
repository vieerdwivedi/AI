"""Tiny keyword search over the Lal Kitab knowledge base (no dependencies)."""
from __future__ import annotations

import re

import lk_data as D
import lk_knowledge as K

_TOK = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list:
    return _TOK.findall(text.lower())


def build_corpus() -> list:
    docs = []
    for term, text in K.GLOSSARY.items():
        docs.append({"kind": "glossary", "id": term, "title": term, "text": text})
    for cid, c in K.CONCEPTS.items():
        docs.append({"kind": "concept", "id": cid, "title": c["title"], "text": " ".join(c["body"])})
    docs.append({"kind": "history", "id": "history", "title": "History of Lal Kitab",
                 "text": K.HISTORY["summary"] + " " + " ".join(K.HISTORY["disputes"]) + " " + " ".join("%d %s" % (v["year"], v["title"]) for v in K.HISTORY["volumes"])})
    for r in D.RIN_RULES:
        docs.append({"kind": "rin", "id": r["id"], "title": r["name"],
                     "text": "%s planet %s houses %s planets %s %s" % (r["theme"], r["planet"], r["houses"], r["trigger"], " ".join(r["variants"]))})
    for m in D.MASNUI:
        docs.append({"kind": "masnui", "id": "+".join(m["pair"]), "title": "%s + %s" % tuple(m["pair"]), "text": "%s %s masnui artificial planet" % (m["makes"], m["note"])})
    for p, info in D.PLANET_INFO.items():
        docs.append({"kind": "planet", "id": p, "title": "%s (%s)" % (p, D.HINDI[p]), "text": "%s %s friends %s enemies %s" % (
            info["nature"], info["pakka_note"], D.FRIENDSHIP[p]["friends"], D.FRIENDSHIP[p]["enemies"])})
    for h, themes in D.HOUSE_THEMES.items():
        docs.append({"kind": "house", "id": str(h), "title": "House %d (%s)" % (h, D.HOUSE_SIGN[h]), "text": " ".join(themes) + " lord " + " ".join(D.HOUSE_LORD[h])})
    for s in K.SOURCES:
        docs.append({"kind": "source", "id": s["id"], "title": s["title"], "text": s["used_for"]})
    for lim in K.LIMITS:
        docs.append({"kind": "limit", "id": "limit", "title": "Limit", "text": lim})
    for d in docs:
        d["_t"] = set(_tokens(d["title"] + " " + d["text"]))
        d["_title"] = set(_tokens(d["title"]))
    return docs


_CORPUS = None


def search(query: str, limit: int = 8, kinds=None) -> dict:
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = build_corpus()
    q = [t for t in _tokens(query) if len(t) > 1]
    if not q:
        return {"query": query, "results": [], "note": "empty query"}
    scored = []
    for d in _CORPUS:
        if kinds and d["kind"] not in kinds:
            continue
        s = sum(1 for t in q if t in d["_t"]) + 2 * sum(1 for t in q if t in d["_title"])
        if s:
            scored.append((s, d))
    scored.sort(key=lambda x: (-x[0], x[1]["kind"], x[1]["id"]))
    res = [{"kind": d["kind"], "id": d["id"], "title": d["title"], "score": s, "text": d["text"][:400]} for s, d in scored[:max(1, min(limit, 25))]]
    return {"query": query, "results": res}
