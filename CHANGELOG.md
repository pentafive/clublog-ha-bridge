# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.2] - 2026-12-30

### Security
- **Credentials could end up in the log and in a sensor attribute.** When ClubLog answered with an HTTP error other than 403, the message included the full address of the request, with your API key and, for the DXCC matrix, your email and Application Password. It was written to the log and to the API Status sensor's `..._last_error` attributes, which the recorder keeps. Messages now only say what went wrong, such as `HTTP 500`.
- **The Docker bridge** wrote the same address to its log, also when it could not connect, and for every request with `DEBUG_MODE` on. Fixed as well.
- **What to do:** look for `password=` or `api=` in your Home Assistant or container log, and in the API Status sensor's history. If you find them, or have shared a log, replace your Application Password (and ask ClubLog about the API key). Updating does not remove what is already in old logs, history and backups; a new password makes it useless.

### Added
- **Reconfigure** changes the API key, email or Application Password without setting up the integration again. It is in the menu next to your callsign on the integration's page.
- Setup checks your details with ClubLog, so a typo shows up right away. It sends one request each time you submit the form. Reconfigure does the same.

### Changed
- The API key and Application Password are masked while you type them.
- Spaces around what you enter during setup are removed.

### Fixed
- An empty list instead of a DXCC table is now read as an account without QSOs, not reported as an error.

---

## [0.3.1] - 2026-12-20

### Fixed
- **Last Upload sensor** — The sensor is a timestamp, but it passed ClubLog's upload time to Home Assistant as plain text. Once ClubLog reported an upload, Home Assistant rejected the state on every update (`ValueError: Invalid datetime`). The time is now parsed and treated as UTC; "never uploaded" and unreadable values show as unknown.

### Added
- **Marketplace metadata** — `categories` and `connectivity` in the manifest, and brand images in `custom_components/clublog/brand/` so the Home Assistant Marketplace can show them before install.
- Tests that check the sensor's value through the integration's own code, and that Home Assistant accepts it.

### Changed
- Minimum Home Assistant version is now **2024.12** (`hacs.json`), the first release that provides what the options flow uses.
- README and wiki install steps describe the Home Assistant Marketplace (HACS on Home Assistant older than 2026.11).
- CI runs the tests with Home Assistant installed, on pushes and pull requests to `main`, with weekly and manual runs of the validation workflows.
- Docker bridge: removed the obsolete `version` key from `docker-compose.yaml`; `pyproject.toml` requires Python 3.10 or newer and carries the release version.

---

## [0.3.0] - 2026-02-22

### Added
- **DXCC Wanted List** — Computes "still needed" DXCC/band pairs from your DXCC matrix
- **DXCC Needed sensor** — Count of unique DXCC entities with at least one needed band
- **DXCC Needed Bands sensor** — Total DXCC/band slots still needed (wanted list in attributes)
- **Options Flow** — Configure confirmation threshold and tracked bands via HA UI
- **Three confirmation thresholds** — Any (not worked), Unconfirmed (not QSL/LoTW), Unverified (not LoTW)
- **Band selection** — Choose which HF bands to include in the wanted list
- **Cross-bridge integration** — Output format compatible with pskr-ha-bridge's `parse_wanted_list()`
- **Docker parity** — `WANTED_THRESHOLD` and `TRACKED_BANDS` env vars for Docker mode

### Fixed
- **Endpoint ordering** — Most wanted now always fetches before DXCC matrix, ensuring the DXCC universe is populated before wanted list computation on the first poll cycle
- **Band activity attributes** — Per-band QSO totals now correctly sum hourly counts from the API's dict format (was returning raw dicts instead of integer totals)

## [0.2.1] - 2026-02-06

### Fixed
- Initial stagger bug: all endpoints now fetch on first coordinator cycle (was: only matrix fetched, others waited 5 minutes due to stagger vs 300s wake cycle)
- Watch `last_upload` key name: API uses `last_clublog_upload`, not `last_upload` (verified against live API responses)
- Null response guards on all endpoint fetches — prevents crash if API returns empty body

### Changed
- Application Password docs now link directly to `clublog.org/edituser.php?tab=6`
- Config flow app_password description shortened for cleaner UI
- Wiki uses logo image instead of icon for consistency with README

### Added
- Buy Me a Coffee link in README and wiki

## [0.2.0] - 2026-02-05

### Added
- 12 sensors + 1 binary sensor (up from 3 sensors)
- All 6 ClubLog API endpoints: DXCC matrix, watch/monitor, most wanted, expeditions, livestreams, band activity
- Expedition sensor with active DXpedition list in attributes
- Most wanted sensor with top 10 rankings in attributes
- Watch data sensors: total QSOs, expedition status, OQRS status, last upload timestamp
- Livestream sensor with active stream details in attributes
- Band activity sensor with per-band QSO totals in attributes
- API status binary sensor (connectivity, diagnostic category)
- API consecutive errors diagnostic sensor with per-endpoint breakdown
- Device grouping — all sensors appear under one "ClubLog" device in Home Assistant
- Rich attributes (expedition lists, most wanted top 10, per-band data, livestream URLs)
- Attribution on all entities ("Data provided by ClubLog (clublog.org)")
- User-Agent header on all API requests (`clublog-ha-bridge/0.2.0`)
- Polling jitter (±10% on all intervals) per G7VJR recommendation
- Staggered initial endpoint fetches to avoid startup burst
- Per-endpoint error tracking with consecutive error counts
- Connection pooling via `async_get_clientsession` (HACS mode)
- `requests.Session` with connection reuse (Docker mode)
- Wiki documentation: Home, Dashboard Examples, Troubleshooting, ClubLog Data

### Changed
- Coordinator rewritten: single coordinator with per-endpoint interval tracking (was: all endpoints on same timer)
- Most wanted default interval: weekly (was: 24 hours) per G7VJR guidance
- Activity default interval: daily (was: 60 minutes) per G7VJR guidance — data updated only a few times per year
- Application Password emphasis in config flow descriptions and documentation
- Docker bridge publishes all sensors matching HACS integration (was: 3 basic sensors)
- Docker bridge includes device config block on all MQTT discovery messages
- Docker bridge uses `json_attributes_topic` for rich sensor attributes

### Fixed
- `__init__.py` listed `Platform.BINARY_SENSOR` but `binary_sensor.py` didn't exist — HA would error on setup
- Coordinator created new `aiohttp.ClientSession` on every update instead of using HA's shared session

## [0.1.0] - 2026-02-02

### Added
- Initial project scaffold
- Dual-mode architecture: HACS integration + Docker/MQTT bridge
- HACS custom component skeleton (`custom_components/clublog/`)
- Docker bridge skeleton with polling loop placeholder
- ConfigFlow for ClubLog API key, email, Application Password, and callsign
- DataUpdateCoordinator skeleton for polling-based data fetching
- Sensor platform skeleton with proposed sensor definitions
- CI/CD workflows (Ruff linting, hassfest validation, HACS validation)
- Project documentation (README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT)
