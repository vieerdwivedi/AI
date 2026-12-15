"""Research addendum for the Remedies MCP server (second research pass, 2026-12-07).

Holds what was found while checking the items the first pass had only `recalled_standard`:
new sources, new paraphrased passages, new recorded disagreements, a glossary, the nakshatra / ghatika constants used by
`evaluate_birth_shanti`, and a dated research log that `verification_report` prints.
"""

RESEARCH_DATE = "2026-12-07"

# --------------------------------------------------------------------------- new sources (merged into rm_sources.SOURCES by the engine)
NEW_SOURCES = [
    {"id": "navagraha_wiki", "title": "Navagraha temples in Tamil Nadu (Wikipedia)", "kind": "reference", "tradition": "popular", "date": "n/a",
     "url": "https://en.wikipedia.org/wiki/Navagraha_temples_in_Tamil_Nadu", "opened": True, "reliability": "medium",
     "note": "Table of the nine temples with graha and weekday: Suryanar Kovil (Sun, Sunday), Thingalur (Moon, Monday), Vaitheeswaran Koil (Mars, Tuesday), Tiruvenkadu (Mercury, Wednesday), Alangudi (Jupiter, Thursday); "
             "Kanjanoor named as Venus's temple. All lie in the Kumbakonam-Mayiladuthurai region (Thanjavur district)."},
    {"id": "maharashtra_act_2013", "title": "Maharashtra Prevention and Eradication of Human Sacrifice and other Inhuman, Evil and Aghori Practices and Black Magic Act, 2013 (India Code)", "kind": "legal", "tradition": "Indian law", "date": "enacted 20 Dec 2013",
     "url": "https://www.indiacode.nic.in/handle/123456789/15787", "opened": True, "reliability": "high",
     "note": "Act No. XXX of 2013. Section 3 bars committing, promoting or propagating the practices in its Schedule; its definitions cross-refer to the Drugs and Magic Remedies (Objectionable Advertisements) Act, 1954. The Schedule was not read in full."},
    {"id": "karnataka_act_2017_news", "title": "Karnataka's Anti-Superstition Bill: what it bans (The Quint explainer, Nov 2017)", "kind": "news", "tradition": "Indian law", "date": "2017",
     "url": "https://www.thequint.com/explainers/all-you-need-to-know-about-karnatakas-anti-superstition-bill", "opened": True, "reliability": "low",
     "note": "The Karnataka Prevention and Eradication of Inhuman Evil Practices and Black Magic Bill 2017 passed the assembly on 16 Nov 2017, modelled on Maharashtra's law, with a listed set of practices. News page; commencement date not given."},
    {"id": "ishvaram_mangal_marriage", "title": "Mangal Dosha in marriage: the classical view (ishvaram.com)", "kind": "practitioner_site", "tradition": "popular manual", "date": "2026",
     "url": "https://ishvaram.com/mangal-dosha-calculator/marriage/", "opened": True, "reliability": "low",
     "note": "States that North Indian practice counts five Manglik houses (1, 4, 7, 8, 12) and South Indian practice (Tamil Nadu, Karnataka) adds the 2nd; lists mutual dosha and own/exalted Mars as cancellations; advises a checklist rather than a yes/no label."},
    {"id": "aaps_mangal", "title": "How is Mangal dosha cancelled? (aaps.space)", "kind": "practitioner_site", "tradition": "popular manual", "date": "n/a",
     "url": "https://aaps.space/blog/mangal-dosha-cancellation/", "opened": True, "reliability": "low",
     "note": "A numbered list of 13 cancellation rules: own/exalted Mars, Jupiter conjunction or aspect, Chandra-Mangal yoga, Mars in a sign of Jupiter in the 8th house and others. Used only to record that long lists circulate."},
    {"id": "dekhopanchang_kalasarpa", "title": "Kaal Sarpa Dosha (dekhopanchang.com)", "kind": "practitioner_site", "tradition": "popular manual", "date": "n/a",
     "url": "https://dekhopanchang.com/en/learn/kaal-sarp", "opened": True, "reliability": "low",
     "note": "Says Kala Sarpa is NOT in BPHS, Phaladipika or Jataka Parijata, describes it as post-classical (18th-19th century in one page), splits full (poorna) from partial (anshik) and Rahu-to-Ketu from Ketu-to-Rahu (Kaal Amrita), "
             "and quotes a verse it attributes to a medieval 'Manasagari'. The attribution was not verified."},
    {"id": "jagannathhora_kalasarpa", "title": "Kaal Sarp Dosha: complete guide (jagannathhora.com)", "kind": "essay", "tradition": "Parāśarī Jyotiṣa", "date": "n/a",
     "url": "https://jagannathhora.com/kaal-sarp-dosha-complete-guide/", "opened": True, "reliability": "low",
     "note": "States BPHS has 'sarpa-shapa' (serpent-curse) chapters on a narrow Rahu-in-5th combination, not the popular rule, and reports B.V. Raman and K.N. Rao rejecting the dosha. Secondhand report; the quotations were not checked."},
    {"id": "sadesati_wiki", "title": "Sade Sati (Wikipedia)", "kind": "reference", "tradition": "popular", "date": "n/a",
     "url": "https://en.wikipedia.org/wiki/Sade_Sati", "opened": True, "reliability": "medium", "note": "Defines Sade-Sati as the 7.5-year period of Saturn."},
    {"id": "sadesati_panchangbodh", "title": "Shani Sade Sati (panchangbodh.com)", "kind": "practitioner_site", "tradition": "popular manual", "date": "n/a",
     "url": "https://panchangbodh.com/shani-sade-sati", "opened": True, "reliability": "low",
     "note": "12th, 1st, 2nd from the Moon, about 2.5 years per sign; Dhaiya = 4th (Kantaka) or 8th (Ashtama); Saturn's cycle about 29.5 years; says most people live through it two or three times."},
    {"id": "shreekundli_saturn", "title": "Beyond Sade Sati: Ashtama Shani, Kantaka Shani and Saturn's other hard transits (shreekundli.com)", "kind": "practitioner_site", "tradition": "popular manual", "date": "n/a",
     "url": "https://www.shreekundli.com/blog/dasha-sade-sati/ashtama-shani-kantaka-shani-beyond-sade-sati", "opened": True, "reliability": "low",
     "note": "Lists the 4th (Ardhashtama / Kantaka), 8th (Ashtama) and, as a further position, the 10th from the Moon as named Saturn transits."},
    {"id": "bphs_archive_toc", "title": "BPHS English ebook text on archive.org (table of contents of the Santhanam-style numbering)", "kind": "primary_text", "tradition": "Parāśarī Jyotiṣa", "date": "n/a",
     "url": "https://archive.org/stream/ParasharaHoraSastra/BrihatParasharaHoraSastraVedicAstrologyEbook_djvu.txt", "opened": True, "reliability": "medium",
     "note": "Contents list: Ch. 90 Sankranti birth, 91 births in eclipses, 92 Gandanta birth, 93 Abhukta Mula birth, 94 Jyeshtha Gandanta birth. Confirms the Santhanam-style numbers used in this server."},
    {"id": "gandanta_pijan", "title": "Gandanta (barbarapijan.com): exegesis of BPHS ch. 92 (Ranjan ed., 1995, pp. 1026-1028)", "kind": "essay", "tradition": "Parāśarī Jyotiṣa", "date": "n/a",
     "url": "https://barbarapijan.com/bpa/Amsha/gandanta.htm", "opened": True, "reliability": "low",
     "note": "Gives one ghatika as 800'/60 = 13.33 arc-minutes. Says verse 3 puts nakshatra gandanta at the last 2 ghatikas of Revati / Ashlesha / Jyeshtha and the first 2 of Ashwini / Magha / Mula, and verse 5 puts abhukta-mula at the last 6 ghatikas of Jyeshtha and the first 8 of Mula. "
             "The author also warns that BPHS is a compilation and part of it is cultural 'barnacle'."},
    {"id": "gandanta_varahamihira", "title": "Gandanta: the junction of fire and water (varahamihira.blogspot.com, 2004)", "kind": "essay", "tradition": "Parāśarī Jyotiṣa", "date": "2004",
     "url": "https://varahamihira.blogspot.com/2004/09/gandanta-junction-of-fire-water.html", "opened": True, "reliability": "low",
     "note": "Gives the general gandanta span as the last 5 ghatikas of the water-sign nakshatra and the first 3 of the fire-sign nakshatra (66.67' + 40'), and credits Narada with abhukta-mula as the last 2 ghatikas of Jyeshtha and the first 2 of Mula."},
    {"id": "gandanta_vedanga", "title": "Inauspicious birth yogas and their remedial measures (vedanga-jotish.pages.dev)", "kind": "practitioner_site", "tradition": "popular manual", "date": "n/a",
     "url": "https://vedanga-jotish.pages.dev/en/blog/inauspicious-birth-yogas-remedies/", "opened": True, "reliability": "low",
     "note": "Gives abhukta-mula as the last 5 ghatikas of Jyeshtha and the first 8 of Mula, and a Moola shanti timing of the 12th day, an auspicious day, or the end of the 8th year."},
    {"id": "drikpanchang_gandmool", "title": "Ganda Moola nakshatra (drikpanchang.com)", "kind": "practitioner_site", "tradition": "popular manual", "date": "2025-2026",
     "url": "https://www.drikpanchang.com/panchang/gandamool-dates-timings.html", "opened": True, "reliability": "low",
     "note": "Names the six Ganda-Moola nakshatras (Ashwini, Ashlesha, Magha, Jyeshtha, Moola, Revati), the three junctions (Ashlesha-Magha, Jyeshtha-Moola, Revati-Ashwini) and the usual shanti timing of the 27th day after birth, when the nakshatra recurs."},
    {"id": "mahamrityunjaya_wiki", "title": "Mahamrityunjaya Mantra (Wikipedia)", "kind": "reference", "tradition": "Vedic", "date": "n/a",
     "url": "https://en.wikipedia.org/wiki/Mahamrityunjaya_Mantra", "opened": True, "reliability": "medium",
     "note": "A verse of the Rigveda (RV 7.59.12), addressed to Tryambaka (Rudra, identified with Shiva), attributed to Vasishtha; used in japa and homa."},
]

