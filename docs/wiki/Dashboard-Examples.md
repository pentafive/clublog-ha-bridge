# Dashboard Examples

This page provides Home Assistant dashboard examples for the ClubLog integration.

**Quick Links:**
- [Use Cases](#use-cases)
- [DXCC Progress Cards](#dxcc-progress-cards)
- [Wanted List Cards](#wanted-list-cards)
- [Expedition & Livestream Cards](#expedition--livestream-cards)
- [Callsign Monitor Cards](#callsign-monitor-cards)
- [Health Monitoring Cards](#health-monitoring-cards)
- [Complete Dashboard](#complete-dashboard)
- [Automations](#automations)
- [Entity Mapping (Docker vs HACS)](#entity-mapping-docker-vs-hacs)

## Required Frontend Cards

For the full dashboard experience, install these cards from the Marketplace (HACS on Home Assistant older than 2026.11):

| Card | Purpose | Install |
|------|---------|---------|
| [mushroom](https://github.com/piitaya/lovelace-mushroom) | Modern entity cards, chips, titles | Marketplace > Dashboards |
| [mini-graph-card](https://github.com/kalkih/mini-graph-card) | Simple trend charts | Marketplace > Dashboards |

**Minimum requirement:** The basic entities card works without custom cards.

---

## Use Cases

ClubLog HA Bridge serves several real-world scenarios for amateur radio operators:

**DXCC Progress at a Glance** — Instead of logging into clublog.org to check your DXCC standings, see worked/confirmed/verified counts on your Home Assistant dashboard alongside other station metrics. Useful during contests or after uploading a batch of QSOs.

**Wanted List for Spot Filtering** — The wanted list feeds into [pskr-ha-bridge](https://github.com/pentafive/pskr-ha-bridge) and [wspr-ha-bridge](https://github.com/pentafive/wspr-ha-bridge), so you only get alerts for spots that match DXCC/band pairs you still need. No more drowning in irrelevant spot notifications.

**DXpedition Awareness** — Active DXpeditions appear automatically. Combined with the wanted list, you can set up automations that alert you when an expedition is active on a band you need.

**Station Health Dashboard** — Combine ClubLog data with other HA integrations (pskr-ha-bridge, wspr-ha-bridge, web888-ha-bridge) for a single pane of glass showing your complete amateur radio station status.

**Milestone Tracking** — Automated alerts when you hit DXCC milestones (100 confirmed, 200 worked, etc.) for award tracking without manually checking.

---

## DXCC Progress Cards

Track your DXCC standings — how many entities you've worked, confirmed via QSL card, and verified via LoTW. These are the core metrics every DXer monitors.

### Basic Entities Card

```yaml
type: entities
title: ClubLog - DXCC Progress
entities:
  - entity: sensor.clublog_dxcc_worked
    name: Worked
  - entity: sensor.clublog_dxcc_confirmed
    name: Confirmed
  - entity: sensor.clublog_dxcc_verified
    name: Verified (LoTW)
```

### Glance Card

```yaml
type: glance
title: DXCC Progress
entities:
  - entity: sensor.clublog_dxcc_worked
    name: Worked
  - entity: sensor.clublog_dxcc_confirmed
    name: Confirmed
  - entity: sensor.clublog_dxcc_verified
    name: Verified
  - entity: binary_sensor.clublog_api_status
    name: API
```

### Mushroom Cards

```yaml
type: vertical-stack
cards:
  - type: custom:mushroom-title-card
    title: ClubLog DXCC Progress
    subtitle: Worked / Confirmed / Verified

  - type: horizontal-stack
    cards:
      - type: custom:mushroom-entity-card
        entity: sensor.clublog_dxcc_worked
        name: Worked
        icon_color: blue
      - type: custom:mushroom-entity-card
        entity: sensor.clublog_dxcc_confirmed
        name: Confirmed
        icon_color: green
      - type: custom:mushroom-entity-card
        entity: sensor.clublog_dxcc_verified
        name: Verified
        icon_color: purple
```

### DXCC Progress Trend

```yaml
type: custom:mini-graph-card
name: DXCC Progress (30 days)
entities:
  - entity: sensor.clublog_dxcc_worked
    name: Worked
    color: "#1E88E5"
  - entity: sensor.clublog_dxcc_confirmed
    name: Confirmed
    color: "#43A047"
  - entity: sensor.clublog_dxcc_verified
    name: Verified
    color: "#8E24AA"
hours_to_show: 720
points_per_hour: 0.04
line_width: 2
show:
  labels: true
  points: false
  legend: true
```

---

## Wanted List Cards

The wanted list is the bridge between your ClubLog DXCC progress and real-time spot alerting via pskr-ha-bridge and wspr-ha-bridge. These cards show what you still need and provide the data that powers filtered spot notifications.

**How it works:** The integration compares your DXCC matrix against the ~340 most wanted entities, checking each entity on each tracked band. The result is a list of DXCC/band pairs you haven't worked (or confirmed, or verified — depending on your threshold setting). This list is stored in the sensor's attributes in a format that pskr-ha-bridge and wspr-ha-bridge can consume directly.

### Wanted List Summary

```yaml
type: entities
title: DXCC Wanted List
entities:
  - entity: sensor.clublog_dxcc_needed
    name: Entities Needed
  - entity: sensor.clublog_dxcc_needed_bands
    name: Band Slots Needed
  - entity: sensor.clublog_dxcc_worked
    name: Worked
  - entity: sensor.clublog_dxcc_confirmed
    name: Confirmed
  - entity: sensor.clublog_dxcc_verified
    name: Verified (LoTW)
```

### Mushroom Wanted + Progress

```yaml
type: vertical-stack
cards:
  - type: custom:mushroom-title-card
    title: DXCC Wanted List
    subtitle: Still needed for pskr/wspr filtering

  - type: horizontal-stack
    cards:
      - type: custom:mushroom-entity-card
        entity: sensor.clublog_dxcc_needed
        name: Needed
        icon_color: red
      - type: custom:mushroom-entity-card
        entity: sensor.clublog_dxcc_needed_bands
        name: Band Slots
        icon_color: orange
      - type: custom:mushroom-entity-card
        entity: sensor.clublog_dxcc_worked
        name: Worked
        icon_color: blue
```

### Wanted List Details (Markdown)

Display the full wanted list from the sensor's attributes:

```yaml
type: markdown
title: Wanted DXCC/Band Pairs
content: >
  {% set wl = state_attr('sensor.clublog_dxcc_needed_bands', 'wanted_list') %}
  {% if wl %}
  **{{ states('sensor.clublog_dxcc_needed_bands') }}** band slots needed
  across **{{ states('sensor.clublog_dxcc_needed') }}** entities

  | DXCC | Band |
  |------|------|
  {% for pair in wl.split(',')[:30] %}
  {% set parts = pair.split(':') %}
  | {{ parts[0] }} | {{ parts[1] }} |
  {% endfor %}
  {% if wl.split(',') | length > 30 %}
  *...and {{ wl.split(',') | length - 30 }} more*
  {% endif %}
  {% else %}
  All tracked DXCC/band combinations worked!
  {% endif %}
```

---

## Expedition & Livestream Cards

DXpeditions are organized operations to rare DXCC entities — exactly the stations you want to catch. These cards show what's active right now. Combined with the wanted list, you can automate "a rare one I need is on the air" alerts.

### Expeditions Overview

```yaml
type: entities
title: DXpeditions & Community
entities:
  - entity: sensor.clublog_active_expeditions
    name: Active Expeditions
  - entity: sensor.clublog_active_livestreams
    name: Active Livestreams
  - entity: sensor.clublog_most_wanted_count
    name: Most Wanted Entities
```

### Mushroom Expedition Chips

```yaml
type: custom:mushroom-chips-card
chips:
  - type: entity
    entity: sensor.clublog_active_expeditions
    name: Expeditions
    icon_color: orange
  - type: entity
    entity: sensor.clublog_active_livestreams
    name: Livestreams
    icon_color: red
  - type: entity
    entity: sensor.clublog_most_wanted_count
    name: Wanted
    icon_color: amber
```

### Expedition Details (Markdown)

Use a Markdown card to display expedition details from attributes:

```yaml
type: markdown
title: Active DXpeditions
content: >
  {% set exps = state_attr('sensor.clublog_active_expeditions', 'expeditions') %}
  {% if exps %}
  | Call | Date | QSOs |
  |------|------|------|
  {% for e in exps[:10] %}
  | {{ e.call }} | {{ e.date }} | {{ e.qso_count }} |
  {% endfor %}
  {% else %}
  No active expeditions.
  {% endif %}
```

---

## Callsign Monitor Cards

Monitor your own callsign's ClubLog profile — total QSOs uploaded, last log upload timestamp, expedition/OQRS status, and per-band activity. Useful for confirming your log uploads are reaching ClubLog and seeing your activity breakdown by band.

### Watch Data

```yaml
type: entities
title: ClubLog - Callsign Monitor
entities:
  - entity: sensor.clublog_watch_total_qsos
    name: Total QSOs
  - entity: sensor.clublog_watch_last_upload
    name: Last Upload
  - entity: sensor.clublog_watch_is_expedition
    name: Expedition Status
  - entity: sensor.clublog_watch_has_oqrs
    name: OQRS Enabled
```

### Band Activity

```yaml
type: entities
title: Band Activity
entities:
  - entity: sensor.clublog_band_activity
    name: Active Bands
```

The band activity sensor includes per-band QSO totals in its attributes. To display individual bands, use a Markdown card:

```yaml
type: markdown
title: Band Activity Breakdown
content: >
  {% set attrs = states.sensor.clublog_band_activity.attributes %}
  {% for key, value in attrs.items() if key.startswith('band_') %}
  - **{{ key | replace('band_', '') }}**: {{ value }} QSOs
  {% endfor %}
```

---

## Health Monitoring Cards

API health cards let you know when something is wrong with the ClubLog connection — credential issues, rate limiting, or network problems. The conditional alert card only appears when there's a problem, keeping your dashboard clean during normal operation.

### Diagnostic Panel

```yaml
type: entities
title: ClubLog Health
show_header_toggle: false
entities:
  - entity: binary_sensor.clublog_api_status
    name: API Connectivity
  - entity: sensor.clublog_api_consecutive_errors
    name: API Errors
```

### Conditional Alert Card

```yaml
type: conditional
conditions:
  - entity: binary_sensor.clublog_api_status
    state: "off"
card:
  type: markdown
  content: |
    ## ClubLog API Unreachable
    No endpoint has succeeded in the last 2 hours.
    Check your credentials and network connectivity.
    Review `sensor.clublog_api_consecutive_errors` attributes for per-endpoint details.
```

---

## Complete Dashboard

A full ClubLog dashboard combining progress, wanted list, expeditions, and health into a single view. Copy-paste this as a starting point and customize to your needs.

```yaml
type: vertical-stack
cards:
  # --- DXCC Progress ---
  - type: entities
    title: DXCC Progress
    entities:
      - entity: sensor.clublog_dxcc_worked
        name: Worked
      - entity: sensor.clublog_dxcc_confirmed
        name: Confirmed
      - entity: sensor.clublog_dxcc_verified
        name: Verified (LoTW)
      - entity: sensor.clublog_dxcc_needed
        name: Still Needed
      - entity: sensor.clublog_dxcc_needed_bands
        name: Band Slots Needed

  # --- Expeditions & Community ---
  - type: glance
    title: Expeditions & Community
    entities:
      - entity: sensor.clublog_active_expeditions
        name: Expeditions
      - entity: sensor.clublog_active_livestreams
        name: Livestreams
      - entity: sensor.clublog_most_wanted_count
        name: Most Wanted
      - entity: binary_sensor.clublog_api_status
        name: API

  # --- Wanted List Detail ---
  - type: markdown
    title: Wanted DXCC/Band Pairs
    content: >
      {% set wl = state_attr('sensor.clublog_dxcc_needed_bands', 'wanted_list') %}
      {% if wl %}
      **{{ states('sensor.clublog_dxcc_needed_bands') }}** band slots needed
      across **{{ states('sensor.clublog_dxcc_needed') }}** entities

      | DXCC | Band |
      |------|------|
      {% for pair in wl.split(',')[:20] %}
      {% set parts = pair.split(':') %}
      | {{ parts[0] }} | {{ parts[1] }} |
      {% endfor %}
      {% if wl.split(',') | length > 20 %}
      *...and {{ wl.split(',') | length - 20 }} more*
      {% endif %}
      {% else %}
      All tracked DXCC/band combinations worked!
      {% endif %}

  # --- Health ---
  - type: conditional
    conditions:
      - entity: binary_sensor.clublog_api_status
        state: "off"
    card:
      type: markdown
      content: |
        ## ClubLog API Unreachable
        Check your credentials and network connectivity.
```

---

## Automations

Automations turn ClubLog data into actionable notifications. These are the most common patterns.

### Alert on API Failure

Get notified when the ClubLog API has been unreachable for 30 minutes — could indicate credential issues, rate limiting, or network problems.

```yaml
automation:
  - alias: "ClubLog API Alert"
    trigger:
      - platform: state
        entity_id: binary_sensor.clublog_api_status
        to: "off"
        for:
          minutes: 30
    action:
      - service: notify.mobile_app
        data:
          title: "ClubLog Alert"
          message: "ClubLog API has been unreachable for 30 minutes"
```

### DXCC Milestone Alert

Celebrate when you hit a DXCC milestone. Change `above: 100` to whatever target you're chasing — 100 for DXCC, 200 for 5BDXCC progress, 300 for Honor Roll.

```yaml
automation:
  - alias: "DXCC Milestone"
    trigger:
      - platform: numeric_state
        entity_id: sensor.clublog_dxcc_confirmed
        above: 100
    action:
      - service: notify.mobile_app
        data:
          title: "DXCC Milestone!"
          message: "You now have {{ states('sensor.clublog_dxcc_confirmed') }} DXCC entities confirmed!"
```

### New Expedition Alert

Log when new DXpeditions appear. Combine with the wanted list to focus on expeditions to entities you need.

```yaml
automation:
  - alias: "New Expedition Detected"
    trigger:
      - platform: numeric_state
        entity_id: sensor.clublog_active_expeditions
        above: 0
    action:
      - service: logbook.log
        data:
          name: "DXpedition"
          message: "{{ states('sensor.clublog_active_expeditions') }} active expedition(s)"
```

### Wanted DXCC Spot Alert (with pskr-ha-bridge)

The primary cross-bridge use case. When pskr-ha-bridge spots a station matching a DXCC/band pair from your wanted list, get an immediate notification. Requires [pskr-ha-bridge](https://github.com/pentafive/pskr-ha-bridge) configured with the wanted list from this integration.

```yaml
automation:
  - alias: "Wanted DXCC Spot Alert"
    description: "Alert when PSKReporter spots a wanted DXCC/band combo"
    trigger:
      - platform: event
        event_type: pskr_wanted_spot
    action:
      - service: notify.mobile_app
        data:
          title: "Wanted DXCC Spotted!"
          message: >
            {{ trigger.event.data.matched_country_name }}
            on {{ trigger.event.data.band }}
            ({{ trigger.event.data.sender_callsign }},
            SNR {{ trigger.event.data.snr }}dB)
```

### Wanted List Progress Notification

Get a daily summary of your wanted list progress. Useful for tracking how your needed count decreases as you work new entities.

```yaml
automation:
  - alias: "Daily DXCC Progress Summary"
    trigger:
      - platform: time
        at: "18:00:00"
    action:
      - service: notify.mobile_app
        data:
          title: "DXCC Daily Summary"
          message: >
            Worked: {{ states('sensor.clublog_dxcc_worked') }} |
            Confirmed: {{ states('sensor.clublog_dxcc_confirmed') }} |
            Still needed: {{ states('sensor.clublog_dxcc_needed') }} entities
            ({{ states('sensor.clublog_dxcc_needed_bands') }} band slots)
```

---

## Entity Mapping (Docker vs HACS)

Entity IDs differ between deployment methods due to how Home Assistant generates them.

### Docker Mode Entity IDs

Docker uses MQTT discovery with explicit `object_id`, producing predictable entity IDs:

| Sensor | Docker Entity ID |
|--------|-----------------|
| DXCC Worked | `sensor.clublog_dxcc_worked_total` |
| DXCC Confirmed | `sensor.clublog_dxcc_confirmed_total` |
| DXCC Verified | `sensor.clublog_dxcc_verified_total` |
| DXCC Needed | `sensor.clublog_dxcc_needed_count` |
| DXCC Needed Bands | `sensor.clublog_dxcc_needed_band_count` |
| Active Expeditions | `sensor.clublog_active_expeditions` |
| Most Wanted | `sensor.clublog_most_wanted_count` |
| Total QSOs | `sensor.clublog_watch_total_qsos` |
| Is Expedition | `sensor.clublog_watch_is_expedition` |
| Has OQRS | `sensor.clublog_watch_has_oqrs` |
| Last Upload | `sensor.clublog_watch_last_upload` |
| Livestreams | `sensor.clublog_active_livestreams` |
| Band Activity | `sensor.clublog_band_activity` |
| API Errors | `sensor.clublog_api_consecutive_errors` |
| API Status | `binary_sensor.clublog_api_status` |

### HACS Mode Entity IDs

HACS uses `has_entity_name = True` with a device, so HA generates entity IDs from the device name and entity name. The format is typically:

`sensor.clublog_CALLSIGN_SENSOR_NAME`

For example, with callsign KD5QLM: `sensor.clublog_kd5qlm_dxcc_worked`

**Check your actual entity IDs** in Settings > Devices & Services > ClubLog after setup.

**Tip:** The dashboard YAML examples above use short names like `sensor.clublog_dxcc_worked`. Replace these with your actual entity IDs from the Entities list. Docker users should use the Docker entity IDs from the table above.
