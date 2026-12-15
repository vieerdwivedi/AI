"""Static tables for the Sarvatobhadra Chakra (SBC) MCP: the 81-cell grid, the 28 nakshatras (Abhijit included), signs, letters, tithi/vara groups.

Nothing here is computed from the sky. Sources are listed in sbc_guide.py. The grid was transcribed from the printed chakra reproduced
on Wikipedia ("Sarvatobhadra Chakra"), checked cell by cell against the worked examples in P.V.R. Narasimha Rao (Vedic Astrology: An Integrated
Approach, ch. 26, as reproduced at astroveda.wikidot.com/sarvatobhadra-chakra) and the Mrigashira example of Phaladeepika XXVI (see tests).

Coordinates are (row, col), both 0..8, row 0 = top = north, col 8 = right = east. Nakshatras run clockwise from Krittika on the east wall.
"""

from __future__ import annotations

from typing import Optional

# --------------------------------------------------------------------------------------------- signs / grahas
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
SIGN_LORDS = ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"]
PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
GRAHAS = PLANETS + ["Rahu", "Ketu"]
MALEFICS = ["Sun", "Mars", "Saturn", "Rahu", "Ketu"]
BENEFICS = ["Jupiter", "Venus"]  # Moon and Mercury are conditional (see engine)
EXALT_SIGN = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}
DEBIL_SIGN = {g: (s + 6) % 12 for g, s in EXALT_SIGN.items()}
# mean daily motion (deg/day) used to class a graha as "swift" (shighra / atichari) when it moves faster than FAST_RATIO x mean
# Mercury and Venus average the Sun's motion (0.9856) geocentrically, which is what "mean speed" is taken to be for them.
MEAN_SPEED = {"Mars": 0.524, "Mercury": 0.9856, "Jupiter": 0.0831, "Venus": 0.9856, "Saturn": 0.0335}
FAST_RATIO = 1.25
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]  # python weekday() order
VARA_LORDS = {"Sunday": "Sun", "Monday": "Moon", "Tuesday": "Mars", "Wednesday": "Mercury", "Thursday": "Jupiter", "Friday": "Venus", "Saturday": "Saturn"}

AYANAMSAS = {
    "LAHIRI": "SIDM_LAHIRI", "RAMAN": "SIDM_RAMAN", "KRISHNAMURTI": "SIDM_KRISHNAMURTI", "FAGAN_BRADLEY": "SIDM_FAGAN_BRADLEY",
    "TRUE_CITRA": "SIDM_TRUE_CITRA", "YUKTESHWAR": "SIDM_YUKTESHWAR", "JN_BHASIN": "SIDM_JN_BHASIN", "SURYASIDDHANTA": "SIDM_SURYASIDDHANTA",
    "TRUE_REVATI": "SIDM_TRUE_REVATI", "TRUE_PUSHYA": "SIDM_TRUE_PUSHYA", "ARYABHATA": "SIDM_ARYABHATA", "SASSANIAN": "SIDM_SASSANIAN",
    "GALCENT_0SAG": "SIDM_GALCENT_0SAG",
}
AYANAMSA_ALIASES = {"KP": "KRISHNAMURTI", "CHITRAPAKSHA": "LAHIRI", "FAGAN": "FAGAN_BRADLEY", "BV_RAMAN": "RAMAN", "CITRA": "TRUE_CITRA"}