# --------------------------------------------------------------------------- new paraphrased passages (merged into rm_traditions.TEXT_PASSAGES)
NEW_TEXT_PASSAGES = [
    {"id": "gandanta-spans", "work": "gandanta_pijan", "ref": "BPHS ch. 92 (Ranjan ed.): the extent of nakṣatra gaṇḍānta, as paraphrased on two practitioner pages", "verification": "secondary_online",
     "paraphrase": "Gaṇḍānta is the junction between a water-sign nakṣatra and the next fire-sign one (Revatī-Aśvinī, Āśleṣā-Maghā, Jyeṣṭhā-Mūla). One paraphrase of BPHS gives 2 ghaṭikās each side (about 26.7 arc-minutes per side); "
                    "another article gives the last 5 ghaṭikās of the water-sign nakṣatra plus the first 3 of the fire-sign one (66.7' + 40'). One ghaṭikā is 1/60 of a nakṣatra, about 13.33 arc-minutes. Tithi and lagna gaṇḍānta are separate categories.", "topics": ["gandanta", "birth", "ghatika"]},
    {"id": "abhukta-mula-spans", "work": "gandanta_pijan", "ref": "Abhukta-mūla: the span, as reported by four sources", "verification": "secondary_online",
     "paraphrase": "Four counts are reported for the junction of Jyeṣṭhā and Mūla: 1 ghaṭikā each side (credited to Bṛhaspati), 2 each side (credited to Nārada), the last 5 of Jyeṣṭhā and the first 8 of Mūla (a practitioner article), and the last 6 of Jyeṣṭhā and the first 8 of Mūla (BPHS 92.5 as quoted on one page; the Ranjan-edition paraphrase on another page also gives 6 and 8). "
                    "In arc terms that is anything from about 0.4 to 3.1 degrees, so a Moon position near the junction can fall inside one count and outside another.", "topics": ["abhukta-mula", "gandanta", "ghatika"]},
    {"id": "ganda-mula-six", "work": "drikpanchang_gandmool", "ref": "The six Ganda-Mūla nakṣatras and the timing of their śānti", "verification": "secondary_online",
     "paraphrase": "Birth with the Moon in Aśvinī, Āśleṣā, Maghā, Jyeṣṭhā, Mūla or Revatī is called Ganda-Mūla birth. The commonest popular timing for the śānti is the 27th day after birth, when the Moon returns to the birth nakṣatra; one page gives the 12th day, an auspicious day, or the end of the 8th year, and another says it may be done in adulthood at a suitable muhūrta. "
                    "These pages stress that a Ganda-Mūla birth is not automatically harmful and that the chart as a whole should be read.", "topics": ["ganda-mula", "birth", "shanti"]},
    {"id": "mahamrityunjaya-source", "work": "mahamrityunjaya_wiki", "ref": "Rigveda 7.59.12: the verse behind the Mahāmṛtyuñjaya mantra", "verification": "verified_online",
     "paraphrase": "The mantra is a single ṛc (RV 7.59.12), addressed to Tryambaka, an epithet of Rudra identified with Śiva, and attributed to Vasiṣṭha; it opens 'tryambakaṃ yajāmahe'. It is used in japa and homa. "
                    "The Purāṇic and popular 'for severe periods' use in graha-śānti, and the large japa counts quoted on seller pages, are later conventions rather than anything in the Vedic verse.", "topics": ["mantra", "mahamrityunjaya", "vedic", "japa"]},
    {"id": "kala-sarpa-status", "work": "dekhopanchang_kalasarpa", "ref": "Kāla-sarpa: where it is and is not found", "verification": "secondary_online",
     "paraphrase": "Several practitioner pages state that Kāla-sarpa as a planetary-containment rule is absent from BPHS, Phaladīpikā and Jātaka-pārijāta, and describe it as a later formulation; one site names a medieval text as its source but this was not verified. "
                    "BPHS's sarpa-śāpa chapters concern a narrower serpent-curse combination. Sites that sell the pūjā usually acknowledge this in passing and call it a living tradition rather than settled classical doctrine.", "topics": ["kala sarpa", "dosha", "bphs"]},
    {"id": "sade-sati-rule", "work": "sadesati_panchangbodh", "ref": "Sāḍhe-sātī and Dhaiyā: the rule as practitioner pages state it", "verification": "secondary_online",
     "paraphrase": "Sāḍhe-sātī begins when Saturn enters the sign before the natal Moon sign, continues through the Moon sign, and ends when Saturn leaves the following sign; about 2.5 years per sign, 7.5 in all. Dhaiyā is Saturn in the 4th or 8th sign from the Moon, about 2.5 years each. "
                    "Saturn's circuit takes about 29.5 years, so the pattern recurs about once per circuit. Which signs and which names count beyond these is not uniform (one page adds the 10th).", "topics": ["sade sati", "saturn", "transit", "dosha"]},
]

