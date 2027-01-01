![Sedekah Je](custom_components/sedekahje/brand/logo.png)

[![GitHub Repo stars](https://raw.githubusercontent.com/zubir2k/homeassistant-sedekahje/badges/stars.svg)](https://github.com/zubir2k/homeassistant-sedekahje/stargazers)
[![hacs_badge](https://raw.githubusercontent.com/zubir2k/homeassistant-sedekahje/badges/hacs-default.svg)](https://github.com/hacs/default)
[![hacs_badge](https://raw.githubusercontent.com/zubir2k/homeassistant-sedekahje/badges/hacs-integration.svg)](https://github.com/hacs/integration)
[![Download Count](https://raw.githubusercontent.com/zubir2k/homeassistant-sedekahje/badges/installs.svg)](https://analytics.home-assistant.io/)
[![Buy](https://raw.githubusercontent.com/zubir2k/homeassistant-sedekahje/badges/belanja-coffee.svg)](https://zubirco.de/buymecoffee)
[![GitHub Release](https://raw.githubusercontent.com/zubir2k/homeassistant-sedekahje/badges/release.svg)](https://github.com/zubir2k/homeassistant-sedekahje/releases/)

> [!Note]
> Requires Home Assistant 2024.11 or newer. On Home Assistant 2026.11+ it installs from **Settings > Marketplace**.

## Features

- **Interactive Dashboard Card (`custom:sedekahje-card`)**: Bundled Leaflet map + nearby list with `person.*` / `zone.home` switcher pills, **Terdekat** / **Rawak** mode, QR popup with **Save QR** PNG download, and **Info** link to `sedekah.je`.
- **Scannable DuitNow QR `image` entities**: Generates crisp PNG QR codes locally from `qrContent` (`image.sedekah_je_qr_code` for featured/random and `image.sedekah_je_nearest_qr_code` for the nearest institution).
- **Friday Sedekah Jumaat Persistent Notification**: Automatically sends a persistent notification every Friday at your configured time with a fresh random QR code and institution details.
- **Sensors**:
  - `sensor.sedekah_je_featured_institution`: Name, category, city, state, supported payments, coordinates, and direct link.
  - `sensor.sedekah_je_total_institutions`: Total indexed institutions and per-category counts.
  - `sensor.sedekah_je_nearest_institution`: Nearest institution to your Home zone with `top_5` list.
- **Buttons & Actions**:
  - `button.sedekah_je_next_random_institution` & `sedekahje.next_random`
  - `button.sedekah_je_send_jumaat_reminder` & `sedekahje.send_jumaat_reminder`

## Installation

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=zubir2k&repository=homeassistant-sedekahje&category=integration)

1. Open **HACS** (or **Settings > Marketplace** on Home Assistant 2026.11+) and search for **Sedekah Je** (or click the badge above; if it doesn't appear yet, add `https://github.com/zubir2k/homeassistant-sedekahje` as a custom repository of type **Integration** as a fallback).
2. Download **Sedekah Je** and restart Home Assistant.

### Manual Installation

Copy `custom_components/sedekahje` into your Home Assistant `config/custom_components/` directory and restart Home Assistant.

## Setup

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=sedekahje)

1. Go to **Settings > Devices & services > Add integration**.
2. Search for **Sedekah Je**.
3. Optionally filter by **State** or **Category**, and enable the **Friday Sedekah Jumaat** persistent notification time.

## Dashboard Card

Add the **Sedekah Je** card from the Lovelace card picker (or via YAML):

![Sedekah Je Dashboard Card](assets/card-preview.png)

```yaml
type: custom:sedekahje-card
entity: sensor.sedekah_je_nearest_institution
show_map: true
limit: 5
```

## Example Automation

Trigger a Sedekah Jumaat reminder 30 minutes before Zohor on Fridays (or anytime via `sedekahje.send_jumaat_reminder`):

```yaml
alias: Sedekah Jumaat Reminder
triggers:
  - trigger: time
    at: "12:30:00"
conditions:
  - condition: time
    weekday:
      - fri
actions:
  - action: sedekahje.send_jumaat_reminder
    data:
      state: Selangor
      category: masjid
      refresh: true
```

## 🗑️ Removal

1. Go to **Settings > Devices & services**, select **Sedekah Je**, and click **Delete**.
2. Remove the **Sedekah Je** integration from **HACS** (or delete `custom_components/sedekahje`).
3. Restart Home Assistant.

## 🎖️ Credits & Attribution

- Data & platform by [Sedekah.je](https://sedekah.je) (`khrnchn/sedekah-je`).
- Powered by [`python-sedekahje`](https://pypi.org/project/python-sedekahje/).

## 📢 Join us

<a href="https://home-assistant.my/projects.html">
  <picture>
    <source media="(prefers-color-scheme: dark)"
      srcset="https://home-assistant.my/badge/ha-malaysia-dark.png">
    <source media="(prefers-color-scheme: light)"
      srcset="https://home-assistant.my/badge/ha-malaysia.png">
    <img alt="Home Assistant Malaysia"
      src="https://home-assistant.my/badge/ha-malaysia.png" width="220">
  </picture>
</a>

## 📄 License

This project is licensed under the [MIT License](LICENSE).