# --------------------------------------------------------------------------------------------- nakshatras
NAK27 = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Moola", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta",
    "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
]
NAK28 = NAK27[:21] + ["Abhijit"] + NAK27[21:]  # Abhijit between Uttara Ashadha and Shravana
NAK_LORDS27 = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"] * 3
_ASHADHA_END = 20 * 360.0 / 27 + 360.0 / 27  # 280.0 = end of Uttara Ashadha in the 27 scheme
ABHIJIT_START = 276.0 + 40.0 / 60  # 276 deg 40'
ABHIJIT_END = 280.0 + 53.0 / 60 + 20.0 / 3600  # 280 deg 53' 20"
NAK_ALIASES = {
    "ashvini": "Ashwini", "aswini": "Ashwini", "asvini": "Ashwini", "bharni": "Bharani", "kritika": "Krittika", "krithika": "Krittika",
    "mrigasira": "Mrigashira", "mrigashirsha": "Mrigashira", "mrigasira": "Mrigashira", "mrigshira": "Mrigashira", "aridra": "Ardra", "adra": "Ardra",
    "punarvasu": "Punarvasu", "pushya": "Pushya", "pushyami": "Pushya", "poosam": "Pushya", "aslesha": "Ashlesha", "ashlesa": "Ashlesha", "asresha": "Ashlesha",
    "ashlekha": "Ashlesha", "purvaphalguni": "Purva Phalguni", "poorvaphalguni": "Purva Phalguni", "pphalguni": "Purva Phalguni",
    "uttaraphalguni": "Uttara Phalguni", "uttaraphalguni": "Uttara Phalguni", "uphalguni": "Uttara Phalguni", "chitta": "Chitra", "svati": "Swati",
    "visakha": "Vishakha", "vishakha": "Vishakha", "bishakha": "Vishakha", "anuradha": "Anuradha", "jyestha": "Jyeshtha", "jyeshta": "Jyeshtha",
    "jyeshtha": "Jyeshtha", "mula": "Moola", "mool": "Moola", "moola": "Moola", "purvashadha": "Purva Ashadha", "poorvashadha": "Purva Ashadha",
    "purvaashadha": "Purva Ashadha", "pashadha": "Purva Ashadha", "uttarashadha": "Uttara Ashadha", "uttaraashadha": "Uttara Ashadha",
    "uashadha": "Uttara Ashadha", "sravana": "Shravana", "shravan": "Shravana", "sravanam": "Shravana", "dhanistha": "Dhanishta", "dhanishtha": "Dhanishta",
    "dhanista": "Dhanishta", "satabhisha": "Shatabhisha", "satabhisa": "Shatabhisha", "shatabhishak": "Shatabhisha", "shatbhisha": "Shatabhisha",
    "purvabhadrapada": "Purva Bhadrapada", "poorvabhadrapada": "Purva Bhadrapada", "pbhadra": "Purva Bhadrapada",
    "uttarabhadrapada": "Uttara Bhadrapada", "ubhadra": "Uttara Bhadrapada", "revathi": "Revati", "abhijith": "Abhijit",
}
_NAK_LOOKUP = {n.lower().replace(" ", ""): n for n in NAK28}
_NAK_LOOKUP.update(NAK_ALIASES)
NAK_LOOKUP = {k: v for k, v in _NAK_LOOKUP.items()}


def norm_nak(name: str) -> str:
    k = "".join(ch for ch in name.strip().lower() if ch.isalpha())
    if k in NAK_LOOKUP:
        return NAK_LOOKUP[k]
    raise ValueError(f"Unknown nakshatra '{name}'. Use one of {NAK28}")


def norm_sign(name: str) -> str:
    k = name.strip().lower()
    for s in SIGNS:
        if s.lower() == k:
            return s
    alt = {"mesha": "Aries", "vrishabha": "Taurus", "mithuna": "Gemini", "karka": "Cancer", "karkata": "Cancer", "kataka": "Cancer", "simha": "Leo", "kanya": "Virgo",
           "tula": "Libra", "vrishchika": "Scorpio", "vrischika": "Scorpio", "dhanu": "Sagittarius", "makara": "Capricorn", "kumbha": "Aquarius", "meena": "Pisces",
           "sag": "Sagittarius", "cap": "Capricorn", "aqu": "Aquarius", "pis": "Pisces", "sco": "Scorpio", "lib": "Libra", "vir": "Virgo", "can": "Cancer",
           "gem": "Gemini", "tau": "Taurus", "ari": "Aries"}
    if k in alt:
        return alt[k]
    raise ValueError(f"Unknown sign '{name}'. Use one of {SIGNS}")


def nak28_bounds() -> list[tuple[str, float, float]]:
    """(name, start, end) of the 28 divisions in sidereal degrees. Abhijit takes 276d40' to 280d53'20"; U.Ashadha and Shravana shrink accordingly."""
    w = 360.0 / 27
    out: list[tuple[str, float, float]] = []
    for i, n in enumerate(NAK27):
        s, e = i * w, (i + 1) * w
        if n == "Uttara Ashadha":
            e = ABHIJIT_START
        if n == "Shravana":
            s = ABHIJIT_END
        out.append((n, s, e))
        if n == "Uttara Ashadha":
            out.append(("Abhijit", ABHIJIT_START, ABHIJIT_END))
    return out


NAK28_BOUNDS = nak28_bounds()


def nakshatra28(lon: float) -> tuple[str, float, float]:
    """(name in the 28 scheme, start, end) containing sidereal longitude `lon`."""
    lon %= 360.0
    for n, s, e in NAK28_BOUNDS:
        if s <= lon < e:
            return n, s, e
    return NAK28_BOUNDS[-1]


