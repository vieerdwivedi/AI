# Progress: Karma & Reincarnation MCP

Status: **complete** (all planned topics covered; 89/89 tests pass; coverage audit 77/77; live HTTP and stdio smoke tests passed).

## Build log
1. Engine (`kb_engine.py`): Entry schema with confidence labels, validation, BM25 search with diacritic folding and synonym canonicalisation (kamma=karma, nibbana=nirvana, reincarnation=rebirth...).
2. Bibliography first (`data_sources.py`), then tradition profiles, then concept modules per tradition, then cosmology, research, philosophy, practices, glossary, myths, frameworks, comparison matrix, timeline, study paths, thinkers.
3. API layer (`kr_api.py`) and MCP wrapper (`kr_server.py`), entry point `main.py` (port 8006, stdio/HTTP).
4. Tests after each stage; coverage audit (`kr_taxonomy.py`) exposed 18 uncovered topics, all researched and added (`data_gaps_a.py`, `data_gaps_b.py`).
5. Retrieval tuning from a 25-question probe: kind weights (biographies no longer outrank concepts), question-style aliases (`ALIASES`), regex ten-courses classifier; regression tests added.
6. Enrichment of 25 thin entries (`ENRICH`).

## Research log (web-verified during the build)
Stevenson/Tucker/UVA case counts; Jain 148 karmas (5+9+2+28+4+93+2+5; Svetambara 158); Upanishadic origin and scholarship (Britannica, Bronkhorst, Kane); Pali suttas (AN 6.63, AN 3.99, SN 36.21, MN 135/136); Tibetan bardo and Karma Lingpa; gilgul (Jewish Encyclopedia, Encyclopaedia Judaica); Origen and the 553 council (Schlesinger thesis); Pew 2025 (35 countries) and Pew India 2021 (fetched and checked: karma 77%, reincarnation 40% of Hindus); Pythagoras (SEP); Sikh view (Encyclopaedia of Sikhism); Ambedkar; Dalai Lama's 2 July 2025 statement and Chinese response; Chinese retribution (chengfu, Ganying Pian, ledgers, Ten Kings, Teiser); Genshin; mizuko kuyo (Hardacre, LaFleur); Zoroastrian, Manichaean, Baha'i positions; Shaiva Siddhanta malas; Ayurveda daiva/purushakara; Shanti Devi and Pollock cases.

## Decisions
* Built in its own folder `karma_reincarnation/` because a separate `karma/` build (three-kinds-of-karma, port 8004) appeared in the same directory during the work; it was left untouched.
* Entries state what traditions teach and label confidence; contested claims are presented as contested. No advice on medical, legal or end-of-life matters.
* No invented URLs: only pages actually opened are linked.

## Known limits / ideas
* Nichiren, Aboriginal spirit-child, Cayce/Scientology and some Ayurveda details rest on standard secondary knowledge with hedged wording; verify before publishing.
* Popular statistics (Pew) and succession politics (tulku) are dated; re-check.
* Possible future additions: more primary-text passage summaries (Pali Nikayas beyond those cited), Tantric Buddhist karma practices, regional ethnography (Myanmar, Thailand), Korean/Vietnamese retribution practice.
