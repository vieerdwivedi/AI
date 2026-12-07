# Prashna Shastra MCP

Free, local MCP server for **Prashna (horary astrology)**: Swiss Ephemeris + built-in classical tables. No web APIs.
Covers the Kerala school (*Prasna Marga*), the Tajika school (*Tajika Neelakanthi*, *Prasna Tantra*), the classical rules
(*Shatpanchashika*, *Brihat Jataka/Yatra*) and **KP horary (1-249)**, plus a searchable knowledge base of the whole subject.

> Prashna is a traditional system with no scientific validation. Results are rule-based **indications**, never guarantees, and never
> a substitute for medical, legal or financial advice. The server never pronounces on death (see `get_ethics_guidelines`).

## Run

```bash
pip install -r requirements.txt
python mcp/prashna/main.py --http            # http://127.0.0.1:8050/mcp  (PRASHNA_MCP_HOST / PRASHNA_MCP_PORT, --host, --port)
python mcp/prashna/main.py                   # stdio
python -m pytest mcp/prashna/test -q         # 170+ tests
```
Run it as a script (not `python -m`) so the folder name `mcp` does not shadow the MCP SDK.

## Input: the `moment`

```json
{"date": "2026-12-02", "time": "11:30", "place_name": "Mumbai"}
```
Local clock time of the question at the place. `place_name` uses an offline gazetteer; otherwise give `latitude`, `longitude` and
`timezone` (IANA) outside India. Omit date/time for "now". Sidereal Lahiri by default (`ayanamsa`: LAHIRI, KP_NEW, KP_OLD, RAMAN).

## Tools (55)

| Group | Tools |
|---|---|
| **One call** | `full_prashna_report` (chart, radicality, Arudha/Chatra, judgement, Tajika, Prasna Tantra rules, timing, optional KP/omens/breath) |
| **Chart** | `cast_prashna_chart`, `prashna_panchanga`, `check_radicality`, `compute_sphutas` (Gulika/Mandi, Prana, Deha, Mrityu, Trisphuta, Chatur-, Pancha-), `moon_analysis`, `multi_question_lagnas`, `planet_avasthas`, `natal_compatibility` |
| **Devices** | `get_arudha` (number 1-108, cowries, direction, touched body part, letter, sign; Veethi, Chatra, six rasis), `pranakshara`, `ashtamangala`, `root_number` |
| **Judgement** | `analyze_prashna` (32 question types, `relation` for another person), `judge_lost_article`, `judge_theft`, `judge_health`, `judge_pregnancy`, `judge_progeny`, `judge_marriage`, `judge_journey`, `judge_return_of_traveller`, `judge_victory`, `judge_rainfall`, `judge_chinta`, `sex_of_child` |
| **Tajika** | `tajika_pair`, `tajika_yogas` (all sixteen), `compute_sahams` |
| **Prasna Tantra** | `prasna_tantra_rules` (63 rules, 23 topics, stanza refs), `list_prasna_tantra_topics` |
| **KP** | `kp_number_info`, `kp_table` (generated 249), `kp_horary_analysis` (cuspal sub lords, A-D significators, ruling planets, event promise, transit windows) |
| **Timing** | `prashna_timing` (degree method, Krishneeya counts, Moon/Sun/Jupiter rule), `moon_ingress` |
| **Knowledge** | `prashna_overview`, `list_prashna_topics`, `get_prashna_topic`, `search_prashna_knowledge`, `list_classical_texts`, `get_glossary`, `list_question_types`, `get_question_type_guide`, `get_house_info`, `get_planet_info`, `get_sign_info`, `get_nakshatra_info`, `get_remedies`, `read_omens`, `swarodaya_reading`, `dream_timing`, `get_prayer_procedure`, `get_ethics_guidelines`, `get_limitations` |

The knowledge base has 63 topics in five groups (foundations, chart analysis, devices, tajika & kp, topics) covering every chapter area of
*Prasna Marga*: procedure, Arudha/Udaya/Chatra, touch, number, letter, direction, Ashtamangala/Swarna/Tambula/Deva Prashna, omens, breath,
Gulika and sphutas, lost articles, theft, missing persons, journeys, marriage, progeny, disease, longevity, career, wealth, property,
education, litigation, rainfall/crops/water, treasure, dreams, afflictions and remedies.

## How results are built

Every judgement returns its **evidence** (factor, signed weight, note, source). Raw scores run negative on average (many small cautions),
so the `lean` label is the **percentile** of the score among 1200 random charts for that question type (`calibration.py`, regenerate with
`tools_calibrate.py`). Check: on held-out charts the labels fall 9/19/38/22/11 % against a designed 10/20/40/20/10.

## Verified against sources

- KP table generated from first principles: 249 rows, 6 sign-split subs at #22/23, 62/63, 105/106, 145/146, 188/189, 228/229; #1 = 0°-0°46'40" Ketu/Ketu; #249 = Revati-Saturn.
- Prasna Tantra worked example (*Ma* → Aquarius), Prasna Marga letter table (ṭa Leo, ṇa Virgo), number 59 → Aquarius, Chatra illustration (Arudha Taurus, Lagna Leo → Leo).
- Tajika aspects, deeptamsa orbs, sixteen yogas, Poorna Ithasala within about one arc-minute (Prasna Tantra).
- Sunrise/sunset, weekday, hora, Gulika part and Sun's position checked against almanac values.

## Not computed (no verified algorithm)

Jaama Rasi, intercardinal-direction Arudha table, Tambula lagna, the five Maha-sutras, Nashta Jataka, most Sahams (Punya, Yashas, Putra only),
Ganesha/Rahu chakras, Prasna Tantra's Kalapinda time-of-fruition (ch. 4), the avastha Nipeeditha/Athiveerya. `get_limitations` lists them.

## Files

`prashna_server.py` (tools) · `astro.py` (Swiss Ephemeris engine) · `arudha.py` · `tajika.py` · `prasna_tantra.py` · `kp.py` · `judge.py` ·
`timing.py` · `qtypes.py` / `kb.py` / `kb2.py` (data and knowledge) · `calibration.py` · `state.py` · `places.py` · `test/`