def nakshatra27(lon: float) -> str:
    return NAK27[int((lon % 360.0) // (360.0 / 27)) % 27]


# --------------------------------------------------------------------------------------------- vowels, consonants
# Sixteen svaras in the order they are dealt onto the diagonals (clockwise from the NE corner, one per arm in turn).
VOWELS = [
    ("अ", "a"), ("आ", "aa"), ("इ", "i"), ("ई", "ee"), ("उ", "u"), ("ऊ", "uu"), ("ऋ", "ri"), ("ॠ", "rii"),
    ("ऌ", "lri"), ("ॡ", "lrii"), ("ए", "e"), ("ऐ", "ai"), ("ओ", "o"), ("औ", "au"), ("अं", "am"), ("अः", "ah"),
]
VOWEL_DEV = {k: v for k, v in VOWELS}  # devanagari -> iast-ish label
VOWEL_BY_LABEL = {v: k for k, v in VOWELS}
VOWEL_PAIRS = [("अ", "आ"), ("इ", "ई"), ("उ", "ऊ"), ("ऋ", "ॠ"), ("ऌ", "ॡ")]  # a & aa, i & ee, u & uu ... pierce together
VOWEL_PARTNER = {}
for _a, _b in VOWEL_PAIRS:
    VOWEL_PARTNER[_a], VOWEL_PARTNER[_b] = _b, _a

# the 20 akshara cells (avakahada order) with a roman label. The first, 'अ', is the 'a' akshara cell (classical commentary calls it a vowel).
CONSONANTS = {
    "अ": "a", "व": "va", "क": "ka", "ह": "ha", "ड": "Da", "म": "ma", "ट": "Ta", "प": "pa", "र": "ra", "त": "ta",
    "न": "na", "य": "ya", "भ": "bha", "ज": "ja", "ख": "kha", "ग": "ga", "स": "sa", "द": "da", "च": "cha", "ल": "la",
}
# Letters with no cell of their own. A planet in the listed nakshatra pierces them (Rao, ch.26). 'ढ' and the 'ठ'/'ण' pair are as printed;
# the printed text for Hasta begins with a letter that is garbled in the available copy and is therefore not reproduced here.
EXTRA_LETTERS = {
    "Ardra": ["घ", "छ", "ङ", "त्र"],
    "Hasta": ["ण", "ठ"],
    "Purva Ashadha": ["ध", "फ", "ढ"],
    "Uttara Bhadrapada": ["थ", "झ", "ञ"],
}
EXTRA_LETTER_LABEL = {"घ": "gha", "छ": "chha", "ङ": "nga", "त्र": "tra", "ण": "Na", "ठ": "Tha", "ध": "dha", "फ": "pha", "ढ": "Dha", "थ": "tha", "झ": "jha", "ञ": "nya",
                      "ब": "ba", "श": "sha", "ष": "Sha"}
LETTER_ALIAS_CELL = {"ब": "व", "श": "स", "ष": "ख"}  # letters that live in another letter's cell (b=v, sh=s, Sh=kh)
LETTER_PAIRS = [("ब", "व"), ("स", "श"), ("ख", "ष"), ("ज", "य"), ("ङ", "त्र")]  # if one is pierced so is the other (Rao)
LETTER_PARTNER: dict[str, str] = {}
for _a, _b in LETTER_PAIRS:
    LETTER_PARTNER[_a], LETTER_PARTNER[_b] = _b, _a

# --------------------------------------------------------------------------------------------- tithi / vara
TITHI_GROUPS = ["Nanda", "Bhadra", "Jaya", "Rikta", "Poorna"]  # tithi n (1..30) belongs to group (n-1) % 5
GROUP_TITHIS = {g: [j for j in range(1, 31) if (j - 1) % 5 == i] for i, g in enumerate(TITHI_GROUPS)}
GROUP_WEEKDAYS = {"Nanda": ["Sunday", "Tuesday"], "Bhadra": ["Monday", "Wednesday"], "Jaya": ["Thursday"], "Rikta": ["Friday"], "Poorna": ["Saturday"]}
VARA_GROUP = {d: g for g, ds in GROUP_WEEKDAYS.items() for d in ds}
GROUP_VARGA = {"Nanda": 74, "Bhadra": 76, "Jaya": 78, "Rikta": 80, "Poorna": 81}

# --------------------------------------------------------------------------------------------- the grid
_N = {n: ("nakshatra", n) for n in NAK28}
_V = lambda dev: ("vowel", dev)  # noqa: E731
_C = lambda dev: ("consonant", dev)  # noqa: E731
_R = lambda s: ("rasi", s)  # noqa: E731
_T = lambda g: ("tithi", g)  # noqa: E731

GRID_TOKENS: list[list[tuple[str, str]]] = [
    [_V("ई"), _N["Dhanishta"], _N["Shatabhisha"], _N["Purva Bhadrapada"], _N["Uttara Bhadrapada"], _N["Revati"], _N["Ashwini"], _N["Bharani"], _V("अ")],
    [_N["Shravana"], _V("ॠ"), _C("ग"), _C("स"), _C("द"), _C("च"), _C("ल"), _V("उ"), _N["Krittika"]],
    [_N["Abhijit"], _C("ख"), _V("ऐ"), _R("Aquarius"), _R("Pisces"), _R("Aries"), _V("ऌ"), _C("अ"), _N["Rohini"]],
    [_N["Uttara Ashadha"], _C("ज"), _R("Capricorn"), _V("अः"), _T("Rikta"), _V("ओ"), _R("Taurus"), _C("व"), _N["Mrigashira"]],
    [_N["Purva Ashadha"], _C("भ"), _R("Sagittarius"), _T("Jaya"), _T("Poorna"), _T("Nanda"), _R("Gemini"), _C("क"), _N["Ardra"]],
    [_N["Moola"], _C("य"), _R("Scorpio"), _V("अं"), _T("Bhadra"), _V("औ"), _R("Cancer"), _C("ह"), _N["Punarvasu"]],
    [_N["Jyeshtha"], _C("न"), _V("ए"), _R("Libra"), _R("Virgo"), _R("Leo"), _V("ॡ"), _C("ड"), _N["Pushya"]],
    [_N["Anuradha"], _V("ऋ"), _C("त"), _C("र"), _C("प"), _C("ट"), _C("म"), _V("ऊ"), _N["Ashlesha"]],
    [_V("इ"), _N["Vishakha"], _N["Swati"], _N["Chitra"], _N["Hasta"], _N["Uttara Phalguni"], _N["Purva Phalguni"], _N["Magha"], _V("आ")],
]


def cell_label(kind: str, key: str) -> str:
    if kind == "vowel":
        return f"{key} ({VOWEL_DEV[key]})"
    if kind == "consonant":
        return f"{key} ({CONSONANTS[key]})"
    if kind == "tithi":
        return f"{key}: " + "/".join(GROUP_WEEKDAYS[key])
    return key


GRID_LABELS = [[cell_label(k, v) for (k, v) in row] for row in GRID_TOKENS]
CELL_OF: dict[tuple[str, str], tuple[int, int]] = {}
for _r, _row in enumerate(GRID_TOKENS):
    for _c, _tok in enumerate(_row):
        CELL_OF[_tok] = (_r, _c)
assert len(CELL_OF) == 81, len(CELL_OF)

KIND_COUNTS = {"nakshatra": 28, "vowel": 16, "consonant": 20, "rasi": 12, "tithi": 5}
_cnt: dict[str, int] = {}
for _row in GRID_TOKENS:
    for _k, _ in _row:
        _cnt[_k] = _cnt.get(_k, 0) + 1
assert _cnt == KIND_COUNTS, _cnt

CORNERS = {(0, 0): "ई", (0, 8): "अ", (8, 8): "आ", (8, 0): "इ"}
# Border nakshatras on either side of each corner; the corner vowel is also struck by a graha in the last pada of the earlier and the
# first pada of the later nakshatra (Rao: "first quarter of Krittika or last quarter of Bharani has vedha on the vowel a ..."). Degrees are sidereal.
PADA = 360.0 / 108  # 3 deg 20'
CORNER_ZONES = {
    "अ": {"between": ("Bharani", "Krittika"), "from": 26 * 0 + 360.0 / 27 * 2 - PADA, "to": 360.0 / 27 * 2 + PADA},
    "आ": {"between": ("Ashlesha", "Magha"), "from": 360.0 / 27 * 9 - PADA, "to": 360.0 / 27 * 9 + PADA},
    "इ": {"between": ("Vishakha", "Anuradha"), "from": 360.0 / 27 * 16 - PADA, "to": 360.0 / 27 * 16 + PADA},
    "ई": {"between": ("Shravana", "Dhanishta"), "from": 360.0 / 27 * 22 - PADA, "to": 360.0 / 27 * 22 + PADA},
}


def border_geometry(rc: tuple[int, int]) -> Optional[dict]:
    """For a border cell: inward normal and the clockwise tangent (direction of increasing nakshatra order). None for corners and inner cells."""
    r, c = rc
    if r == 0 and 1 <= c <= 7:
        return {"side": "north", "inward": (1, 0), "clockwise": (0, 1)}
    if c == 8 and 1 <= r <= 7:
        return {"side": "east", "inward": (0, -1), "clockwise": (1, 0)}
    if r == 8 and 1 <= c <= 7:
        return {"side": "south", "inward": (-1, 0), "clockwise": (0, -1)}
    if c == 0 and 1 <= r <= 7:
        return {"side": "west", "inward": (0, 1), "clockwise": (-1, 0)}
    return None


# --------------------------------------------------------------------------------------------- special nakshatras
# Counted from the janma nakshatra, janma = 1. 'phaladeepika_28' counts Abhijit as the 22nd star (28 scheme); 'rao_27' is P.V.R. Narasimha Rao's
# 27-star list (Abhijit skipped). Both are printed; they differ for Vinashika (23 vs 22) and for Jati/Desha/Abhisheka (26/27/28 vs 4/12/13).
SPECIAL_SCHEMES = {
    "phaladeepika_28": {
        "count": 28,
        "points": {"Janma": 1, "Sampat": 2, "Naidhana": 7, "Karma": 10, "Sanghatika": 16, "Samudayika": 18, "Adhana": 19, "Vinashika": 23, "Manasa": 25,
                   "Jati": 26, "Desha": 27, "Abhisheka": 28},
    },
    "rao_27": {
        "count": 27,
        "points": {"Janma": 1, "Jati": 4, "Naidhana": 7, "Karma": 10, "Desha": 12, "Abhisheka": 13, "Sanghatika": 16, "Samudayika": 18, "Adhana": 19, "Vinashika": 22, "Manasa": 25},
    },
}
SPECIAL_MEANING = {
    "Janma": "birth star, general well-being", "Sampat": "wealth and prosperity", "Karma": "profession and workplace", "Sanghatika": "group and social activity; losses and debts",
    "Samudayika": "overall well-being and results", "Adhana": "family well-being / where one settles", "Vinashika": "destruction, strife with relatives and friends",
    "Manasa": "state of mind", "Naidhana": "the 7th star (Vadha tara): danger, death-related matters; Rao reads it with Vinashika in questions of death", "Jati": "community and its support", "Desha": "country, support from the home land", "Abhisheka": "power, authority, coronation",
}
# What the classical manuals (Mansagari, as summarised by M.K. Agrawal / Wikipedia) say when each is pierced at the start of a work.
SPECIAL_VEDHA_TEXT = {
    "Janma": "failure or setback at the start of an undertaking", "Karma": "difficulty and suffering", "Adhana": "affliction of the mind",
    "Vinashika": "strife with relatives and friends", "Samudayika": "various difficulties", "Sanghatika": "losses",
    "Jati": "harm to family or community standing", "Abhijit": "restriction / confinement",
    "Naidhana": "danger to life or health; Rao reads it, with Vinashika, only together with the dasas and other charts",
}

# --------------------------------------------------------------------------------------------- classical readings
GRAHA_VEDHA_TEXT = {
    "Sun": "grief / misunderstanding", "Moon": "mixed, good and bad events", "Mars": "loss of wealth", "Mercury": "sharper intellect",
    "Jupiter": "many good events and gains", "Venus": "enjoyment (Phaladeepika); fear from rivals (Mansagari). The sources differ", "Saturn": "pain, ailments and trouble",
    "Rahu": "obstructions", "Ketu": "obstructions",
}
REF_VEDHA_TEXT = {  # what a pierced natal reference signifies (Mansagari)
    "nakshatra": "travel or purposeless wandering", "akshara": "loss", "svara": "illness", "tithi": "fear", "rasi": "great opposition or serious difficulty",
}

# spelling variants accepted for the special-nakshatra names
SPECIAL_ALIASES = {
    "janma": "Janma", "sampat": "Sampat", "naidhana": "Naidhana", "nidhana": "Naidhana", "vadha": "Naidhana", "vadh": "Naidhana", "karma": "Karma",
    "sanghatika": "Sanghatika", "samghatika": "Sanghatika", "samudayika": "Samudayika", "adhana": "Adhana", "vinashika": "Vinashika", "vinasika": "Vinashika",
    "vainasika": "Vinashika", "vainashika": "Vinashika", "vainaasika": "Vinashika", "vinasha": "Vinashika", "manasa": "Manasa", "mansa": "Manasa",
    "jati": "Jati", "jaati": "Jati", "desha": "Desha", "desa": "Desha", "abhisheka": "Abhisheka", "abhiseka": "Abhisheka",
}


def norm_special(name: str) -> str:
    k = "".join(ch for ch in name.strip().lower() if ch.isalpha())
    if k in SPECIAL_ALIASES:
        return SPECIAL_ALIASES[k]
    raise ValueError(f"Unknown special nakshatra '{name}'. Use one of {sorted(set(SPECIAL_ALIASES.values()))}")
