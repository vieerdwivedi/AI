# Swapna Shastra MCP

An MCP server for **Swapna Shastra (dream interpretation)**: the Indian classical dream lore with each statement traced to the text it comes from, set beside world traditions and modern sleep science. It reads dreams, applies the classical rules about *which* dreams count, times them by watch of the night, keeps a private dream journal, and never claims that dreams predict the future.

- 133 topics in 16 categories, 150 dream symbols (1,553 English / Hindi / Marathi aliases), 34 multi-image rules, 69 sources, 30 tools, 2 prompts, 2 resources
- Local and deterministic: no network at run time, no LLM inside
- 106 tests, including real MCP runs over stdio and streamable-HTTP

## Run

```
python mcp/swapna/main.py              # stdio (for clients that launch the server)
python mcp/swapna/main.py --http       # http://127.0.0.1:8010/mcp
python mcp/swapna/main.py --http --port 9000
python mcp/swapna/main.py --check      # validate every data file, exit 1 on problems
```

Env: `SWAPNA_MCP_HOST`, `SWAPNA_MCP_PORT`, `SWAPNA_JOURNAL` (path of the journal file). Run it as a script, not `python -m`, because the parent folder is called `mcp` and would shadow the MCP SDK. Needs `pip install "mcp>=1.30"` (Python 3.10+).

Client config (stdio), for example in Claude Desktop:

```json
{ "mcpServers": { "swapna": { "command": "python", "args": ["/workspaces/AI/mcp/swapna/main.py"] } } }
```

With `--http` use the URL above. There is no authentication; keep it on localhost or a trusted network.

## What it covers

| Area | Examples |
|---|---|
| Foundations | meaning of *svapna*, the four states (Mandukya), Brihadaranyaka's "junction", Vedanta / Nyaya / Vaisheshika / Yoga views |
| Vedic | RV 10.164 and 8.47, Atharvaveda dream charms, Chandogya woman-in-dream omen, Parishishta 68 |
| Puranas | Agni 229, Brahmavaivarta (Krishna to Nanda), Padma Bhumi-khanda 120, Matsya 242 and 131, Pancharatra |
| Ayurveda | Charaka's seven kinds of dream, fruitless dreams, prodromal and fatal dreams, Sushruta 29, doshas, sleep types |
| Jyotish | Tajika "judgement of dreams" (Hayanaratna, Varshatantra), popular claims flagged as such |
| Rules | four watches of the night and the delay to fruit, sleeping again, whom to tell, the later dream decides |
| Remedies | Vedic, Puranic, Ayurvedic, Islamic, popular (bedtime verse), modern (image rehearsal therapy) |
| World traditions | Jain 14/16 dreams, Buddhist, Islamic (three kinds), Jewish, Christian, Greek, Egyptian, Chinese, Japanese |
| Psychology and science | Freud, Jung, Hall and Van de Castle, continuity, activation-synthesis, threat simulation, nightmares, sleep paralysis, precognition evidence |
| Practice | dream journal with pattern analysis, lucid dreaming, Tibetan dream yoga, Yoga Sutra 1.38, incubation |
| Cases | Trijata, Bharata, Trishala, Maya, Pasenadi, Lavana, Ramanujan, creative-dream anecdotes |
| Safety | death-omen caution, when nightmares need a doctor, Tele-MANAS 14416 |

## Tools (30)

**Orientation:** `swapna_overview`, `server_health`, `list_topics`, `get_topic`, `search_knowledge` (ranked, typo-tolerant, understands Hindi/Marathi queries), `list_sources`, `get_source`
**Symbols:** `lookup_symbol` (English, Hindi, Marathi, transliteration), `list_symbols`, `symbols_by_outcome`
**Interpretation:** `interpret_dream`, `judge_sequence`, `interpretation_checklist`, `assess_fruitfulness`, `classify_dream_type`, `dream_timing`, `dosha_dream_analysis`, `tajika_dream_theme`
**Guidance:** `what_to_do_after`, `remedies`, `compare_traditions`, `scriptural_dreams`, `lucid_dreaming_guide`, `nightmare_and_sleep_safety`, `glossary`
**Journal (local file):** `journal_add`, `journal_list`, `journal_search`, `journal_patterns`, `journal_delete`

