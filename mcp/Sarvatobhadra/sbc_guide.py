"""Methodology reference for the Sarvatobhadra MCP: what the chakra is, how it is built, the three vedha schools, nature/strength rules, special nakshatras,
where the sources disagree, and the sources themselves. Returned by `sarvatobhadra_guide`.
"""

from __future__ import annotations

GUIDE: dict = {
    "overview": (
        "Sarvatobhadra ('auspicious from all sides') Chakra is an 81-cell (9x9) diagram of Hindu astrology used for transit (gochara) and muhurta. It places the 28 nakshatras "
        "(Abhijit included), 16 vowels (svaras), 20 akshara cells, 12 rasis and the 5 tithi groups (with weekdays) in one grid. A transiting graha standing in a border nakshatra "
        "'pierces' (vedha) cells along lines through the grid; what matters is whether the pierced cells coincide with the native's own points: janma (and special) nakshatra, "
        "rasi, first letter and vowel of the name, janma tithi and vara. Benefic piercing is supportive, malefic piercing obstructive. It is a timing instrument, not a verdict."),
    "construction": {
        "grid": "9x9. Row 0 = north (top), column 8 = east (right). Nakshatras run clockwise from Krittika on the east wall, seven per wall, with the four corners holding vowels.",
        "rings": "outer ring 28 nakshatras + 4 corner vowels; second ring 20 akshara cells + vowels; third ring 12 rasis (three per wall, Aries top-right, clockwise) + vowels; "
                 "fourth ring: the four tithi groups Rikta (N), Nanda (E), Bhadra (S), Jaya (W); centre: Poorna with Saturday.",
        "vowels": "The 16 diagonal cells (centre excluded) hold the vowels, dealt clockwise from the NE corner one per arm in turn: a aa i ee, u uu ri rii, lri lrii e ai, o au am ah.",
        "tithi_groups": "Nanda 1/6/11/16/21/26 with Sunday and Tuesday; Bhadra 2/7/12/17/22/27 with Monday and Wednesday; Jaya 3/8/13/18/23/28 with Thursday; "
                        "Rikta 4/9/14/19/24/29 with Friday; Poorna 5/10/15/20/25/30 with Saturday (varga 74/76/78/80/81).",
        "abhijit": "Abhijit takes sidereal 276d40' to 280d53'20\" (the last quarter of Uttara Ashadha and the first part of Shravana), so Uttara Ashadha ends at 276d40' and Shravana starts at 280d53'20\".",
        "corners": "A corner vowel is also struck by a graha in the last pada of the earlier and the first pada of the later nakshatra beside it (a: Bharani/Krittika 23d20'-30d Aries; "
                   "aa: Ashlesha/Magha; i: Vishakha/Anuradha; ee: Shravana/Dhanishta).",
        "verified": "Transcribed from the printed chakra on Wikipedia and checked against Rao's worked examples (Saturn in Punarvasu; Kennedy Jr.; Rajiv Gandhi 1984/1989) and the "
                    "Phaladeepika Mrigashira example: all reproduce cell for cell (see tests). Rao's Rajiv Gandhi example also fixes the 27-star special counts: for a Purva Phalguni native "
                    "Purva Ashadha is the karma star (10th) and Dhanishta the abhisheka star (13th).",
    },
    "vedha_lines": (
        "From the nakshatra a graha occupies three lines run inward: FRONT (straight across to the opposite wall), LEFT and RIGHT (diagonals). Left is the diagonal on the zodiacal "
        "(clockwise) side, right the one on the retrograde (anticlockwise) side. Corner-vowel cells are the end of a diagonal. Which lines operate and which cells they strike depends on the school."),
    "schools": {
        "all_three": "Rao (Vedic Astrology: An Integrated Approach, ch.26) and Jagannatha Hora: all three lines, every cell on them (stars, consonants, rasis, vowels, tithi/vara cells).",
        "classical_single": "Phaladeepika XXVI.48 with the Horaratna/Rajavijaya verses: one line only. Retrograde -> right, swift -> left, mean -> front; Rahu/Ketu always right, Sun/Moon always left. "
                            "'In the two sides the vedha may be with a star, a consonant, a rasi or a vowel and not with others', so the side lines skip the tithi/vara cells (option "
                            "sides_include_tithi_vara=true includes them, as some calculators do); the front line strikes only the opposite nakshatra. Checked: a planet in Mrigashira "
                           "reaches Cancer, Leo, ka, pa, Chitra (left), a, la, Revati (right) and Uttara Ashadha (front), exactly the nine points of the verse.",
        "predominance": "All three lines exist; motion decides which predominates. Luminaries never pierce backward, the nodes never pierce forward (Rath/SJC teaching as summarised by modern calculators; "
                        "least well documented of the three).",
    },
    "motion": (
        "Mars, Mercury, Jupiter, Venus, Saturn: retrograde (speed < 0), swift (speed > 1.25 x mean daily motion), else mean. The 1.25 threshold is an implementation choice: the classics say "
        "'swift' (atichari/shighra) without a number. Mean motion: Mars 0.524, Jupiter 0.0831, Saturn 0.0335, Mercury and Venus 0.9856 (the Sun's mean, which is their geocentric mean). "
        "Rahu/Ketu are always retrograde, Sun/Moon always direct."),
    "nature": {
        "natural": "Malefic: Saturn, Sun, Mars, Rahu, Ketu. Benefic: Jupiter, Venus. Moon and Mercury are conditional. Note that Rao's own text simply lists Moon, Mercury, Jupiter and Venus as "
                   "benefic: moon_rule=always_benefic with mercury_rule=always_benefic reproduces that; the defaults add the classical phase/company conditions.",
        "moon": "tithi_band (default, the manuals' precise boundary): malefic from Krishna Ekadashi through Shukla Chaturthi (tithi 26-30 and 1-4), benefic Shukla Panchami to Krishna Dashami. "
                "paksha: waning (tithi 16-30) malefic, as Phaladeepika words it. always_benefic: ignore phase.",
        "mercury": "with_malefic (default): malefic when in the same sign as a natural malefic. always_benefic: Phaladeepika's literal list (only Saturn, Sun, Rahu, Ketu, Mars malefic).",
        "strength": "Phaladeepika XXVI: retrograde vedha is two-fold, exalted three-fold, swift the usual, debilitated half. Applied as multipliers (retrograde x2 for the five true planets only, "
                    "exalted x3, debilitated x0.5, multiplied if more than one applies: the combination is an implementation choice).",
        "offset": "A favourable vedha can nullify an adverse one: when benefic weight >= malefic weight on a point its status is 'mitigated'.",
    },
    "references": {
        "natal_points": "janma nakshatra (Moon's star), rasi (Moon's sign unless another is given), first akshara and vowel of the name, janma tithi group, janma vara; optionally special nakshatras "
                        "and the 'karma tithi' (10 x (Moon-Sun) -> tithi) and 'dhana tithi' (2 x (Moon-Sun) -> tithi) that Rao uses for career and wealth questions.",
        "lagna_and_houses": "With a natal place the lagna sign is added as a reference (Rao: 'the rasi occupied by lagna or any house of interest'), and `houses` (e.g. [5, 10]) adds the sign of those "
                            "houses counted whole-sign from the lagna. Arudha lagna, GL and other special points can be passed as `extra_rasis`.",
        "special_nakshatras": "Counted from janma = 1. Both schemes also carry Naidhana (7th, the Vadha tara; Rao's 'naidhana nakshatra' of example 8). Names accepted with variant spellings "
                              "(Vainasika = Vinashika, Vadha = Naidhana). phaladeepika_28 (default, Abhijit counted): Sampat 2, Karma 10, Sanghatika 16, Samudayika 18, Adhana 19, Vinashika 23, Manasa 25, Jati 26, Desha 27, Abhisheka 28. "
                              "rao_27 (Abhijit skipped): Jati 4, Karma 10, Desha 12, Abhisheka 13, Sanghatika 16, Samudayika 18, Adhana 19, Vinashika 22, Manasa 25. Both are published; they conflict.",
        "name": "Roman names are read phonetically in the Indian way; d and t are taken as dental, so retroflex ड/ट need the `akshara` override (or Devanagari input). Vowel-initial names use the 'a' akshara cell.",
        "letters_without_a_cell": "Fourteen consonants (and the conjunct tra) have no cell of their own. b, sh, Sh live with v, s, kh. gha, chha, nga (and tra) are pierced by a planet in Ardra; Na and Tha by one in Hasta; dha, pha, Dha by one in "
                                  "Purva Ashadha; tha, jha, nya by one in Uttara Bhadrapada (Rao). Paired letters pierce together: b/v, s/sh, kh/Sh, j/y, nga/tra; vowels pair a/aa, i/ee, u/uu, ri/rii, lri/lrii.",
    },
    "results_classical": {
        "by_graha": "Sun grief or misunderstanding; Mars loss of wealth; Saturn pain and ailments; Rahu/Ketu obstructions; Moon mixed; Mercury sharper intellect; Jupiter many good events and gains; "
                    "Venus: enjoyment (Phaladeepika) or fear from rivals (Mansagari) - the sources differ.",
        "by_count": "Mansagari: one vedha friction, two loss of wealth, three defeat or failure, four the gravest result; for a malefic: one misunderstanding or jealousy, two loss, three illness. "
                    "The tools report these as 'classical readings' of the pierced-point count, never as predictions.",
        "by_point": "Janma nakshatra pierced: travel or aimless wandering; akshara: loss; svara: illness; tithi: fear; rasi: great opposition. Special nakshatras at the start of a work: Karma difficulty, "
                    "Adhana mental affliction, Vinashika strife with relatives, Samudayika various difficulties, Sanghatika losses.",
        "use": "Rao advises predicting only when two or three natal references are pierced by benefics (or malefics) and the dasas and Tajaka charts agree; one pierced point alone supports nothing.",
    },
    "limits": [
        "A vedha is a classical transit indication, not a prediction; weigh it with dasa, the natal chart and common sense. The tools never claim certainty.",
        "The schools disagree (see `schools`); use compare_vedha_schools to see how much the choice matters for a given sky.",
        "The grid and rules come from published traditions; the Hasta letter list in Rao's text is garbled in the available copy, so only the two clearly printed letters are used.",
        "Swiss Ephemeris (Moshier fallback ~1 arcsec for planets) with the chosen ayanamsa; Lahiri by default. The Moon changes nakshatra about daily, so birth-time accuracy matters for the janma star near a boundary.",
        "Vara is the Hindu day (sunrise to sunrise) by default; it needs latitude/longitude, otherwise the civil weekday is used and a note says so.",
        "No remedial or medical advice is given.",
    ],
    "sources": [
        "Wikipedia, 'Sarvatobhadra Chakra' (printed 9x9 grid; Mansagari-derived rules; M.K. Agrawal, Mystics of Sarvatobhadra Chakra and Astrological Predictions).",
        "P.V.R. Narasimha Rao, Vedic Astrology: An Integrated Approach, ch.26 (as reproduced at astroveda.wikidot.com/sarvatobhadra-chakra): vedha lines, special principles, worked examples 7-10.",
        "Mantreswara, Phaladeepika ch.XXVI (Sarvatobhadra verses; Sastri/Ojha editions): direction by motion, left/right/front, strength multipliers, benefics and malefics.",
        "Janardan Harji, Mansagari (Trilokyadeepika Chakra): results by number of vedhas and by point.",
        "Narapatijaya Charya, Svarodaya (81-cell chakra); Brahmayamala Tantra as the claimed origin.",
        "Sanjay Rath / SJC teaching and Jagannatha Hora, as summarised by public calculators, for the 'predominance' reading.",
    ],
    "errata_and_notes": [
        "The grid as printed on Wikipedia repeats 'ri' and 'lri' glyphs; the 16 distinct vowels are recovered from the clockwise dealing rule (checked against the pairs a/aa, i/ee, u/uu).",
        "The Wikidot page lists Poorna tithis as 5, 10, 15, 20, 30 (25 omitted): a typo; 25 is Poorna.",
        "The 'a' cell on the east wall (row 2, col 7) is an akshara cell; the Phaladeepika commentary calls it a vowel.",
    ],
}
