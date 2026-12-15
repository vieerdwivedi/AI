# Panchang MCP server

A local, fully offline MCP server for the Hindu Panchang. It uses Swiss Ephemeris (`pyswisseph`) directly, with
its own root finder for exact start/end times. No web APIs, no API keys.

```
python mcp/panchang/main.py --http            # http://127.0.0.1:8008/mcp  (env PANCHANG_MCP_HOST / PANCHANG_MCP_PORT)
python mcp/panchang/main.py                   # stdio
python mcp/panchang/test/run_all.py           # ~300 checks (add --fast to skip the slow protocol/sweep files)
```

Run it as a script (not `python -m`), so the folder name `mcp` does not shadow the MCP SDK.

## Giving a place

Every tool takes `location`:

```json
{"place_name": "Mumbai"}                                   // ~190 places in an offline gazetteer (India incl. pilgrimage towns, diaspora cities)
{"latitude": 19.07, "longitude": 72.87}                    // time zone is found automatically
{"latitude": 40.5, "longitude": -74.4, "timezone": "America/New_York", "elevation_m": 20}
```

`options` (all optional): `ayanamsa` (LAHIRI default; RAMAN, KP, FAGAN_BRADLEY, TRUE_CITRA ... 14 in total),
`month_system` (`amanta` | `purnimanta`, both names are always returned), `sunrise_definition` (`drik` default | `center` | `center_refraction`).

## Tools (28)

| Area | Tools |
|---|---|
| Day | `get_panchang` (everything for a Panchang day, with `sections` filter, English + Hindi summary), `get_panchang_at` (any moment: births, events, doshas), `get_sun_moon_times`, `get_limb_timeline` (tithi/nakshatra/yoga/karana over up to 31 days) |
| Muhurta | `get_muhurtas` (Brahma, Sandhyas, Abhijit, Vijaya, Godhuli, Nishita, Amrit Kalam; Rahu Kala, Yamaganda, Gulika, Dur Muhurta, Varjyam; 30-muhurta grid), `get_choghadiya`, `get_hora`, `get_lagna_table`, `get_special_yogas` (Sarvartha/Amrit Siddhi, Ravi, Pushkar, Guru/Ravi Pushya, Anandadi, Bhadra, Panchaka, Gandmool), `get_chandra_tara_balam`, `find_muhurta` (scored best days and windows for 12 activities), `list_muhurta_activities` |
| Calendar | `get_hindu_calendar` (months incl. adhika, Vikram/Shaka/Kali years, samvatsara, ritu, ayana, Tamil/Malayalam/Bengali/Odia dates), `get_month_panchang`, `get_panchang_table` (up to 370 days, JSON or CSV), `get_new_full_moons`, `get_sankrantis` |
| Search | `find_hindu_date` (lunar date to Gregorian), `get_tithi_birthday`, `find_element` (every Pushya, every Ekadashi, every Vishti in a range) |
| Events | `get_festivals` (major festivals, jayantis, vratas, Ekadashi with Smarta/Vaishnava dates and Parana window, Pradosh, Sankashti, Purnima, Amavasya, Pitru Paksha Shraddha, sankrantis, eclipses), `get_eclipses` (visibility, contacts, Sutak) |
| Other | `get_planet_positions`, `get_sankalpa`, `lookup`: `find_place`, `list_ayanamsas`, `explain_term`, `get_server_info` |

Times are local ISO strings at the place. `end_ghati_pala` gives the traditional time since sunrise. In text summaries, hours past
midnight use the Drik style (`25:02+`).

## Conventions (and where they come from)

* **Panchang day** = sunrise to next sunrise; the weekday is that of the sunrise. Sun: upper limb with refraction. Moon rise/set: disc centre
  without refraction (this is what Drik uses; checked: New Delhi 19 Dec 2026 moonrise 13:22, moonset 02:45).
* **Lunar month**: named by the Sun's sidereal sign at the starting new moon. A month without a sankranti is **adhika** (detected, not tabulated; matches the known
  leap months of 2012, 2015, 2018, 2020, 2023 and 2026). Krishna paksha belongs to the next month name in purnimanta. Adhika months keep one label.
* **Muhurtas**: day and night are divided into 15 muhurtas (not 48 minutes). Brahma = 14th night muhurta; Pratah/Sayahna Sandhya = 1.5 night muhurtas; Abhijit = 8th day muhurta;
  Vijaya = 11th; Nishita = 8th night muhurta; Rahu/Yama/Gulika = eighths of the day by weekday.
* **Festivals**: tithi interval plus an observance rule (sunrise, Purvahna, Madhyahna, Aparahna, Pradosh, Nishita, moonrise, Arunodaya), Bhadra-aware for Raksha Bandhan and Holika Dahan,
  a Dashami-viddha check for Ekadashi, separate Smarta and Vaishnava dates for Ekadashi and Janmashtami. The rule used is returned in `observance.rule`.

## Validation

* Drik Panchang (New Delhi, Mumbai, Dec 2026): sunrise/sunset/moon times, tithi, nakshatra (pada), yoga and karana boundaries to the minute, Brahma, Sandhyas, Abhijit, Vijaya,
  Nishita, Rahu Kala, Dur Muhurta (Saturday), Sutak for the 3 Mar 2026 eclipse.
* Festival dates: 2025 and 2026 reference lists (about 60 dates), all 22 Ekadashis of 2026 including Smarta/Vaishnava splits, Janmashtami 2025 (both dates), Pitru Paksha 2026.
* Independent checks: new moons against eclipse maxima, a 1-minute brute-force scan of every limb boundary, tables compared with PyJHora, historical new moon of 11 Aug 1999,
  years 1000-2999 swept for crashes, concurrency, offline guarantee (sockets blocked), real MCP sessions over stdio and HTTP.

## Known differences and limits

* **Adhika-year festivals**: ordinary festivals are placed in the regular (nija) month. Drik Panchang observes a few (e.g. Ganga Dussehra 2026: 25 May) in the adhika month's Shukla paksha.
* **Dur Muhurta** tables differ between traditions; this uses one classical table (only Saturday verified against Drik). `find_muhurta` is a heuristic scoring of classical rules for planning help;
  weddings and rites need a priest for lagna and local custom.
* Moshier ephemeris is used when Swiss Ephemeris files are absent (about 1 arc-second Sun, 3 Moon: timings within seconds). `get_server_info` reports which one is in use.
* No Panchang day exists at polar latitudes in polar day/night (a clear error is returned).
* Not included: Gowri Panchangam / Nalla Neram, Tamil Yoga, Agnivasa/Shivavasa, Jain/Sikh/Nepali calendars, Sankranti punya-kaal windows, day-by-day Navratri.
* Sunrise-based dates for places far from the given coordinates can shift by a day; pass exact coordinates for a local Panchang.
