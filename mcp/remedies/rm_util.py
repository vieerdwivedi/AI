"""Text normalisation and a small BM25 search used by the Remedies MCP server.

Sanskrit terms arrive in many spellings (upaya / upāya / upay; dana / dāna / daan; Shani / Sani / Śani; Chandra / Candra).
`normalize` folds them to one ASCII skeleton so queries and records compare equal.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Any, Iterable

_WORD = re.compile(r"[a-z0-9]+")

# Devanagari -> rough ASCII so a Devanagari query still hits the English/IAST text.
_DEV_MAP = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "c", "छ": "ch", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "s", "ष": "s",
    "स": "s", "ह": "h", "ळ": "l",
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "m", "ः": "h", "ँ": "m", "ऽ": "", "्": "", "॥": " ", "।": " ",
}

# Spelling variants and English<->Sanskrit equivalents, applied AFTER the generic folding below.
_ALIASES = {
    # remedy vocabulary
    "upay": "upaya", "upaye": "upaya", "parihara": "upaya", "pariharam": "upaya", "remedial": "upaya", "remedy": "upaya",
    "dan": "dana", "danam": "dana", "vrat": "vrata", "vratam": "vrata", "jap": "japa", "japam": "japa",
    "ratn": "ratna", "ratan": "ratna", "ratnam": "ratna", "uparatn": "uparatna", "uparatan": "uparatna",
    "grah": "graha", "navgraha": "navagraha", "navgrah": "navagraha",
    "mantr": "mantra", "mantram": "mantra", "homam": "homa", "havan": "homa", "hom": "homa", "yagya": "yajna", "yagna": "yajna", "yajn": "yajna",
    "puja": "puja", "pooja": "puja", "poojan": "puja", "pujan": "puja",
    "shanti": "santi", "sati": "sati", "dosh": "dosa", "dosha": "dosa", "doshas": "dosa",
    "beej": "bija", "bij": "bija", "beeja": "bija",
    "kaal": "kala", "sarp": "sarpa", "kalsarp": "kalasarpa", "kaalsarp": "kalasarpa",
    "manglik": "mangala", "mangal": "mangala", "mangalik": "mangala",
    "pitra": "pitru", "pitr": "pitru", "pitri": "pitru",
    "tarpan": "tarpana", "shraddha": "sraddha", "sradh": "sraddha", "sraddh": "sraddha",
    "sadesati": "sadesati", "saadhesaati": "sadesati", "sadhesati": "sadesati",
    "nakshatra": "naksatra", "naksatr": "naksatra",
    "kitab": "kitab", "lalkitab": "lalkitab",
    # graha names and English equivalents (so "Saturn" finds Shani and vice versa)
    "sun": "surya", "ravi": "surya", "aditya": "surya", "bhanu": "surya", "arka": "arka",
    "moon": "candra", "soma": "candra", "chandra": "candra", "candr": "candra",
    "mars": "mangala", "kuja": "mangala", "bhauma": "mangala",
    "mercury": "budha", "budh": "budha",
    "jupiter": "guru", "brihaspati": "guru", "brhaspati": "guru", "jiva": "guru",
    "venus": "sukra", "shukra": "sukra", "bhargava": "sukra",
    "saturn": "sani", "shani": "sani", "manda": "sani", "shanaischara": "sani", "sanaiscara": "sani",
    "ruby": "manikya", "pearl": "mukta", "coral": "pravala", "emerald": "marakata", "diamond": "vajra",
    "hessonite": "gomeda", "gomed": "gomeda",
    "neelam": "indranila", "nilam": "indranila", "pukhraj": "puspa", "pukhraaj": "puspa",
    "gemstone": "ratna", "gem": "ratna",
}

_STOP = set(
    "a an the of and or to in on for with is are was were be been it its this that these those as at by from how what "
    "which who why do does did can could should would will not no yes if then than into about over under between "
    "i you we they he she them his her our your their my me us".split()
)

_CONS = set("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ")
_MATRA = set("ािीुूृेैोौ")


def _fold_devanagari(text: str) -> str:
    """Transliterate Devanagari to rough ASCII, adding the inherent 'a' after consonants."""
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        if ch in _CONS:
            nxt = text[i + 1] if i + 1 < n else ""
            out.append(_DEV_MAP[ch] + ("" if (nxt == "्" or nxt in _MATRA) else "a"))
        else:
            out.append(_DEV_MAP.get(ch, ch))
    return "".join(out)


def normalize(text: str) -> str:
    """Lower-case ASCII skeleton of `text` with Sanskrit diacritics and common variants folded."""
    if not text:
        return ""
    t = _fold_devanagari(text)
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.lower()
    t = t.replace("ṛ", "r").replace("ḷ", "l")
    t = re.sub(r"aa", "a", t)
    t = re.sub(r"ee|ii", "i", t)
    t = re.sub(r"oo|uu", "u", t)
    t = t.replace("sh", "s").replace("ch", "c")
    t = t.replace("w", "v")
    return t


def _alias(tok: str) -> str:
    """Apply the alias table to a normalised token (the table keys are written in plain spelling, so fold them the same way)."""
    return _ALIAS_FOLDED.get(tok, tok)


_ALIAS_FOLDED = {normalize(k): normalize(v) for k, v in _ALIASES.items()}


def stem(tok: str) -> str:
    if len(tok) > 5 and tok.endswith("ing"):
        tok = tok[:-3]
    elif len(tok) > 4 and tok.endswith("ies"):
        tok = tok[:-3] + "y"
    elif len(tok) > 4 and tok.endswith("es"):
        tok = tok[:-2]
    elif len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        tok = tok[:-1]
    elif len(tok) > 4 and tok.endswith("ed"):
        tok = tok[:-2]
    return tok


def tokenize(text: str, keep_stop: bool = False) -> list[str]:
    out: list[str] = []
    for raw in _WORD.findall(normalize(text)):
        raw = _alias(raw)
        tok = stem(raw)
        tok = _alias(tok)
        if not keep_stop and tok in _STOP:
            continue
        out.append(tok)
    return out


def slug(text: str) -> str:
    """Spelling-insensitive key used to look records up by name."""
    return "".join(tokenize(text, keep_stop=True))


def flatten(value: Any) -> str:
    """Join every string found in a (possibly nested) record into one text blob."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, dict):
        return " ".join(flatten(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return " ".join(flatten(v) for v in value)
    return str(value)


class BM25Index:
    """Tiny BM25 over a list of documents {key, boosted, text}."""

    def __init__(self, docs: Iterable[dict[str, str]], k1: float = 1.4, b: float = 0.72):
        self.k1, self.b = k1, b
        self.keys: list[str] = []
        self.tf: list[Counter] = []
        self.len: list[int] = []
        df: Counter = Counter()
        for d in docs:
            toks = tokenize(d["boosted"]) * 3 + tokenize(d["text"])  # titles, aliases, ids count three times
            c = Counter(toks)
            self.keys.append(d["key"])
            self.tf.append(c)
            self.len.append(len(toks))
            for t in c:
                df[t] += 1
        n = max(len(self.keys), 1)
        self.avg = (sum(self.len) / n) if self.len else 1.0
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score(self, query: str) -> list[tuple[str, float]]:
        q = tokenize(query)
        if not q:
            return []
        res: list[tuple[str, float]] = []
        qset = set(q)
        for i, c in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = c.get(t, 0)
                if not f:
                    continue
                denom = f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg)
                s += self.idf.get(t, 0.0) * f * (self.k1 + 1) / denom
            if s > 0:
                matched = sum(1 for t in qset if c.get(t))
                s *= 1 + 0.25 * (matched / len(qset))  # reward covering more of the query
                res.append((self.keys[i], s))
        res.sort(key=lambda x: x[1], reverse=True)
        return res


def best_snippet(text: str, query: str, width: int = 260) -> str:
    """Return the sentence-ish window of `text` that best covers the query tokens."""
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    qt = set(tokenize(query))
    sentences = re.split(r"(?<=[.!?])\s+", text)
    best, best_score = sentences[0], -1
    for s in sentences:
        score = sum(1 for t in tokenize(s) if t in qt)
        if score > best_score:
            best, best_score = s, score
    return best if len(best) <= width else best[: width - 1].rstrip() + "…"
