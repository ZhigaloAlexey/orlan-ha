# OIB Orlan Security — Home Assistant integration

[English](#english) · [Українська](#українська)

![Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg) ![License](https://img.shields.io/badge/license-MIT-blue.svg)

---

## English

Home Assistant integration for **"Lun" (Лунь) security panels by [OIB SYSTEMS](https://p-sec.eu/)** working in standalone mode through the manufacturer's cloud sites **[orlan.ua](https://orlan.ua)** and **[lun.ortus.io](https://lun.ortus.io)**.

The integration reads your panel's data from the site — arm status of every group, zones, PGM outputs, communication channels, main and backup power, and the event journal — and exposes it as Home Assistant entities and events. Use them on dashboards, in automations and for notifications.

### Important to know

- **Read-only.** You cannot arm or disarm the panel from Home Assistant. This is a limitation set by the manufacturer: the site does not offer this function. The integration only receives your data.
- **Data may arrive with a small delay.** This is also a manufacturer limitation: the integration shows what the site already has.
- **Standalone panels only.** The integration works with panels connected through **orlan.ua** or **lun.ortus.io**. Servers of third-party security companies (central monitoring stations) are **not supported**.
- **Unofficial.** This is a community project. It is not an official product of OIB SYSTEMS / P-SEC. All trademarks belong to their owners.

### Supported devices

- LanCom
- Лунь-19
- Лунь-11 Mod3
- Лунь-11 Mod4
- Лунь-11 Mod5
- Лунь-11 Mod6
- Лунь-23
- Лунь-25
- Лунь-25 Mod2
- Лунь-27C

> Tested on **Лунь-11 Mod3**. The other models use the same cloud platform; feedback from their owners is welcome.

### Installation

**Home Assistant Marketplace (recommended)**

1. Open **Settings → Marketplace** in Home Assistant.
2. Click the menu (`⋮`) in the top right corner and select **Add from link**.
3. Enter `https://github.com/ZhigaloAlexey/orlan-ha` and install the integration.
4. Restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration → OIB Orlan Security**.

**Manual**

Copy the `custom_components/orlan` folder into `/homeassistant/custom_components/` (or `/config/custom_components/`), restart Home Assistant and add the integration as in step 5.

### Configuration

Configuration UI translations are provided in `translations/en.json` and `translations/ru.json`.

| Field | Description | Default | Limits |
|---|---|---|---|
| Site | `orlan.ua` or `lun.ortus.io` (choose from the list) | `orlan.ua` | — |
| Email | Your account email on the site | — | — |
| Password | Your account password | — | — |
| Update interval (sec.) | How often the integration polls the site | **60** | **min 10**, max 3600 |
| Channel timeout (min.) | Maximum time since the last test of a communication channel (see below) | **6** | 1 – 60 |

Update interval and channel timeout can be changed later: **Settings → Devices & services → OIB Orlan Security → Configure**. Site, email and password cannot be changed there — remove the integration and add it again.

> Every update sends several requests to the manufacturer's server. A 60-second interval or longer is recommended. Please do not set it lower than you really need, to avoid unnecessary load on the manufacturer's infrastructure.

### What the integration creates

Everything is created **automatically** from the data on the site: groups, zones, PGM outputs and communication channels (SIM 1, SIM 2, Wi-Fi — whichever your panel has). One Home Assistant device is created per panel. If you add or remove groups, zones or outputs on the site, reload the integration (or restart Home Assistant). Items that disappear become *unavailable*.

> Some entity labels and event texts come directly from the site or source code and may appear in Russian or English depending on the source. You can rename any entity in Home Assistant.

#### Group arm status — `alarm_control_panel` (one per group)

The entity is named after the group on the site.

| State | Meaning |
|---|---|
| `armed_away` | Armed |
| `armed_home` | Armed, "stay at home" mode |
| `disarmed` | Disarmed |
| `unknown` | Not determined yet |

Attributes: `group_num`, `panel_id`, `state_label` (human-readable status text).

The status is **stored locally** and restored after a Home Assistant restart.

#### Binary sensors

| Entity | Created for | `on` | `off` |
|---|---|---|---|
| Zone: `<zone description> (<group>)` | every zone of every group | Zone violated / not normal | Normal |
| Channel: `Канал SIM 1` / `SIM 2` / `Wi-Fi` | every communication channel | **Problem** — the site reports a test error, or the last test is older than the channel timeout | OK |
| Output: `Выход PGM1`, `PGM2`, … | every PGM output | Output active | Output inactive |
| `Основное питание` (main power) | panel | **Problem** — mains power lost | Normal |
| `АКБ (резервное питание)` (backup battery) | panel | **Low / fault** — battery discharged or faulty | **Normal** |

Attributes: zones — `zone_num`, `group`, `zone_type`, `state_raw`; channels — `last_test`, `channel_name`, `minutes_since_last_test`; outputs — `output_num`, `output_name`; power and battery — `state_raw`, `description`.

#### Sensors

| Entity | Description |
|---|---|
| `Последнее событие: тип` | Type of the latest event |
| `Последнее событие: описание` | Description of the latest event, prefixed with the group number and name |
| `Последнее событие: время` | Time of the latest event |
| `Последний тест <channel>` | Date and time of the last test of each communication channel (one sensor per channel) |

The "latest event" sensors also carry the attributes `group`, `group_name`, `zone`, `codetype`, `descr`, `time`.

### How states are determined

- **Arm status** is taken from the panel's event journal (arming, disarming, arming with "stay at home", reports). The integration looks at today's events, and at the last 7 days if there are few. If the journal contains nothing new, the last known status is kept.
- **Main and backup power.** The site does not provide power data directly, so the integration follows the **events** (power loss / restoral, battery fault / restoral). By default power and battery are considered **normal**. The last known state is stored locally and survives restarts. If Home Assistant misses a "battery restored" event, the battery would stay in the fault state forever — to prevent this, the battery is reset to normal when main power is normal and the last battery fault is not newer than the last power event. A battery fault that arrives *later* than the power restoral stays in effect.
- **Communication channels.** Besides the test result reported by the site, the integration checks the time of the last test. If the site is reachable and shows "OK" but the last test is older than the configured **channel timeout**, the channel is marked as a **problem**. This catches situations when the site works but the manufacturer's server has stopped receiving data from the panel.
- **No connection to the site.** All entities become **unavailable**.

Event texts are recognised in Russian and English (the English texts are used on lun.ortus.io).

### Events for automations

The integration fires the following events on the Home Assistant event bus:

| Event | Fired when | Data |
|---|---|---|
| `orlan_arm_changed` | arm status of a group changes | `panel_id`, `group`, `group_name`, `old_state`, `new_state` |
| `orlan_zone_changed` | a zone state changes | `panel_id`, `zone_num`, `zone_description`, `group`, `old_state`, `new_state` |
| `orlan_new_event` | a new event appears in the journal | `panel_id`, `time`, `codetype`, `descr`, `group`, `zone` |

> `orlan_new_event` may fire once after a Home Assistant restart for the latest journal event. Check `time` in your automation conditions if this matters.

You can use the entities and events in your own automations, scripts and dashboards, and send notifications to your phone, messenger or any other service.

#### Examples

Notify when a group is armed or disarmed:

```yaml
triggers:
  - trigger: event
    event_type: orlan_arm_changed
actions:
  - action: notify.notify
    data:
      title: Security
      message: >-
        {{ trigger.event.data.group_name }}:
        {{ trigger.event.data.old_state }} → {{ trigger.event.data.new_state }}
```

Notify when a zone is violated:

```yaml
triggers:
  - trigger: event
    event_type: orlan_zone_changed
conditions:
  - condition: template
    value_template: "{{ trigger.event.data.new_state != 1 }}"
actions:
  - action: notify.notify
    data:
      message: "Zone: {{ trigger.event.data.zone_description }}"
```

Notify about power or battery problems:

```yaml
triggers:
  - trigger: state
    entity_id:
      - binary_sensor.your_main_power_entity
      - binary_sensor.your_battery_entity
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "{{ trigger.to_state.name }}: problem"
```

Replace the entity IDs with yours (**Settings → Devices & services → Entities**).

### Privacy and data storage

- Your credentials are stored in Home Assistant's own configuration.
- Arm status and power/battery state are stored **locally** in Home Assistant's `.storage` folder.
- The integration communicates **only** with the site you selected (orlan.ua or lun.ortus.io).
- No data is sent to third parties. No telemetry or analytics.

### Troubleshooting

- **"Invalid email or password"** — check that you can log in on the selected site with the same credentials, and that the correct site is selected.
- **All entities are unavailable** — the site is unreachable or the session could not be renewed. Check the Home Assistant log.
- **Debug log** — add to `configuration.yaml` and restart:

```yaml
logger:
  logs:
    custom_components.orlan: debug
```

### Links and keywords

- [OIB SYSTEMS (P-SEC)](https://p-sec.eu/)
- [OIB Systems](https://oib.systems)
- Sites: [orlan.ua](https://orlan.ua), [lun.ortus.io](https://lun.ortus.io)

Keywords: OIB SYSTEMS, P-SEC, Orlan, Ortus, Lun, Лунь, LanCom, Лунь-11, Лунь-19, Лунь-23, Лунь-25, Лунь-27C, security panel, alarm, burglar alarm, охоронна сигналізація, охранная сигнализация, Home Assistant, Marketplace.

### License

MIT
