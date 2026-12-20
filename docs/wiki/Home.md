<p align="center">
  <img src="https://raw.githubusercontent.com/pentafive/clublog-ha-bridge/main/images/logo.png" alt="ClubLog HA Bridge" width="400">
</p>

# ClubLog HA Bridge

Welcome to the ClubLog HA Bridge wiki!

> Data provided by [ClubLog](https://clublog.org), created and maintained by Michael Wells (G7VJR). This project is independently developed and is not affiliated with ClubLog.

## Quick Links

- [Dashboard Examples](Dashboard-Examples) - Lovelace cards, use cases, and automations
- [Troubleshooting](Troubleshooting) - Common issues and solutions
- [ClubLog Data](ClubLog-Data) - Understanding ClubLog API data

## Why Use This?

- **DXCC Progress at a Glance** — See worked/confirmed/verified counts on your HA dashboard instead of logging into clublog.org
- **Wanted List for Spot Filtering** — Automatically generate "still needed" DXCC/band pairs that feed into [pskr-ha-bridge](https://github.com/pentafive/pskr-ha-bridge) and [wspr-ha-bridge](https://github.com/pentafive/wspr-ha-bridge) for filtered spot alerting
- **DXpedition Awareness** — Active expeditions appear automatically; combine with the wanted list for "rare one I need is on the air" alerts
- **Milestone Tracking** — Automated notifications when you hit DXCC milestones (100 confirmed, Honor Roll, etc.)
- **Station Health Dashboard** — Combine with pskr, wspr, and web888 bridges for a single pane of glass showing your complete station status

## Getting Started

### Installation

1. **Home Assistant integration (Recommended)**
   - Open Settings > Marketplace, select **Add from link** and enter `https://github.com/pentafive/clublog-ha-bridge` (on Home Assistant older than 2026.11: HACS > Custom repositories, type Integration)
   - Install "ClubLog HA Bridge"
   - Restart Home Assistant if asked (HACS always needs a restart)
   - Add via Settings > Devices & Services > ClubLog
   - Requires Home Assistant 2024.12 or newer

2. **Docker**
   ```bash
   git clone https://github.com/pentafive/clublog-ha-bridge.git
   cp .env.example .env
   docker compose up -d
   ```

### Required Credentials

You need four pieces of information from ClubLog:

| Credential | Where to Get It |
|------------|----------------|
| **API Key** | [Request here](https://clublog.org/need_api.php) or via ClubLog helpdesk |
| **Email** | Your ClubLog account email |
| **Application Password** | [ClubLog Settings > Application Passwords](https://clublog.org/edituser.php?tab=6) (NOT your login password) |
| **Callsign** | Your amateur radio callsign |

**Important:** Use an Application Password, not your main ClubLog login password. Application Passwords are designed for third-party integrations and can be revoked independently.

## Sensors Overview

### DXCC Progress (5 sensors)

| Sensor | Description |
|--------|-------------|
| DXCC Worked | Total DXCC entities with at least one QSO logged |
| DXCC Confirmed | Total DXCC entities confirmed (QSL received) |
| DXCC Verified | Total DXCC entities verified via LoTW |
| DXCC Needed | Unique DXCC entities with at least one needed band |
| DXCC Needed Bands | Total DXCC/band slots still needed (wanted list in attributes) |

### Expeditions & Community (3 sensors)

| Sensor | Description |
|--------|-------------|
| Active Expeditions | Count of active DXpeditions (list in attributes) |
| Active Livestreams | Count of active ClubLog livestreams (list in attributes) |
| Most Wanted Entities | Total DXCC entities in the most wanted list (top 10 in attributes) |

### Callsign Monitor (4 sensors)

| Sensor | Description |
|--------|-------------|
| Total QSOs | Total QSOs uploaded to your ClubLog account |
| Is Expedition | Whether your callsign is flagged as an expedition |
| Has OQRS | Whether Online QSL Request System is enabled |
| Last Upload | Timestamp of your last log upload |

### Band Activity (1 sensor)

| Sensor | Description |
|--------|-------------|
| Band Activity | Number of active bands with per-band QSO totals in attributes |

### Diagnostics (2 sensors)

| Sensor | Description |
|--------|-------------|
| API Status | Binary sensor — ON when ClubLog API is reachable |
| API Errors | Consecutive API error count with per-endpoint breakdown (disabled by default) |

## Polling Intervals

All intervals include ±10% random jitter to avoid synchronized polling bursts, as recommended by ClubLog's maintainer (G7VJR).

| Endpoint | Default | Rationale |
|----------|---------|-----------|
| DXCC Matrix | 60 min | Server caches responses for 60 minutes |
| Watch/Monitor | 10 min | Callsign activity summary |
| Most Wanted | Weekly | List changes infrequently |
| Activity Data | Daily | Updated only a few times per year |
| Expeditions | 60 min | Active DXpedition list |
| Livestreams | 10 min | Active livestream list |

## What's New

### v0.3.0

- **DXCC Wanted List** — Computes "still needed" DXCC/band pairs from your matrix
- **2 new sensors** — DXCC Needed (entities) + DXCC Needed Bands (slots with wanted_list attribute)
- **Options Flow** — Configure confirmation threshold (Any/Unconfirmed/Unverified) and tracked bands via HA UI
- **Cross-bridge integration** — Output format compatible with pskr-ha-bridge's `parse_wanted_list()`
- **Docker env vars** — `WANTED_THRESHOLD` and `TRACKED_BANDS` for Docker mode
- **Bug fixes** — Endpoint ordering race condition, band activity attribute format

### v0.2.1

- **Initial fetch fix** — All endpoints now fetch on first coordinator cycle (was: only matrix fetched, others waited 5 minutes)
- **Watch key fix** — API uses `last_clublog_upload`, not `last_upload` (verified against live API)
- **Null response guards** — Prevents crash if API returns empty body
- **Buy Me a Coffee** — Support link in README and wiki

### v0.2.0

- **12 sensors + 1 binary sensor** (was 3 sensors)
- **All 6 ClubLog endpoints** polled (was 3)
- **Polling jitter** on all intervals (per G7VJR)
- **User-Agent header** on all API requests (`clublog-ha-bridge/0.2.1`)
- **Device grouping** — all sensors grouped under one "ClubLog" device in HA
- **Rich attributes** — expedition lists, most wanted top 10, per-band activity, livestream URLs
- **Per-endpoint error tracking** — individual endpoint health in binary sensor attributes
- **Connection pooling** — uses HA's shared aiohttp session (HACS mode)
- **Attribution** — "Data provided by ClubLog (clublog.org)" on all entities
- **Docker parity** — Docker bridge publishes same sensors as HACS integration

## Support

- [GitHub Issues](https://github.com/pentafive/clublog-ha-bridge/issues)
- [Buy Me a Coffee](https://buymeacoffee.com/pentafive) — Support development of this and other HA integrations
- [ClubLog](https://clublog.org/)
- [Support ClubLog](https://clublog.org/donate.php) — If you find ClubLog valuable, please consider donating
