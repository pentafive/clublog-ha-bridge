# Roadmap

Future enhancements for clublog-ha-bridge.

## Pre-Publication (completed v0.2.0)

- [x] **Non-affiliation statement** — Clear statement in README
- [x] **ClubLog attribution** — Credit Michael Wells (G7VJR) as ClubLog creator/maintainer
- [x] **ClubLog site link** — Link to [clublog.org](https://clublog.org) in README and docs
- [x] **Donate page link** — Link to G7VJR's donate page
- [x] **Brand asset approval** — G7VJR approved (2026-02-06)
- [x] **Push to Forgejo** — Published to Forgejo + GitHub
- [x] **Unit tests** — 125 tests, all passing
- [x] **PII scrub** — Complete

## v0.3.0 — Wanted List Generation (completed)

*Core feature: compute "still needed" DXCC/band combos from ClubLog matrix*

- [x] **Wanted list computation** — Derive needed DXCC/band combos from DXCC matrix data
- [x] **Wanted list sensors** — DXCC Needed (entities) + DXCC Needed Bands (slots with wanted_list attribute)
- [x] **Options Flow** — Confirmation threshold (any/unconfirmed/unverified) + tracked bands
- [x] **Cross-bridge integration** — Output format compatible with pskr's `parse_wanted_list()`
- [x] **Docker parity** — WANTED_THRESHOLD and TRACKED_BANDS env vars

## v0.4.0 — Livestream & Expedition Alerting

- [ ] **Livestream alerting** — Cross-reference active livestreams with wanted list
- [ ] **Expedition tracking** — Alert when active DXpedition matches a needed entity
- [ ] **HA events** — `clublog_wanted_expedition` and `clublog_livestream` events for automations

## v0.5.0 — Adaptive Polling

- [ ] **Adaptive watch.php refresh** — Faster polling for active expeditions, slower for general callsigns (per G7VJR suggestion)
- [x] **Rate limit detection** — 403 circuit breaker implemented in v0.2.0 (immediate stop, user alert)
- [ ] **Adaptive backoff** — Progressive retry delays after transient errors

## v1.0.0 — Stable Release

- [ ] **Default catalog registration** — Submit to hacs/default (the catalog behind the Home Assistant Marketplace)
- [x] **Brand images** — Shipped in `custom_components/clublog/brand/` since v0.3.1. The home-assistant/brands route (PR #9436) was closed; custom integrations carry their own images since Home Assistant 2026.3
- [ ] **Community posts** — HA Community, QRZ Forums
- [ ] **LinkedIn post** — Portfolio announcement

## Future Considerations

- [ ] **Dashboard generator** — Web-based YAML generator (like pskr/wspr)
- [ ] **DXCC progress card** — Custom Lovelace card showing band/mode matrix
- [ ] **Multi-callsign support** — Track multiple callsigns (linked calls)
- [ ] **LoTW cross-reference** — Compare ClubLog confirmations with LoTW status

## Completed

### v0.3.0 (2026-02-22)
- [x] Wanted list computation from DXCC matrix + most_wanted universe
- [x] 2 new sensors (DXCC Needed, DXCC Needed Bands)
- [x] Options Flow for threshold + band selection
- [x] Docker parity with env vars
- [x] 25 unit tests for wanted list logic
- [x] Fixed endpoint ordering race condition (most_wanted before matrix)
- [x] Fixed band activity attribute format (dict hourly counts → integer sums)

### v0.2.0 (2026-02-05)
- [x] All 6 ClubLog API endpoints implemented
- [x] 12 sensors + 1 binary sensor
- [x] Per-endpoint polling with jitter (±10%)
- [x] User-Agent header on all requests
- [x] Application Password enforcement in config flow
- [x] Adjusted intervals per G7VJR guidance (most wanted weekly, activity daily)
- [x] Attribution on all entities
- [x] Wiki documentation
- [x] Brand assets created (icon + logo)

### v0.1.0 (2026-02-02)
- [x] Project scaffolded from pskr-ha-bridge template
- [x] Dual-mode architecture (HACS + Docker)
- [x] CI/CD workflows (Ruff, hassfest, HACS validation)
- [x] Community files (LICENSE, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT)

---

*Last updated: 2026-02-22*