# --------------------------------------------------------------------------- new recorded disagreements (merged into rm_evidence.DISAGREEMENTS)
NEW_DISAGREEMENTS = [
    {"id": "abhukta-mula-span", "topic": "How long is the abhukta-mūla span at the Jyeṣṭhā-Mūla junction?",
     "variants": [{"claim": "1 ghaṭikā at the end of Jyeṣṭhā and 1 at the start of Mūla (credited to Bṛhaspati)", "sources": ["gandanta_pijan"]},
                  {"claim": "2 + 2 ghaṭikās (credited to Nārada)", "sources": ["gandanta_varahamihira"]},
                  {"claim": "5 + 8 ghaṭikās (a practitioner article)", "sources": ["gandanta_vedanga"]},
                  {"claim": "6 + 8 ghaṭikās (BPHS 92.5 as quoted on one page, and the Ranjan-edition paraphrase)", "sources": ["gandanta_pijan"]}],
     "note": "From about 0.4 to 3.1 degrees in total. evaluate_birth_shanti reports every count so a reader can see how sensitive a given Moon position is."},
    {"id": "gandanta-span", "topic": "How wide is nakṣatra gaṇḍānta?",
     "variants": [{"claim": "2 ghaṭikās each side of the junction (BPHS ch. 92 as paraphrased)", "sources": ["gandanta_pijan"]},
                  {"claim": "The last 5 ghaṭikās of the water-sign nakṣatra and the first 3 of the fire-sign one", "sources": ["gandanta_varahamihira"]}],
     "note": "Both are tiny arcs (about 0.9 and 1.8 degrees in all). The sidereal longitude depends on the ayanamsa, which differs by up to about a degree between schools."},
    {"id": "mool-shanti-timing", "topic": "When should the Ganda-Mūla śānti be done?",
     "variants": [{"claim": "On the 27th day after birth, when the Moon returns to the birth nakṣatra", "sources": ["drikpanchang_gandmool"]},
                  {"claim": "On the 12th day, an auspicious day, or at the end of the 8th year", "sources": ["gandanta_vedanga"]},
                  {"claim": "At any auspicious muhūrta later in life if it was missed", "sources": ["drikpanchang_gandmool"]}],
     "note": "No timing is common to all the pages seen. None gives evidence that the timing changes any outcome."},
    {"id": "sade-sati-extra-houses", "topic": "Which Saturn transits count besides the 12th, 1st and 2nd?",
     "variants": [{"claim": "The 4th and 8th from the Moon (Dhaiyā)", "sources": ["sadesati_panchangbodh", "shreekundli_saturn"]},
                  {"claim": "The 4th, the 8th and also the 10th from the Moon, with 'Kaṇṭaka Śani' used for the 4th and for the 10th", "sources": ["shreekundli_saturn"]}],
     "note": "evaluate_dosha('sade-sati') flags the 10th separately so it is not mixed with the core rule."},
    {"id": "mangal-age-28", "topic": "Does Maṅgala dosha weaken after the age of 28?",
     "variants": [{"claim": "Yes: traditional texts are said to say it reduces significantly after 28", "sources": ["ishvaram"]},
                  {"claim": "Age is only a supporting factor read beside the real cancellation conditions; it does not cancel the dosha by itself", "sources": []}],
     "note": "Not tested by evaluate_dosha. The first claim could not be traced to a verse in the sources seen."},
]

