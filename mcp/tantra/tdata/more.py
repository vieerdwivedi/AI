"""Additional entries from gap analysis: Vedic foundations, liturgical texts, Buddhist subtle body and practice, folk and regional traditions, pronunciation."""
from .base import make

Tx = make("text")
Tr = make("tradition")
Ph = make("philosophy")
Mt = make("mantra-theory")
_Pe = make("person")


def Pe(id, name, dates, summary, role, works=None, lineage=None, legacy=None, aliases=(), related=(), sources=(), confidence="established", notes=None, tags=()):
    facts = {"Dates": dates, "Role": role}
    if works:
        facts["Works / teachings"] = works
    if lineage:
        facts["Lineage / school"] = lineage
    if legacy:
        facts["Legacy"] = legacy
    return _Pe(id, name, summary, facts, aliases=aliases, tags=("person",) + tuple(tags), related=related, sources=sources, confidence=confidence, notes=notes)
Ri = make("ritual")
Dt = make("deity")

ENTRIES = [
    # ------------------------------------------------------------------ texts
    Tx("atharvaveda", "Atharvaveda (and its role in Mantra Shastra)",
       "The fourth Veda, in 20 books, containing hymns, healing charms, protective and ritual formulae (and speculative hymns); in tradition it is the Vedic root of 'mantra-vidya', and its Shaunaka and Paippalada recensions are both studied.",
       {"Content": "Healing and protective charms (bhaishajyani), rites for prosperity and harmony (paushtika), royal rites, cosmological hymns (e.g., Skambha), and the Mundaka, Mandukya and Prashna Upanishads attached to it.", "Link to Tantra": "Later Tantras and Mantra Shastra claim Atharvanic ancestry (e.g., Pratyangira, Atharvana-Kali, Ganapati Atharvashirsha).",
        "Recensions": "Shaunaka (widely known) and Paippalada (Odisha, Kashmir birch-bark manuscripts).", "Caution": "Some hymns concern hostile magic; they are historical documents and this server does not describe procedures."},
       aliases=["Atharva Veda", "Atharvan"], tags=["vedic", "text"], related=["pratyangira", "mantra-definition"], sources=["padoux-2011", "gonda-1977"], confidence="established"),

    Tx("purusha-sukta", "Puruṣa Sūkta (Rig Veda 10.90)",
       "The 'hymn of the Cosmic Person' (16 verses) describing the creation from the sacrifice of Purusha; it is used in Vedic and Agamic puja (sixteen-fold worship corresponds to its sixteen verses) and in the Vishnu and Shiva ritual.",
       {"Use": "Recited in abhisheka and puja; in the Purusha Sukta version of shodashopachara each verse accompanies an offering.", "Text": "Rig Veda 10.90; Yajurveda variants (Taittiriya Aranyaka)."}, aliases=["Purusha Suktam"], tags=["vedic", "sukta"], related=["puja-shodashopachara"], sources=["padoux-2017"], confidence="established"),

    Tx("shri-sukta", "Śrī Sūkta (Lakshmi Sukta)",
       "A Vedic khila (appendix) hymn to Shri-Lakshmi, beginning 'hiranyavarnam harinim', used for prosperity rites, Lakshmi puja and abhisheka; with the Bhu and Lila Suktas it forms the 'Shri Suktam' set in Sri Vaishnava temples.",
       {"Text": "15 or 16 verses (Rig Veda khila of the 5th mandala, with later phalashruti).", "Use": "Recited at Diwali, Varalakshmi Vratam, Lakshmi homa."}, aliases=["Sri Suktam", "Lakshmi Suktam"], tags=["vedic", "lakshmi"], related=["lakshmi-goddess", "kamala-mahavidya"], sources=["padoux-2017"], confidence="established"),

    Tx("devi-suktam", "Devī Sūkta (Vāk Sūkta, Rig Veda 10.125) and Rātri Sūkta (10.127)",
       "Rig Veda 10.125 is the Goddess's self-declaration in the voice of Vak (Ambhrini); with the Ratri Sukta (RV 10.127) it forms the Vedic root of Shakta theology and is recited in the Chandi Path.",
       {"Content": "Vak as the all-pervading power, source of the gods, speech and the world ('aham rashtri samgamani vasunam...').", "Link": "Devi Mahatmya's Devi Sukta (Tantric Devi Suktam) and Ratri Sukta (preface to the Chandi Path)."},
       aliases=["Devi Suktam", "Vak Sukta", "Ambhrini Sukta", "Ratri Sukta"], tags=["vedic", "goddess"], related=["devi-mahatmya", "chandi-path", "sarasvati-goddess"], sources=["padoux-1990", "kinsley-1997"], confidence="established"),

    Tx("rudram-chamakam", "Śrī Rudram and Camakam (Taittirīya Saṃhitā 4.5 and 4.7)",
       "The great Vedic hymn to Rudra-Shiva (Namakam, 11 anuvakas) with the Chamakam (requests), recited in Shaiva worship (Rudrabhisheka); the Namakam contains the Panchakshara 'namaḥ śivāya' (TS 4.5.8).",
       {"Structure": "Namakam: eleven anuvakas of 'namah' salutations; Chamakam: eleven anuvakas of 'ca me' requests; the Mahamrityunjaya (RV 7.59.12) is often recited with them.", "Use": "Rudra abhisheka, Ekadasha Rudra, Laghunyasa preliminaries."},
       aliases=["Sri Rudram", "Rudra Prashna", "Namakam", "Chamakam"], tags=["vedic", "shiva"], related=["namah-shivaya", "mahamrityunjaya-mantra"], sources=["padoux-2017", "sanderson-1988"], confidence="established"),

    Tx("ganapati-atharvashirsha", "Gaṇapati Atharvaśīrṣa (Gaṇapati Upaniṣad)",
       "An Upanishad of the Atharvaveda tradition glorifying Ganapati as Brahman, with the seed 'gaṃ' analysis ('gakāraḥ pūrvarūpam'); recited in Ganesha worship and Ganesh Chaturthi.",
       {"Mantras": "Gam seed analysis; Ganapati Gayatri; the 'ekadantaya vidmahe' formula.", "Phalashruti": "Lists fruits of recitation; typical Upanishadic structure."},
       aliases=["Ganapati Upanishad", "Ganesha Atharvashirsha"], tags=["upanishad", "ganesha"], related=["ganapati", "gam-bija", "ganapati-mantra"], sources=["padoux-2017"], confidence="established"),

    Tx("shakta-upanishads", "Shakta Upanishads",
       "A group of late Upanishads (c. 10th-16th c. and later) that present Shakta and Srividya doctrine in Upanishadic form, such as the Devi (Atharvashirsha), Tripura, Tripuratapini, Bhavana, Bahvricha, Saubhagyalakshmi, Sarasvati-rahasya and Sita Upanishads.",
       {"Examples": ["Devi Upanishad (Devi Atharvashirsha): the Goddess as Brahman", "Tripura Upanishad / Tripuratapini: Srividya doctrine, Panchadashi", "Bhavana Upanishad: the Sri Chakra as a map of the body and mental states", "Bahvricha Upanishad: the Goddess as supreme", "Saubhagyalakshmi, Sarasvati-rahasya, Sita Upanishads"],
        "Canon": "Included in the 'Muktika' list of 108 Upanishads; the grouping into 'Shakta Upanishads' is modern."},
       tags=["upanishad", "shakta"], related=["srividya", "devi-suktam", "sarasvati-goddess"], sources=["brooks-1992", "padoux-2017"], confidence="variant"),

    Tx("kunjika-stotram", "Siddha Kuñjikā Stotram",
       "A short hymn (attributed in tradition to the Rudrayamala's Gauri-tantra) recited in the Chandi Path to 'unlock' (kunjika = key) the Durga Saptashati for those who cannot recite the full text; it contains seed-syllable strings.",
       {"Use": "Recited as a compact alternative or complement to the Saptashati, especially during Navaratri.", "Note": "Attribution and wording vary between printed editions."},
       tags=["stotra", "durga"], related=["chandi-path", "devi-mahatmya", "navarna-mantra"], sources=["kinsley-1997"], confidence="variant"),

    Tx("devi-khadgamala", "Devī Khaḍgamālā Stotra (Srividya)",
       "The 'Garland of Swords' hymn in which the entourage deities of Lalita in the Sri Chakra are saluted in order, from the Sri Chakra's outer to inner enclosures; it condenses the navavarana worship into a recitation.",
       {"Structure": "Opening nyasa and dhyana, then salutations 'X shri-padukam pujayami' to each Yogini and Shakti in the avaranas, ending with Lalita; Upanishadic versions appear within the Tantraraja and Srividya manuals.", "Use": "Recited in Sri Chakra worship; may require initiation for the ritual form."},
       aliases=["Khadgamala", "Khadgamalastotra"], tags=["srividya", "stotra"], related=["navavarana-puja", "srividya", "sri-yantra"], sources=["brooks-1992", "tigunait-1998"], confidence="variant"),

    Tx("shiva-stotravali", "Śivastotrāvalī (Utpaladeva)",
       "A collection of twenty devotional hymns by Utpaladeva expressing the Pratyabhijna philosophy in verse (about Shiva's grace, the soul's longing and recognition); a major devotional text of Kashmir Shaivism.",
       None, tags=["kashmir", "stotra"], related=["utpaladeva", "pratyabhijna"], sources=["torella-2002"], confidence="established"),

    Tx("paramarthasara", "Paramārthasāra (Abhinavagupta)",
       "A 105-verse summary of Kashmir Shaiva monism by Abhinavagupta, adapted from an earlier Samkhya-based verse work attributed to Adisesha; Yogaraja wrote the standard commentary.",
       None, tags=["kashmir"], related=["abhinavagupta", "trika"], sources=["muller-ortega-1989"], confidence="established"),

    Tx("meykandar-shastras", "Meykaṇṭa Śāstras (Tamil Saiva Siddhanta)",
       "Fourteen Tamil philosophical treatises of Tamil Shaiva Siddhanta, the first being Meykandar's Sivajnanabodham (13th c., twelve sutras), which systematise the pati-pashu-pasha doctrine on the basis of the Agamas and Tamil hymns.",
       {"Authors": "Meykandar (13th c.), Arulnandi Sivacharya (Sivajnana Siddhiyar), Umapati Sivacharya.", "Related corpus": "Tirumurai (twelve books of Tamil hymns), including Tirumantiram."},
       aliases=["Meykanda Sastras", "Sivajnanabodham"], tags=["tamil", "siddhanta"], related=["shaiva-siddhanta", "tirumantiram", "tamil-tantra-agamas"], sources=["sanderson-1988"], confidence="established"),

    Tx("rahasyatraya", "Rahasyatraya (the Three Secrets of Sri Vaishnavas)",
       "The three secret mantras of Sri Vaishnava initiation: the Tirumantra (Ashtakshara, Om Namo Narayanaya), the Dvaya mantra and the Charama sloka (Bhagavad Gita 18.66); Vedanta Desika's Rahasyatrayasara explains them.",
       None, aliases=["Rahasya Traya"], tags=["vaishnava", "initiation"], related=["narayana-ashtakshara", "diksha-pancharatra", "pancharatra"], sources=["gonda-1977"], confidence="established"),

    Tx("aditya-hridayam", "Āditya Hṛdayam (Rāmāyaṇa, Yuddha Kāṇḍa)",
       "A hymn to Surya taught by the sage Agastya to Rama before the battle with Ravana (31 verses), widely recited for vitality, victory over fear and health.",
       None, tags=["surya", "stotra"], related=["surya"], sources=["padoux-2017"], confidence="established"),

    Tx("bardo-thodol", "Bardo Thödol (Tibetan Book of the Dead)",
       "'Liberation through Hearing in the Intermediate State': a Nyingma terma cycle revealed by Karma Lingpa (1326-1386), read to the dying and dead to guide consciousness through the bardos of dying, reality (dharmata) and becoming.",
       {"Bardos": "Chikhai bardo (moment of death, clear light), Chonyid bardo (reality, peaceful and wrathful deities), Sidpa bardo (becoming, rebirth).", "Translations": "W.Y. Evans-Wentz (1927, as the Tibetan Book of the Dead); Gyurme Dorje's complete translation (Penguin, 2005).", "Practice": "Recitation by lamas at death; related to phowa and the six yogas (bardo yoga)."},
       aliases=["Tibetan Book of the Dead", "Bardo Thodol Chenmo"], tags=["buddhist", "nyingma", "death"], related=["six-yogas-naropa", "nyingma-gyubum", "dzogchen"], sources=["snellgrove-1987", "davidson-2002"], confidence="established"),

    Tx("vimalaprabha", "Vimalaprabhā (Kalachakra commentary)",
       "The 'Stainless Light' commentary on the abridged Kalachakra Tantra (Laghukalachakra), attributed to Pundarika (a Kalki king of Shambhala), the principal Indian commentary used in the Kalachakra tradition.",
       None, tags=["buddhist", "kalachakra"], related=["kalachakra-tantra", "shambhala"], sources=["davidson-2002"], confidence="traditional"),

    # ------------------------------------------------------------------ traditions
    Tr("kriya-yoga-tradition", "Kriya Yoga (Lahiri Mahasaya lineage)",
       "A modern yoga lineage descended (per tradition) from Mahavatar Babaji through Lahiri Mahasaya (1828-1895), Sri Yukteswar and Paramahansa Yogananda, teaching pranayama-based techniques and Kundalini practice that draw on Hatha and Tantric sources.",
       {"Spread": "Self-Realization Fellowship (Yogananda, 1920s), Yogoda Satsang; Autobiography of a Yogi (1946).", "Scholarship": "Historical claims about Babaji are traditional; the technique's roots in Hatha/Tantric yoga are noted by scholars."},
       aliases=["Kriya", "Kriya Yoga"], tags=["modern", "kundalini", "yoga"], related=["kundalini", "hatha-yoga-tantra"], sources=["flood-2006"], confidence="traditional"),

    Tr("shabara-folk-mantra", "Śābara (folk, vernacular) mantras and village Tantra",
       "A large body of vernacular Hindi/Sanskritic mantras ('shabara mantras', traditionally ascribed to Gorakhnath and the Nath siddhas) used for healing, protection and everyday needs in North Indian folk practice; they often invoke Hanuman, Bhairava or local deities.",
       {"Features": "Simple rhymed formulae, often with Nath lineage invocations; used by ojhas, sokhas and village healers.", "Scholarship": "Studied in ethnographies of North Indian ritual; many texts are printed in cheap pamphlets.", "Caution": "Texts and claims vary widely; this server does not provide folk spells."},
       aliases=["Shabar mantra", "Sabar mantra", "village tantra", "ojha"], tags=["folk", "nath"], related=["nath-siddha", "gorakhnath", "bhairava"], sources=["white-1996", "padoux-2011"], confidence="variant"),

    Tr("kerala-mantravadam", "Mantravādam / Mantrikam (Kerala)",
       "Kerala's tradition of mantra-based healing, exorcism and protection practised by Namboodiri and other families, distinct from the temple Tantri tradition; its manuals (Prayogamanjari, Mantrachandrika and others) combine Shakta and Vaishnava mantras with Ayurveda-like remedies.",
       {"Relation to Tantri tradition": "Tantri families perform temple consecration (Tantrasamuccaya); Mantravadis perform household/ritual healing and counter-spell work.", "Scholarship": "Ethnographic accounts exist in Kerala studies."},
       aliases=["Mantravada", "Mantrikam", "Kerala mantrikam"], tags=["kerala", "folk", "healing"], related=["kerala-tantra", "tantrasamuccaya"], sources=["tantrasamuccaya"], confidence="variant"),

    Tr("folk-and-village-goddesses", "Folk and village goddesses (Manasa, Shitala, Mariamman, Renuka, Bahuchara, Taleju)",
       "Regional goddess cults, often incorporated into Shakta tradition, include Manasa (snake goddess of Bengal), Shitala (smallpox and fever), Mariamman and Ellamma (Tamil/Karnataka village goddesses), Renuka/Yellamma, Bahuchara Mata (Gujarat) and Taleju (Newar royal goddess); their ritual often involves local priests and sometimes blood offerings.",
       {"Taleju Bhawani": "Royal tutelary goddess of the Malla kings; her temple in Kathmandu opens to the public only on Maha Navami during Dashain.", "Shitala": "Worshipped for protection from fevers and pox; sometimes seen as a form of Durga.", "Manasa": "Venerated with Manasa Mangal poems in Bengal; Nag Panchami."},
       aliases=["village goddess", "gramadevata", "Taleju", "Manasa", "Shitala"], tags=["folk", "goddess"], related=["shakta-tantra", "bhadrakali-kerala", "newar-vajrayana"], sources=["mcdaniel-2004", "kinsley-1997"], confidence="variant"),

    Tr("newar-festivals", "Newar tantric festivals (Rato Machhendranath, Indra Jatra, Dashain)",
       "In the Kathmandu Valley, Shaiva, Shakta and Buddhist tantric cultures overlap in public festivals: the Rato Machhendranath chariot festival of Patan (the longest chariot festival in Nepal), Indra Jatra, Dashain (the Navaratri of Taleju and Durga) and the display of the Kumari.",
       {"Machhendranath": "Rato Machhendranath is identified with Avalokiteshvara by Buddhists and with a Shaiva form of Matsyendranath by others.", "Dashain": "The Navaratri festival; includes tantric rites at Taleju and Hanuman Dhoka."},
       aliases=["Machhendranath jatra", "Indra Jatra", "Dashain"], tags=["nepal", "festival"], related=["newar-vajrayana", "matsyendranath", "kumari-puja", "folk-and-village-goddesses"], sources=["davidson-2002"], confidence="established"),

    Tr("tantric-buddhist-art", "Tantric Buddhist art: thangka, iconometry, cham dance, sand mandala",
       "Vajrayana ritual is expressed in art: thangka paintings (scroll paintings of deities and mandalas) drawn by canonical proportions (iconometry), cham (masked ritual dances), sand mandalas, ritual objects (vajra, bell, phurba, damaru) and chant with overtones.",
       {"Thangka": "Cotton scroll with mineral pigments; deities drawn on grid-based proportions from texts such as the Sadhanamala-derived iconometric manuals.", "Cham": "Masked dances (often by monks) that enact the destruction of obstacles; performed at festivals such as Hemis and Losar.", "Sand mandala": "Made of coloured sand over days and ritually dismantled to teach impermanence."},
       aliases=["thangka", "cham dance", "sand mandala art", "vajra and bell"], tags=["buddhist", "art"], related=["mandala-buddhist", "vajrayana"], sources=["snellgrove-1987", "davidson-2002"], confidence="established"),

    # ------------------------------------------------------------------ philosophy
    Ph("para-parapara-apara", "Parā, Parāparā and Aparā (the three Trika goddesses)",
       "The triad of goddesses of Trika: Para (supreme, undifferentiated unity), Parapara (unity-in-difference) and Apara (difference); Abhinavagupta correlates them with the three upayas (Shambhava, Shakta, Anava).",
       {"Para": "The highest; consciousness in its own light (Shambhava).", "Parapara": "Mixed; unity with difference (Shakta).", "Apara": "Lower; difference (Anava).", "Cult": "Trika worship centres on mantras and cults of these goddesses (with Bhairava Anuttara) as in the Malinivijayottara and Siddhayogeshvarimata."},
       aliases=["Para Parapara Apara", "Trika goddesses", "Para Devi"], tags=["trika", "kashmir"], related=["trika", "four-upayas", "malinivijayottara", "paratrimshika"], sources=["muller-ortega-1989", "sanderson-1988"], confidence="established"),

    Ph("vyuha-doctrine", "Vyūha doctrine (Pancharatra): the four emanations and five forms",
       "Pancharatra cosmology: Vishnu as Para Vasudeva manifests through four vyuhas (Vasudeva, Sankarshana, Pradyumna, Aniruddha) and in five modes (Para, Vyuha, Vibhava (avataras), Antaryamin (inner controller), Arca (temple image)).",
       {"Five modes": "Para, Vyuha, Vibhava, Antaryamin, Arca (Sri Vaishnava formulation).", "Six gunas": "Jnana, Bala, Aishvarya, Virya, Shakti, Tejas; Vasudeva has all six; the vyuhas show pairs."},
       aliases=["vyuha", "four vyuhas", "five forms of Vishnu"], tags=["vaishnava", "pancharatra"], related=["pancharatra", "lakshmi-tantra", "ahirbudhnya-samhita"], sources=["gonda-1977", "gupta-hoens-goudriaan-1979"], confidence="established"),

    Ph("three-kayas", "The three kayas (bodies of a Buddha)",
       "Dharmakaya (truth body: emptiness-clarity), Sambhogakaya (enjoyment body: the form deities appear in) and Nirmanakaya (emanation body: the Buddha's worldly forms); in Vajrayana, generation-stage practice transforms death, bardo and birth into the three kayas.",
       {"Tantric use": "Deity yoga mirrors the three kayas; the 'Three Bodies' are used in refuge, mahamudra and dzogchen explanations."},
       aliases=["trikaya", "dharmakaya sambhogakaya nirmanakaya"], tags=["buddhist"], related=["generation-completion-stage", "dzogchen"], sources=["snellgrove-1987", "davidson-2002"], confidence="established"),

    Ph("clear-light", "Clear light (prabhasvara / ösel)",
       "In Anuttarayoga and Dzogchen, the subtlest level of mind, experienced in deep sleep, at the moment of death and by yogic practice; recognising it is the basis of the completion-stage path and the bardo teachings.",
       {"Practice": "Osel is one of the six yogas of Naropa; Dzogchen's tögal makes clear light visible as light-forms.", "Texts": "Guhyasamaja (Five Stages), Kalachakra, Bardo Thödol."},
       aliases=["osel", "prabhasvara", "luminosity"], tags=["buddhist"], related=["six-yogas-naropa", "bardo-thodol", "dzogchen"], sources=["snellgrove-1987"], confidence="established"),

    Ph("vajra-body", "The vajra body: channels, winds and drops (tsa-lung-thigle)",
       "In Vajrayana's completion stage the subtle body is a system of channels (nadi, tsa), winds (prana, lung) and drops (bindu, thigle), with the central, right and left channels (avadhuti, rasana, lalana) and four or five chakras; practices such as tummo operate on these.",
       {"Channels": "Central (avadhuti/uma), right (rasana/roma), left (lalana/kyangma).", "Drops": "Red and white elements descending from the crown and navel; their dissolution produces the four joys.", "Compare": "Hindu chakra system (chakra-system-overview); Hevajra/Chakrasamvara four-wheel scheme."},
       aliases=["tsa lung thigle", "channels winds drops", "vajra body"], tags=["buddhist", "subtle-body"], related=["chakra-system-overview", "six-yogas-naropa", "generation-completion-stage"], sources=["snellgrove-1987", "davidson-2002", "samuel-2008"], confidence="established"),

    Ph("buddha-nature", "Buddha-nature (tathagatagarbha)",
       "The doctrine that all beings have the potential or essence of Buddhahood; foundational for Vajrayana's view of the mind's innate purity and the path of transformation.",
       None, aliases=["tathagatagarbha", "buddha nature"], tags=["buddhist"], related=["dzogchen", "mahamudra", "three-kayas"], sources=["snellgrove-1987"], confidence="established"),

    Ph("rainbow-body", "Rainbow body (jalus, 'ja lus)",
       "In Dzogchen tradition, the culmination in which the body dissolves into light at death (the 'great transference'), leaving little or no corpse; accounts in Tibetan history are described by lineages and are not scientifically verified.",
       None, aliases=["jalu", "ja lus", "body of light"], tags=["buddhist", "dzogchen"], related=["dzogchen", "clear-light"], sources=["snellgrove-1987"], confidence="traditional"),

    # ------------------------------------------------------------------ mantra theory
    Mt("vedic-meters-chandas", "Vedic meters (chandas) and syllable counting",
       "Vedic mantras are composed in metres defined by syllable counts per line (pada): Gayatri 3×8 = 24, Ushnih 28, Anushtubh 4×8 = 32, Brihati 36, Pankti 40, Trishtubh 4×11 = 44, Jagati 4×12 = 48; the metre is part of a mantra's anatomy (chandas).",
       {"Gayatri 24": "The Savitri verse (RV 3.62.10) has 24 syllables only when 'vareṇyam' is read with Vedic prosody as 'vareṇiyam'; a plain orthographic count yields 23, plus the Vyahritis and Om.", "Counting": "Metre counts syllables by prosodic rules (e.g., restoring semivowels y, v to i, u in conjuncts), unlike akshara counts in Tantric mantra length classes.", "Chandas in nyasa": "The metre is touched in rishyadi nyasa."},
       aliases=["chandas", "gayatri meter", "anushtubh", "trishtubh", "vedic metre"], tags=["vedic", "prosody"], related=["mantra-anatomy", "gayatri-mantra", "narasimha-mantra"], sources=["padoux-2011", "woodroffe-garland"], confidence="established"),

    Mt("vedic-svara-accent", "Vedic accent (svara): udātta, anudātta, svarita",
       "Vedic mantras are recited with pitch accents: udatta (raised), anudatta (lowered) and svarita (falling-rising), marked in manuscripts with strokes (Rigveda: underline/ vertical stroke); wrong accent was held to spoil a mantra (the story of Tvashtr's 'Indrashatru' mantra).",
       {"Traditions": "Rigveda (Shakala), Yajurveda (Taittiriya), Samaveda (melodic chants) have different accent practices.", "Tantric mantras": "Tantric mantras usually do not carry Vedic accent but demand exact syllable and nasal sound.", "Story": "In Shatapatha Brahmana, a mispronounced accent turned 'Indra-shatru' from 'the killer of Indra' to 'Indra, the killer' to opposite effect."},
       aliases=["svara accent", "udatta anudatta svarita", "vedic accents"], tags=["vedic", "pronunciation"], related=["vedic-meters-chandas", "shiksha-pronunciation"], sources=["padoux-2011"], confidence="established"),

    Mt("vedic-recitation-patha", "Vedic recitation methods (patha): samhita, pada, krama, jata, ghana",
       "Oral preservation of the Vedas uses interlocking recitation patterns (vikritis): samhita-patha (continuous), pada-patha (word by word), krama-patha, and the 'complex' forms jata, mala, shikha, rekha, dhvaja, danda, ratha and ghana, which ensure that no syllable is lost or altered.",
       {"Use in Tantra": "Tantric traditions inherit the emphasis on exact transmission; mantra teaching is oral and personal.", "UNESCO": "Vedic chanting was recognised in 2008 as a Masterpiece of Oral and Intangible Heritage."},
       aliases=["jata patha", "ghana patha", "vikriti recitation", "vedic chanting"], tags=["vedic", "recitation"], related=["vedic-svara-accent", "shiksha-pronunciation"], sources=["padoux-2011"], confidence="established"),

    Mt("shiksha-pronunciation", "Śikṣā: the phonetics of mantra pronunciation",
       "Shiksha is the Vedanga of phonetics, with Pratishakhyas and Panini's Shiksha describing the places (sthana) and efforts (prayatna) of articulation; Tantric manuals extend these to the matrika, nasalisation, bija sounds and pronunciation of conjuncts.",
       {"Sthana": "Throat (kantha), palate (talu), cerebral (murdha), teeth (danta), lips (oshtha), nose (nasika).", "Core rules": "Short vs long vowels differ in duration (1 vs 2 matras); aspirates (kh, gh...) carry a breath; retroflex consonants curl the tongue; anusvara is a nasal resonance; visarga is a light h-echo.",
       "Tool": "Use pronunciation_guide(text) for IPA and plain-English respelling."},
       aliases=["shiksha", "phonetics of sanskrit", "pratishakhya"], tags=["pronunciation", "phonetics"], related=["sanskrit-alphabet-tantric", "mantra-pronunciation-guide", "vedic-svara-accent"], sources=["padoux-2011", "woodroffe-garland"], confidence="established"),

    Mt("mantra-pronunciation-guide", "Pronouncing mantras: a practical guide",
       "Practical guidance: pronounce each syllable evenly; keep long vowels twice as long; do not turn 'a' into English 'ay'; anusvara before a consonant assimilates to its nasal (aṃ + ka → aṅka); visarga echoes the preceding vowel lightly; seek a teacher or authentic recordings.",
       {"Vowels": "a = 'u' in 'but'; ā = 'a' in 'father'; i = 'i' in 'bit'; ī = 'ee'; u = 'u' in 'put'; ū = 'oo'; ṛ = 'ri'; e = 'ay' (long); ai = 'eye'; o = 'oh'; au = 'ow'.", "Consonants": "c = 'ch' (church); ś, ṣ = 'sh'; j = 'j'; ñ = 'ny'; ṭ ḍ = tongue curled back; t d = tongue at the teeth; v = soft 'v/w'; h in aspirates (kh, bh) is a puff of breath.",
        "Anusvara and visarga": "ṃ: nasal (e.g., hrīṃ ≈ 'hreem'); ḥ: a soft 'h' with a faint echo (namaḥ ≈ 'namaha').", "Tibetan variation": "Tibetans pronounce Sanskrit differently: 'Om Mani Padme Hum' is 'Om Mani Peme Hung'; Japanese Shingon uses 'On abiraunken'.",
        "Respect": "Regional pronunciation differs; the lineage's pronunciation is the one to follow."},
       aliases=["how to pronounce mantras", "mantra pronunciation", "anusvara pronunciation"], tags=["pronunciation", "practice"], related=["shiksha-pronunciation", "sanskrit-alphabet-tantric", "para-vak-levels"], sources=["padoux-2011", "woodroffe-garland"], confidence="variant"),

    # ------------------------------------------------------------------ rituals / practices
    Ri("chod-practice", "Chöd (Tibetan 'cutting' practice)",
       "A Vajrayana meditation-ritual transmitted from Machig Labdrön (1055-1149) in which the practitioner visualises offering the body as a feast to all beings, cutting attachment to self; performed with damaru drum and thighbone trumpet (kangling), traditionally in frightening places.",
       {"Lineage": "Machig Labdrön, Padampa Sangye; Chöd in Kagyu, Nyingma, Gelug and Bon.", "Practice": "Visualisation, melodic liturgy, ritual instruments; requires empowerment and teacher.", "Safety": "Traditional practice in graveyards or remote places is not recommended without guidance; the core is the inner visualisation."},
       aliases=["Chod", "gcod", "cutting practice"], tags=["buddhist", "practice"], related=["vajrayana", "machig-labdron", "dzogchen"], sources=["snellgrove-1987", "davidson-2002"], confidence="established"),

    Ri("nadi-shodhana", "Nāḍī-śodhana (alternate-nostril breathing)",
       "A purifying pranayama in Hatha and Tantric texts in which breath alternates between left (Ida) and right (Pingala) nostrils with specific ratios (e.g., 1:4:2 in the Hatha Pradipika); intended to balance the nadis and prepare for Kundalini work.",
       {"Method (outline)": "Close the right nostril, inhale left; close both, hold; release right, exhale; reverse; keep ratios gentle.", "Safety": "Begin without retention; avoid forcing; people with cardiovascular or respiratory conditions should consult a clinician."},
       aliases=["anuloma viloma pranayama", "alternate nostril breathing", "nadi shuddhi"], tags=["pranayama", "practice"], related=["nadis-overview", "kundalini-safety", "pancha-vayu"], sources=["mallinson-singleton-2017"], confidence="established"),

    # ------------------------------------------------------------------ persons
    Pe("lahiri-mahasaya", "Lahiri Mahasaya (Shyama Charan Lahiri)", "1828-1895", "Bengali householder yogi in Varanasi regarded as the modern revivalist of Kriya Yoga, an Indian tradition of pranayama-based meditation; his teaching passed to Sri Yukteswar and Yogananda.", "Teacher",
       "Kriya Yoga transmission; commentaries on the Gita and other texts.", "Kriya Yoga", None, related=["kriya-yoga-tradition"], sources=["flood-2006"], confidence="traditional", tags=["modern"]),
    Pe("anandamayi-ma", "Anandamayi Ma", "1896-1982", "Bengali saint and teacher revered across India; her life included spontaneous Tantric and Vedantic experiences; Gopinath Kaviraj was among her devotees.", "Saint",
       None, "Independent (Bengali Shakta/Vedanta)", None, related=["gopinath-kaviraj"], sources=["kaviraj-1972"], confidence="established", tags=["modern", "bengal"]),
    Pe("machig-labdron", "Machig Labdrön", "1055-1149", "Tibetan yogini who systematised Chöd; teacher of the lineage of cutting attachment through visualised offering.", "Yogini and founder of Chöd",
       "Chöd (gcod) liturgies and teachings.", "Kagyu / Nyingma / Chöd", None, related=["chod-practice"], sources=["snellgrove-1987"], confidence="traditional", tags=["buddhist"]),
    Pe("bhartrihari", "Bhartṛhari", "c. 5th century", "Grammarian-philosopher, author of the Vakyapadiya, who developed the doctrine of Shabdabrahman and the three levels of speech (pashyanti, madhyama, vaikhari) that tantric thinkers adopted.", "Grammarian and philosopher",
       "Vākyapadīya, Śatakatraya (attributed).", "Grammatical philosophy", None, related=["shabdabrahman", "sphota", "para-vak-levels"], sources=["padoux-1990"], confidence="established", tags=["scholar"]),
    Pe("panini", "Pāṇini", "c. 4th century BCE (traditional)", "Grammarian of Sanskrit whose Ashtadhyayi codified phonetics and grammar; the Shiva Sutras (Maheshvara Sutrani, the 14 sounds) used in Paninian grammar are traditionally said to have come from Shiva's drum.", "Grammarian",
       "Aṣṭādhyāyī; the Maheshvara Sutras (Shiva Sutras of grammar).", "Sanskrit grammar", None, related=["sphota", "shiksha-pronunciation"], sources=["padoux-1990"], confidence="established", tags=["scholar"]),
]