Prompts: `interpret_my_dream`, `review_my_dream_journal`. Resources: `swapna://overview`, `swapna://topic/{topic_id}`.

`interpret_dream("A white snake bit my hand while I rode an elephant", time_of_night="4:45 am", own_dosha="vata")` returns the symbols with classical, popular and psychological readings, the multi-image rules that fired, the classical lean, the watch of the night and the delay each text gives, which classical filters discount the dream, a type guess, what the texts advise, and a modern psychological view, with every source named.

## Design rules

- **Every statement has a stance:** `text` (what a named text says), `tradition`, `claim` (asserted, not verified here), `science`, `critique`, `method`, `guidance`, `legend`.
- **Every symbol reading is labelled** classical (traced to a text that was read), popular (dictionaries, no classical source) or psychological (hedged). Symbols with no classical reading say so.
- **Contradictions are shown, not hidden** (marriage, music, gold, ghee, bonds, six vs eight months...). See topic `text_disagreements`.
- **Death-omens are framed:** in Charaka and Sushruta they are signs for a physician about an ill patient; the same texts discount most dreams; modern research finds no predictive value. Output carries a `death_omen_note`; text with self-harm words gets a `support_note` first (India: 112, Tele-MANAS 14416).
- **No prediction:** the server reports tradition and says that precognition is unsupported (topic `precognition_evidence`).
- **Caste, ethnic and gender labels** in the classical lists are reproduced only as history (topic `caste_language_note`).
- **Privacy:** the journal is a JSON file on your machine (`mcp/swapna/journal/journal.json` by default).

## Data layout

```
data/sources.json        bibliography; each entry records how it was checked: registry (DOI resolved), web (page read), reference (not re-checked)
data/topics/*.md         long-form topics, "=== id" blocks with title / category / stance / tags / sources / related
data/cases.md            famous dreams (same block format)
data/symbols/*.txt       one symbol per line: id | name | aliases | group | verdict | outcomes | classical | popular | psychological
data/combos.txt          multi-image rules: id | requires | verdict | severity | text | sources
sw_core.py               loaders, BM25 search with typo tolerance and Devanagari expansion
sw_symbols.py            symbol detector (longest alias first, negation, word boundaries, Devanagari)
sw_engine.py             timing, fruitfulness filters, dosha and dream-type heuristics, Tajika
sw_interpret.py          interpretation, comparison, remedies, journal
swapna_server.py         the MCP tools, prompts, resources
```

To add a symbol, append a line to a file in `data/symbols/`, with classical readings only for statements you have read in the cited text, then run `python main.py --check` and the tests. The tests refuse unknown source keys, alias collisions, Cyrillic look-alike letters, unused sources and unsourced `text` topics.

## Tests

```
cd mcp/swapna && python -m unittest discover -s test -v
```

106 tests: data integrity and lints, key classical facts, search golden queries (English, Hindi, typos), timing arithmetic, every filter and rule, detection edge cases, interpretation, journal round trips, all 30 tools through the MCP layer, a stdio process run and a streamable-HTTP run.

## Verification status

- 19 journal and book references were resolved against Crossref (title, authors, year, journal matched); 28 sources were opened as web pages while building; 22 are standard references that were **not** re-checked (Freud, Jung, Artemidorus, Talmud, Ibn Sirin and similar). See `list_sources(check=...)`.
- The Brahmavaivarta verse numbers cited in symbols were re-checked against the English extract (all matched; one missing reading, "chained gives renown", was added).
- Not read in full: Matsya Purana 242 and 131 (summaries only), Harita Samhita, Atharvaveda Parishishta 68, Ashtanga Hridaya Sharirasthana 6, Parama Samhita, Bhavaprakasha, Kathasaritsagara, the Bhagavati Sutra, Mahasupina Jataka and Anguttara 5.196 (reference level), Ibn Sirin's manual. Popular claims about the Brihat Samhita having a dream chapter could not be confirmed and are not used.
- The Hindi and Marathi aliases and the Devanagari spellings were written from general knowledge and tested for detection, not reviewed by a native-speaker scholar.
- Per-symbol tables for Islamic, Greek, Chinese and other dream manuals are deliberately absent because they were not verified.
- Not medical, legal or financial advice. Educational and cultural material only.