# --------------------------------------------------------------------------- research log (printed by verification_report)
RESEARCH_LOG = [
    {"id": "r1-gandanta", "date": RESEARCH_DATE, "question": "What do sources say about the extent of gaṇḍānta and abhukta-mūla, and where do the BPHS chapters sit?",
     "found": "Chapter order confirmed on an archive.org BPHS text (90 Saṃkrānti, 91 eclipses, 92 Gaṇḍānta, 93 Abhukta-mūla, 94 Jyeṣṭhā gaṇḍānta). The spans are NOT uniform: 2+2 ghaṭikās for nakṣatra gaṇḍānta (BPHS 92 paraphrase) or 5+3 (another article); abhukta-mūla 1+1 (Bṛhaspati), 2+2 (Nārada), 5+8 or 6+8.",
     "changed": "Corrected the old 'about two ghaṭīs each' note; upgraded both rows from recalled_standard to secondary_online; added 3 disagreement records, 3 passages and the evaluate_birth_shanti tool.", "sources": ["bphs_archive_toc", "gandanta_pijan", "gandanta_varahamihira", "gandanta_vedanga", "drikpanchang_gandmool"]},
    {"id": "r2-mangal", "date": RESEARCH_DATE, "question": "Which cancellations of Maṅgala dosha are named, and which house sets are used?",
     "found": "Every page seen names mutual dosha and own/exalted Mars; most add Jupiter's conjunction or aspect; several add Mars in a Jupiter sign, Mars in the 2nd in Gemini/Virgo, Chandra-Maṅgala yoga and a strong 7th lord. North Indian practice counts five houses, South Indian six. An 'age 28' rule circulates but one page says it cancels nothing alone.",
     "changed": "Extended the cancellation list, replaced two recalled_standard tags with secondary_online, made evaluate_dosha test five cancellations and list the rest as untested.", "sources": ["ishvaram_mangal_marriage", "aaps_mangal", "ishvaram"]},
    {"id": "r3-kalasarpa", "date": RESEARCH_DATE, "question": "Is Kāla-sarpa classical?",
     "found": "Four practitioner pages say it is not in BPHS or Phaladīpikā; one dates it to the 18th-19th century; one quotes a verse from a medieval text it names 'Mānasāgarī' (unverified); a practitioner essay reports B.V. Raman and K.N. Rao rejecting it. BPHS has sarpa-śāpa chapters on a narrower combination.",
     "changed": "Rewrote classical_basis (still confidence 'low'), added the full/partial/reverse distinction that evaluate_dosha now reports.", "sources": ["dekhopanchang_kalasarpa", "jagannathhora_kalasarpa"]},
    {"id": "r4-sadesati", "date": RESEARCH_DATE, "question": "Is the Sāḍhe-sātī rule and its frequency stated consistently?",
     "found": "Yes for the core rule (Saturn in the 12th, 1st, 2nd from the Moon sign, about 7.5 years, Saturn's circuit about 29.5 years) and for Dhaiyā (4th, 8th). Frequency is stated as 'two or three times in a lifetime' by some pages and 'one or two in adult life' by others. One page also lists the 10th from the Moon.",
     "changed": "Added the naming and 10th-house variant; softened the 'once or twice' sentence.", "sources": ["sadesati_wiki", "sadesati_panchangbodh", "shreekundli_saturn"]},
    {"id": "r5-mrityunjaya", "date": RESEARCH_DATE, "question": "Where does the Mahāmṛtyuñjaya mantra come from?",
     "found": "Rigveda 7.59.12, addressed to Tryambaka (Rudra/Śiva), attributed to Vasiṣṭha; the graha-śānti use is later.", "changed": "Added the passage mahamrityunjaya-source.", "sources": ["mahamrityunjaya_wiki"]},
    {"id": "r6-temples", "date": RESEARCH_DATE, "question": "Are the Tamil Nadu Navagraha temples correctly named?",
     "found": "Wikipedia's table confirms Sūriyanār Kōvil, Tingaḷūr, Vaitheeswaran Kōvil, Tiruvenkāḍu and Āluṅguḍi with their weekdays and names Kañjanūr for Venus; Tirunallāru, Tirunāgeśvaram and Keezhperumpallam appear on several secondary lists.",
     "changed": "Six temple_verification tags moved to verified_online; the tradition record's caveat rewritten.", "sources": ["navagraha_wiki", "hindutone"]},
    {"id": "r7-law", "date": RESEARCH_DATE, "question": "Are the state anti-superstition laws real and correctly dated?",
     "found": "Maharashtra Act No. XXX of 2013, enacted 20 December 2013, confirmed on India Code and cross-refers to the 1954 Act. Karnataka's bill passed its assembly on 16 November 2017; the commencement date is not in the pages seen.",
     "changed": "Upgraded the legal record to verified_online and stated what was not verified (Karnataka commencement, Schedules).", "sources": ["maharashtra_act_2013", "karnataka_act_2017_news"]},
]

