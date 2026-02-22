# ClubLog Data

## What is ClubLog?

[ClubLog](https://clublog.org) is the amateur radio community's premier DX logging and analysis platform. Created and maintained by Michael Wells (G7VJR), it provides DXCC progress tracking, most wanted rankings, expedition monitoring, and QSO analysis tools used by thousands of amateur radio operators worldwide.

## How It Works

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Logging    │────▶│   ClubLog    │────▶│   ClubLog API   │
│   Software   │     │   Server     │     │  (JSON/REST)    │
│  (ADIF/LoTW) │     └──────────────┘     └────────┬────────┘
└─────────────┘                                    │
                                                   ▼
                                          ┌────────────────┐
                                          │ Home Assistant  │
                                          │  (This Bridge)  │
                                          └────────────────┘
```

1. **Log Uploads** — Operators upload QSO logs (ADIF files) to ClubLog
2. **Server Processing** — ClubLog computes DXCC status, rankings, activity data
3. **API Endpoints** — JSON REST API exposes computed data
4. **This Integration** — Polls API endpoints and creates HA sensors

## API Endpoints Used

This integration polls 6 ClubLog API endpoints:

### DXCC Matrix (`json_dxccchart.php`)

**Auth:** API key + email + Application Password
**Poll interval:** 60 minutes (server caches for 60 min)

Returns your DXCC progress as a matrix of entities and bands with status values:

| Status | Meaning |
|--------|---------|
| 1 | Confirmed (QSL received) |
| 2 | Worked (QSO logged but not confirmed) |
| 3 | Verified (confirmed via LoTW) |
| Missing | Not worked on that band |

The integration computes totals: how many unique DXCC entities you've worked, confirmed, and verified across all bands.

**Features:**
- Filterable by mode (All, CW, Phone, Data)
- Linked callsigns are combined automatically
- Satellite QSOs can be included/excluded

### Watch/Monitor (`watch.php`)

**Auth:** API key
**Poll interval:** 10 minutes

Returns detailed activity data for a callsign:

| Field | Description |
|-------|-------------|
| `clublog_info.total_qsos` | Total QSOs uploaded to ClubLog |
| `clublog_info.last_clublog_upload` | Timestamp of last log upload |
| `is_expedition` | Whether callsign is flagged as expedition |
| `has_oqrs` | Whether OQRS (Online QSL Request System) is enabled |
| QSOs by band/mode | 24-hour breakdown |
| Spots/skimmer by band | 24-hour breakdown |
| 7-day QSO totals | Daily counts |

**Important:** The API parameter is `call`, not `callsign`. Using `callsign` returns an empty response.

### Most Wanted (`mostwanted.php`)

**Auth:** None (public endpoint)
**Poll interval:** Weekly

Returns the global most wanted DXCC entity ranking as a dictionary of `{rank: ADIF_entity_code}`. Typically contains ~340 entities.

This list changes infrequently. ClubLog's maintainer (G7VJR) recommends weekly polling.

### Expeditions (`expeditions.php`)

**Auth:** None (public endpoint, undocumented — discovered via `?api=1`)
**Poll interval:** 60 minutes

Returns currently active DXpeditions as an array:

```json
[
  ["CALLSIGN", "2026-01-15", 12345],
  ["CALLSIGN2", "2026-02-01", 6789]
]
```

Each entry: `[callsign, start_date, qso_count]`

### Livestreams (`livestreams.php`)

**Auth:** None (public endpoint, undocumented — discovered via `?api=1`)
**Poll interval:** 10 minutes

Returns active ClubLog livestreams as an array:

```json
[
  ["CALLSIGN", 123, "2026-02-05", "https://clublog.org/livestream/CALLSIGN"]
]
```

Each entry: `[callsign, dxcc_code, date, url]`

### Activity (`activity_json.php`)

**Auth:** API key
**Poll interval:** Daily

Returns band activity data showing hourly QSO distribution by band. Must include `lastyear=1` parameter to avoid server timeout (504).

G7VJR notes this data is only updated a few times per year, so daily polling is more than sufficient.

## Data Freshness

| Data Type | How Often It Changes | Our Poll Rate |
|-----------|---------------------|---------------|
| DXCC Matrix | When you upload logs | 60 min (matches server cache) |
| Watch Data | When QSOs/spots occur | 10 min |
| Most Wanted | Rarely (big contest weekends) | Weekly |
| Activity | A few times per year | Daily |
| Expeditions | When DXpeditions start/end | 60 min |
| Livestreams | When streams start/stop | 10 min |

## DXCC Explained

DXCC (DX Century Club) is amateur radio's most prestigious operating award. It requires confirmed contacts with at least 100 DXCC "entities" (roughly countries/territories).

| Term | Meaning |
|------|---------|
| **Worked** | You made a QSO with a station in that entity |
| **Confirmed** | The contact is confirmed (QSL card or electronic) |
| **Verified** | Confirmed via Logbook of The World (LoTW) — ARRL's electronic system |
| **DXCC Entity** | A country, territory, or special area recognized by the ARRL |
| **Band** | Frequency range (160m, 80m, 40m, 30m, 20m, 17m, 15m, 12m, 10m, 6m) |
| **Mode** | Operating mode (CW, Phone/SSB, Data/FT8) |

There are currently ~340 active DXCC entities. Working all of them across multiple bands and modes is the pursuit of dedicated DXers.

## Rate Limiting

ClubLog enforces strict rate limits:

- **403 responses** indicate rate limiting or invalid credentials
- Excessive 403s can trigger an **IP-level firewall block**
- The integration **ceases all requests** on persistent failures
- All intervals include **±10% jitter** to prevent synchronized polling bursts
- The coordinator uses **staggered initial fetches** (5-second offsets) to avoid startup burst

## Wanted List Computation (v0.3.0)

The integration computes a "still needed" list by comparing your DXCC matrix against the ClubLog most wanted universe (~340 entities). For each entity in the universe, and for each tracked band, it checks whether the matrix entry meets your configured threshold.

### Confirmation Thresholds

| Threshold | Needed If... | Use Case |
|-----------|-------------|----------|
| **Any** | Not present in matrix at all | "I haven't worked this entity on this band" |
| **Unconfirmed** | Status is not 1 (confirmed) or 3 (verified) | "I need a QSL or LoTW confirmation" |
| **Unverified** | Status is not 3 (verified) | "I need LoTW verification" |

### Example

Say you have 81 DXCC entities worked, 46 confirmed, and you're tracking 6 bands (160m, 80m, 40m, 20m, 15m, 10m) with threshold "Any":

- The most wanted universe has ~340 entities
- If none of your 81 worked entities overlap with the most wanted list (common for stations that have mostly worked easily available entities), the result is 340 needed entities x 6 bands = **2040 band slots**
- As you work new entities on specific bands, the count drops — each successful QSO on a tracked band removes one slot from the list
- Switching to threshold "Unconfirmed" would also include entities you've worked but haven't gotten QSL/LoTW confirmation for

### Output Format

The wanted list is stored as a comma-separated string in the `wanted_list` attribute of the DXCC Needed Bands sensor:

```
1:20m,1:40m,10:20m,10:40m,100:20m,100:40m,150:40m,339:15m,339:20m
```

Each pair is `DXCC_ADIF_CODE:band` (lowercase, sorted). This format is directly compatible with pskr-ha-bridge's `parse_wanted_list()` function.

### Configuration

**HACS:** Settings > Devices & Services > ClubLog > Configure
- **Confirmation Threshold** — What counts as "worked enough"
- **Tracked Bands** — Which HF bands to include

**Docker:** Environment variables
- `WANTED_THRESHOLD=any` (any | unconfirmed | unverified)
- `TRACKED_BANDS=160m,80m,40m,20m,15m,10m`

## Cross-Project Integration

ClubLog data powers the "wanted list" concept across related bridges:

```
clublog-ha-bridge (DXCC matrix)
  → compute "still needed" DXCC/band combinations
  → wanted list in sensor attributes
      ↓
pskr-ha-bridge (filters PSKReporter spots for wanted entities)
wspr-ha-bridge (filters WSPR propagation data for wanted entities)
```

**End-to-end example:**
1. ClubLog matrix shows you haven't worked DXCC entity 339 (Scarborough Reef) on 20m
2. The wanted list includes `339:20m`
3. pskr-ha-bridge receives a PSKReporter spot for a station in entity 339 on 20m
4. pskr-ha-bridge fires a `pskr_wanted_spot` event
5. Your HA automation sends a push notification: "Scarborough Reef on 20m — BS7H, SNR 12dB"
6. You tune to the frequency and make the QSO

This same flow works with wspr-ha-bridge for WSPR propagation alerts — "propagation detected to entity 339 on 20m" tells you the band is open even before spots appear.

## Related Resources

- [ClubLog](https://clublog.org/) — Official website
- [ARRL DXCC](https://www.arrl.org/dxcc) — DXCC award program
- [Logbook of The World](https://lotw.arrl.org/) — Electronic QSL confirmation
- [PSKReporter](https://pskreporter.info/) — Real-time spot reporting