KNOWN_GAPS = [
    "BPHS remedial chapters (84-96) were not readable in full online; only chapter lists, a few verse openings and secondary paraphrases were seen.",
    "Verse-level wording of Yājñavalkya, Matsya, Agni and Garuḍa passages was not re-checked beyond what the build pages showed; Matsya is read in a condensed translation.",
    "No Parāśarī-specific controlled test of astrological remedies was found; the evidence records cover natal-chart personality matching, mantra meditation and gem treatments only.",
    "Yantra, kavaca and rudrākṣa 'mukhi' tables were not traced to classical sources.",
    "Karnataka's anti-superstition law: commencement date and Schedule not verified. Maharashtra's Schedule was not read in full.",
    "The 'age 28' Maṅgala rule, the 'Mānasāgarī' Kāla-sarpa verse and the B.V. Raman / K.N. Rao statements are reported secondhand.",
    "Rahu/Ketu weekdays, Mars's grain and japa counts are recorded as disagreements, not resolved.",
]

# --------------------------------------------------------------------------- nakshatra / ghatika constants for evaluate_birth_shanti
NAKSHATRAS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta",
              "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
              "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"]
NAKSHATRA_SPAN_DEG = 360.0 / 27          # 13 deg 20 min
GHATIKA_DEG = NAKSHATRA_SPAN_DEG / 60.0  # 800 arc-minutes / 60 = 13.33 arc-minutes
GANDA_MULA_NAKSHATRAS = ["Ashwini", "Ashlesha", "Magha", "Jyeshtha", "Mula", "Revati"]

# Junction longitudes (sidereal): water-sign nakshatra ends / fire-sign nakshatra starts.
GANDANTA_JUNCTIONS = [
    {"name": "Revatī-Aśvinī", "longitude": 0.0, "classification": "Sva (self) gaṇḍānta in one classification"},
    {"name": "Āśleṣā-Maghā", "longitude": 120.0, "classification": "Mātṛ (mother) gaṇḍānta in one classification"},
    {"name": "Jyeṣṭhā-Mūla", "longitude": 240.0, "classification": "Pitṛ (father) gaṇḍānta in one classification"},
]
# (ghatikas before the junction, ghatikas after it)
GANDANTA_SPAN_VARIANTS = {
    "2+2 (BPHS ch. 92 as paraphrased)": (2, 2),
    "5+3 (water-sign nakshatra end + fire-sign nakshatra start; practitioner article)": (5, 3),
}
ABHUKTA_MULA_SPAN_VARIANTS = {
    "1+1 (Bṛhaspati)": (1, 1),
    "2+2 (Nārada)": (2, 2),
    "5+8 (practitioner article)": (5, 8),
    "6+8 (BPHS 92.5 as quoted)": (6, 8),
}

# --------------------------------------------------------------------------- glossary
GLOSSARY = [
    {"id": "graha", "term": "graha", "iast": "graha", "gloss": "'Seizer': one of the nine bodies of Jyotiṣa (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu). Rahu and Ketu are the lunar nodes, not bodies.", "aliases": ["planet", "navagraha"]},
    {"id": "upaya", "term": "upāya / parihāra", "iast": "upāya", "gloss": "A remedy: a practice prescribed to reduce an affliction a chart is read as showing. 'Upay' is the Lal Kitab spelling.", "aliases": ["upay", "remedy", "pariharam"]},
    {"id": "japa", "term": "japa", "iast": "japa", "gloss": "Repeating a mantra a counted number of times, usually on a 108-bead mālā.", "aliases": ["jap", "chanting"]},
    {"id": "mantra", "term": "mantra", "iast": "mantra", "gloss": "A sacred formula or verse. Vedic verses are the oldest layer; 'namaḥ' forms and bīja forms are later.", "aliases": []},
    {"id": "bija", "term": "bīja mantra", "iast": "bīja", "gloss": "A 'seed' mantra built from short syllables (e.g. hrāṃ, krāṃ); the three-seed planetary forms come from manuals with no certain scriptural source.", "aliases": ["beej", "beeja"]},
    {"id": "stotra", "term": "stotra", "iast": "stotra", "gloss": "A hymn of praise recited aloud, longer than a mantra (e.g. Āditya-hṛdayam).", "aliases": ["chalisa", "stuti"]},
    {"id": "dana", "term": "dāna", "iast": "dāna", "gloss": "Charity: giving to others as a religious act; weekday- and planet-linked gifts are listed in the Purāṇas and in popular manuals.", "aliases": ["daan", "donation", "charity"]},
    {"id": "vrata", "term": "vrata", "iast": "vrata", "gloss": "A vow or observance, often a fast or restricted meal pattern on a fixed day.", "aliases": ["vrat", "upavasa", "fast"]},
    {"id": "puja", "term": "pūjā", "iast": "pūjā", "gloss": "Worship with offerings. A full graha pūjā is led by a priest.", "aliases": ["pooja", "worship"]},
    {"id": "homa", "term": "homa / havan", "iast": "homa", "gloss": "A fire offering in which twigs, ghee and grains are offered with mantras.", "aliases": ["havan", "hom", "fire ritual"]},
    {"id": "yajna", "term": "yajña", "iast": "yajña", "gloss": "Sacrifice or ritual; 'graha-yajña' is the full ritual for the nine grahas.", "aliases": ["yagya", "yagna"]},
    {"id": "graha-shanti", "term": "graha-śānti", "iast": "graha-śānti", "gloss": "'Pacifying the grahas': the set of rites and offerings aimed at lessening an affliction.", "aliases": ["navagraha shanti", "graha shanti"]},
    {"id": "samidha", "term": "samidhā", "iast": "samidhā", "gloss": "A twig of a prescribed tree used as fuel in a homa; each graha has its own plant.", "aliases": ["samidh"]},
    {"id": "vedi", "term": "vedī", "iast": "vedī", "gloss": "The raised platform or diagram on which the grahas' images or symbols are placed for the rite.", "aliases": ["mandala"]},
    {"id": "naivedya", "term": "naivedya", "iast": "naivedya", "gloss": "Food offered to a deity and then shared.", "aliases": ["prasad"]},
    {"id": "adhidevata", "term": "adhidevatā / pratyadhidevatā", "iast": "adhidevatā", "gloss": "The presiding and the associate deity of a graha in the Matsya Purāṇa scheme.", "aliases": ["pratyadhidevata", "presiding deity"]},
    {"id": "avatara", "term": "avatāra", "iast": "avatāra", "gloss": "A descent of Viṣṇu; BPHS ch. 2 derives one avatāra from each graha, the basis for the view that worshipping it is the Parāśara remedy.", "aliases": ["incarnation"]},
    {"id": "ratna", "term": "ratna / uparatna", "iast": "ratna", "gloss": "A gem (ratna) or a cheaper substitute stone (uparatna) assigned to a graha.", "aliases": ["gem", "gemstone", "uparatna", "navaratna", "navratan"]},
    {"id": "rudraksha", "term": "rudrākṣa", "iast": "rudrākṣa", "gloss": "The seed of the Elaeocarpus tree, used as a mālā for counting japa; 'mukhi' faces are marketed as planet-linked.", "aliases": ["rudraksh"]},
    {"id": "yantra", "term": "yantra / kavaca", "iast": "yantra", "gloss": "A diagram (yantra) or protective hymn-amulet (kavaca) used in worship.", "aliases": ["kavach", "kavacha"]},
    {"id": "dosha", "term": "doṣa", "iast": "doṣa", "gloss": "A fault or affliction: in popular Jyotiṣa, a named chart combination (Maṅgala, Kāla-sarpa, Pitṛ) read as adverse.", "aliases": ["dosh"]},
    {"id": "bhanga", "term": "bhaṅga", "iast": "bhaṅga", "gloss": "Cancellation: a condition under which a dosha is said not to operate.", "aliases": ["parihara", "cancellation", "exception"]},
    {"id": "manglik", "term": "Maṅglik", "iast": "māṅgalika", "gloss": "A person whose chart meets the Maṅgala-dosha rule (Mars in certain houses).", "aliases": ["mangalik", "kuja dosha"]},
    {"id": "kala-sarpa", "term": "Kāla-sarpa", "iast": "kāla-sarpa", "gloss": "The popular label for all seven planets lying on one side of the Rahu-Ketu axis; not found in BPHS.", "aliases": ["kaal sarp", "kalsarp"]},
    {"id": "sade-sati", "term": "Sāḍhe-sātī", "iast": "sāḍhe-sātī", "gloss": "'Seven and a half': Saturn's transit through the 12th, 1st and 2nd signs from the natal Moon.", "aliases": ["sadesati", "sade sati"]},
    {"id": "dhaiya", "term": "Dhaiyā", "iast": "ḍhaiyā", "gloss": "'Two and a half': Saturn in the 4th or 8th sign from the natal Moon, about 2.5 years each.", "aliases": ["dhaiyya", "kantaka shani", "ashtama shani"]},
    {"id": "pitra-dosha", "term": "Pitṛ doṣa", "iast": "pitṛ-doṣa", "gloss": "A modern label for 'ancestral debt' read from the Sun, the 9th house or the nodes; there is no single agreed rule.", "aliases": ["pitru dosha", "pitra dosh"]},
    {"id": "tarpana", "term": "tarpaṇa", "iast": "tarpaṇa", "gloss": "An offering of water (with sesame) to ancestors or deities.", "aliases": ["tarpan"]},
    {"id": "shraddha", "term": "śrāddha", "iast": "śrāddha", "gloss": "The rite for deceased ancestors, done on the death anniversary and in Pitṛ-pakṣa.", "aliases": ["sraddha", "shradh"]},
    {"id": "pitru-paksha", "term": "Pitṛ-pakṣa", "iast": "pitṛ-pakṣa", "gloss": "The fortnight of the dark half of Bhādrapada (or Āśvina) devoted to ancestral rites.", "aliases": ["pitra paksha"]},
    {"id": "amavasya", "term": "Amāvasyā", "iast": "amāvasyā", "gloss": "The new-moon tithi (the 30th of the lunar month).", "aliases": ["new moon", "amavasi"]},
    {"id": "gandanta", "term": "gaṇḍānta", "iast": "gaṇḍānta", "gloss": "'Knot-end': the junction of a water sign and a fire sign (and of some tithis and ascendants), considered a sensitive birth time.", "aliases": ["gand anta"]},
    {"id": "ganda-mula", "term": "Gaṇḍa-mūla", "iast": "gaṇḍa-mūla", "gloss": "The six nakṣatras Aśvinī, Āśleṣā, Maghā, Jyeṣṭhā, Mūla and Revatī, born under which a śānti is traditionally advised.", "aliases": ["gandmool", "gand mool", "moola"]},
    {"id": "abhukta-mula", "term": "abhukta-mūla", "iast": "abhukta-mūla", "gloss": "The junction span at the end of Jyeṣṭhā and the start of Mūla; its length is disputed (see get_disagreements).", "aliases": ["abhukta moola"]},
    {"id": "ghatika", "term": "ghaṭikā (ghaṭī)", "iast": "ghaṭikā", "gloss": "A traditional unit: 1/60 of a day (24 minutes) or 1/60 of a nakṣatra (about 13.3 arc-minutes).", "aliases": ["ghati", "ghatis", "ghatikas"]},
    {"id": "nakshatra", "term": "nakṣatra", "iast": "nakṣatra", "gloss": "One of 27 divisions of the zodiac of 13°20′ each.", "aliases": ["nakshatra", "lunar mansion"]},
    {"id": "lagna", "term": "lagna", "iast": "lagna", "gloss": "The ascendant: the zodiac sign rising on the eastern horizon at birth; it starts the 1st house.", "aliases": ["ascendant", "asc"]},
    {"id": "rashi", "term": "rāśi", "iast": "rāśi", "gloss": "A zodiac sign (30° of the sidereal zodiac); the 'janma-rāśi' is the sign the Moon occupied at birth.", "aliases": ["rasi", "sign", "janma rashi", "moon sign"]},
    {"id": "bhava", "term": "bhāva", "iast": "bhāva", "gloss": "A house (one of twelve); in whole-sign counting the house of a planet is its sign counted from the reference sign.", "aliases": ["house"]},
    {"id": "dasha", "term": "daśā / bhukti", "iast": "daśā", "gloss": "A planetary period (mahādaśā) and its sub-period (bhukti or antardaśā), as in the Vimśottarī system.", "aliases": ["bhukti", "antardasha", "mahadasha"]},
    {"id": "gochara", "term": "gocara", "iast": "gocara", "gloss": "Transit: where a planet is now, read relative to the natal Moon sign.", "aliases": ["gochar", "transit"]},
    {"id": "kendra", "term": "kendra / trikoṇa", "iast": "kendra", "gloss": "Angular houses 1, 4, 7, 10 (kendra) and trine houses 1, 5, 9 (trikoṇa).", "aliases": ["trikona", "angle"]},
    {"id": "ayanamsa", "term": "ayanāṃśa", "iast": "ayanāṃśa", "gloss": "The offset between the tropical and the sidereal zodiac, about 24 degrees in the 2020s; different schools use values that differ by up to about a degree.", "aliases": ["ayanamsha", "lahiri", "sidereal"]},
    {"id": "ratti", "term": "ratti", "iast": "raktikā", "gloss": "A traditional weight unit for gems, quoted as roughly 0.9-1.0 carat; rules of thumb for how many rattis to wear differ widely.", "aliases": ["rati", "carat"]},
    {"id": "rin", "term": "ṛṇa (Lal Kitab)", "iast": "ṛṇa", "gloss": "A 'debt' in Lal Kitab: an inherited or relational obligation read from planets in particular houses.", "aliases": ["rin", "debt"]},
    {"id": "muhurta", "term": "muhūrta", "iast": "muhūrta", "gloss": "A chosen auspicious time for a rite; one muhūrta is about 48 minutes in the classical day division.", "aliases": ["muhurat"]},
    {"id": "panchang", "term": "pañcāṅga", "iast": "pañcāṅga", "gloss": "The five-limbed almanac: tithi, vāra, nakṣatra, yoga, karaṇa.", "aliases": ["panchangam"]},
]
