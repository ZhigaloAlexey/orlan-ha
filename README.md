# OIB Orlan Security — Home Assistant integration

[English](#english) · [Українська](#українська)

![HACS](https://img.shields.io/badge/HACS-Integration-orange.svg) ![License](https://img.shields.io/badge/license-MIT-blue.svg)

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

**Requirements:** Home Assistant with [HACS](https://hacs.xyz) installed and set up.

#### Option 1 — HACS marketplace

1. In the Home Assistant sidebar open **HACS**.
2. Click **Explore & download repositories** (bottom-right corner; in older HACS versions: **Integrations → + Explore & download repositories**).
3. Type **Orlan** or **OIB Orlan Security** in the search field and open **OIB Orlan Security**.
4. Click **Download**, keep the latest version selected and click **Download** again.
5. Continue with [After the download](#after-the-download).

If the integration is not found in the search, use Option 2.

#### Option 2 — Add by link (custom repository)

1. In HACS click **⋮** (top-right corner) → **Custom repositories**.
2. In the **Repository** field paste the link:
   `https://github.com/ZhigaloAlexey/orlan-ha`
3. In the **Type** field select **Integration** and click **Add**. Close the dialog.
4. Find **OIB Orlan Security** in HACS (search **Orlan**) and open it.
5. Click **Download**, keep the latest version selected and click **Download** again.
6. Continue with [After the download](#after-the-download).

#### After the download

1. Restart Home Assistant: **Settings → System → Restart**. Wait until it is back online.
2. Open **Settings → Devices & services** and click **+ Add integration** (bottom-right corner).
3. Type **OIB Orlan** in the search field and select **OIB Orlan Security**.
4. Fill in the form (see [Configuration](#configuration)): site, email, password, update interval and channel timeout. Click **Submit**.
5. If the login succeeds, the integration is added. Open it to see the panel device and all its entities. If you see **"Invalid email or password"**, check that you can log in on the selected site with the same credentials.
6. Optionally assign the new device to an area.

**Updating.** HACS shows a notification when a new version is available (also in **Settings → System → Updates**). Open **HACS → OIB Orlan Security → Update**, then restart Home Assistant.

**The integration is not in the "Add integration" list?** Restart Home Assistant once more and refresh the browser page with `Ctrl+F5`. If it is still missing, check **Settings → System → Logs** for errors from `custom_components.orlan`.

#### Manual installation

1. Download the latest release (`.zip`) from the repository's [Releases](https://github.com/ZhigaloAlexey/orlan-ha/releases) page: https://github.com/ZhigaloAlexey/orlan-ha
2. Copy the `custom_components/orlan` folder into `/homeassistant/custom_components/orlan` (or `/config/custom_components/orlan` in some setups).
3. Restart Home Assistant.
4. Add the integration as described in steps 2–4 of [After the download](#after-the-download).

### Configuration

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

> Configuration dialogs (`config_flow` / options) are translated via `translations/en.json`. Entity names and values from the panel/site may depend on the site data language or Home Assistant settings; you can also rename any entity in Home Assistant.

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
- https://oib.systems
- Sites: [orlan.ua](https://orlan.ua), [lun.ortus.io](https://lun.ortus.io)

**Keywords:** OIB SYSTEMS, P-SEC, Orlan, orlan.ua, Ortus, lun.ortus.io, Lun, Лунь, LanCom, Лунь-11 Mod3, Лунь-11 Mod4, Лунь-11 Mod5, Лунь-11 Mod6, Лунь-19, Лунь-23, Лунь-25, Лунь-25 Mod2, Лунь-27C, security panel, alarm panel, alarm system, burglar alarm, intruder alarm, home security, smart home, home automation, Home Assistant, HACS, custom integration, cloud polling, arm / disarm status, security zones, PGM output, battery monitoring, mains power monitoring, GSM, SIM, Wi-Fi channel test, event journal, охоронна сигналізація, охранная сигнализация, Ukraine.

**Hashtags:**

#HomeAssistant #HACS #HomeAssistantIntegration #CustomIntegration #SmartHome #HomeAutomation #HomeSecurity #AlarmSystem #AlarmPanel #SecurityPanel #BurglarAlarm #IntruderAlarm #Orlan #OrlanUA #Ortus #LunOrtus #Lun #Lun11 #Lun19 #Lun23 #Lun25 #Lun27C #LanCom #OIBSystems #PSEC #PGM #BatteryMonitoring #Ukraine #IoT #CloudPolling

### License

MIT

---

## Українська

Інтеграція Home Assistant для **охоронних панелей «Лунь» виробництва [OIB SYSTEMS](https://p-sec.eu/)**, що працюють в автономному режимі через хмарні сайти виробника **[orlan.ua](https://orlan.ua)** та **[lun.ortus.io](https://lun.ortus.io)**.

Інтеграція зчитує дані вашої панелі із сайту — стан охорони кожної групи, зони, виходи PGM, канали зв'язку, основне та резервне живлення, журнал подій — і надає їх як сутності та події Home Assistant. Їх можна використовувати на панелях керування, в автоматизаціях та для сповіщень.

### Важливо знати

- **Лише читання.** Керувати панеллю (ставити на охорону чи знімати) з Home Assistant неможливо. Це обмеження виробника: сайт не надає такої функції. Інтеграція лише отримує ваші дані.
- **Дані можуть надходити з невеликою затримкою.** Це також обмеження виробника: інтеграція показує те, що вже є на сайті.
- **Лише панелі в автономному режимі.** Інтеграція працює з панелями, підключеними через **orlan.ua** або **lun.ortus.io**. Сервери сторонніх охоронних компаній (пульти централізованого спостереження) **не підтримуються**.
- **Неофіційна.** Це проєкт спільноти. Він не є офіційним продуктом OIB SYSTEMS / P-SEC. Усі торгові марки належать їхнім власникам.

### Підтримувані пристрої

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

> Перевірено на **Лунь-11 Mod3**. Інші моделі використовують ту саму хмарну платформу; відгуки їхніх власників вітаються.

### Встановлення

**Вимоги:** Home Assistant з установленим і налаштованим [HACS](https://hacs.xyz).

#### Варіант 1 — маркетплейс HACS

1. У бічному меню Home Assistant відкрийте **HACS**.
2. Натисніть **Explore & download repositories** (у правому нижньому куті; у старіших версіях HACS: **Integrations → + Explore & download repositories**). У локалізованому інтерфейсі назва кнопки може відрізнятись.
3. У полі пошуку введіть **Orlan** або **OIB Orlan Security** і відкрийте **OIB Orlan Security**.
4. Натисніть **Download** (Завантажити), залиште обраною останню версію та знову натисніть **Download**.
5. Продовжте з розділу [Після завантаження](#після-завантаження).

Якщо інтеграцію не знайдено в пошуку, скористайтесь варіантом 2.

#### Варіант 2 — додавання за посиланням (власний репозиторій)

1. У HACS натисніть **⋮** (праворуч угорі) → **Custom repositories** (Користувацькі репозиторії).
2. У полі **Repository** (Репозиторій) вставте посилання:
   `https://github.com/ZhigaloAlexey/orlan-ha`
3. У полі **Type** (Тип) оберіть **Integration** (Інтеграція) і натисніть **Add** (Додати). Закрийте вікно.
4. Знайдіть **OIB Orlan Security** у HACS (пошук **Orlan**) і відкрийте її.
5. Натисніть **Download**, залиште обраною останню версію та знову натисніть **Download**.
6. Продовжте з розділу [Після завантаження](#після-завантаження).

#### Після завантаження

1. Перезапустіть Home Assistant: **Налаштування → Система → Перезапустити**. Дочекайтесь, поки він знову буде доступний.
2. Відкрийте **Налаштування → Пристрої та служби** і натисніть **+ Додати інтеграцію** (у правому нижньому куті).
3. У полі пошуку введіть **OIB Orlan** і виберіть **OIB Orlan Security**.
4. Заповніть форму (див. [Налаштування](#налаштування)): сайт, email, пароль, інтервал оновлення та таймаут каналу. Натисніть **Надіслати**.
5. Якщо вхід успішний, інтеграцію додано. Відкрийте її, щоб побачити пристрій панелі та всі його сутності. Якщо з'явилось повідомлення **«Невірний email або пароль»**, перевірте, що з цими самими даними можна увійти на обраному сайті.
6. За бажанням призначте новий пристрій області (кімнаті).

**Оновлення.** HACS показує сповіщення, коли доступна нова версія (також у **Налаштування → Система → Оновлення**). Відкрийте **HACS → OIB Orlan Security → Update**, потім перезапустіть Home Assistant.

**Інтеграції немає в списку «Додати інтеграцію»?** Ще раз перезапустіть Home Assistant і оновіть сторінку браузера через `Ctrl+F5`. Якщо її досі немає, перегляньте **Налаштування → Система → Журнали** — помилки від `custom_components.orlan`.

#### Встановлення вручну

1. Завантажте останній реліз (`.zip`) зі сторінки [Releases](https://github.com/ZhigaloAlexey/orlan-ha/releases) репозиторію: https://github.com/ZhigaloAlexey/orlan-ha
2. Скопіюйте папку `custom_components/orlan` до `/homeassistant/custom_components/orlan` (або `/config/custom_components/orlan` у деяких установках).
3. Перезапустіть Home Assistant.
4. Додайте інтеграцію, як описано в кроках 2–4 розділу [Після завантаження](#після-завантаження).

### Налаштування

| Поле | Опис | За замовчуванням | Обмеження |
|---|---|---|---|
| Сайт | `orlan.ua` або `lun.ortus.io` (вибір зі списку) | `orlan.ua` | — |
| Email | Email вашого облікового запису на сайті | — | — |
| Пароль | Пароль вашого облікового запису | — | — |
| Інтервал оновлення (сек.) | Як часто інтеграція опитує сайт | **60** | **мін. 10**, макс. 3600 |
| Таймаут каналу зв'язку (хв.) | Максимальний час від останнього тесту каналу зв'язку (див. нижче) | **6** | 1 – 60 |

Інтервал оновлення та таймаут каналу можна змінити пізніше: **Налаштування → Пристрої та служби → OIB Orlan Security → Налаштувати**. Сайт, email і пароль там змінити не можна — видаліть інтеграцію та додайте її знову.

> Кожне оновлення надсилає на сервер виробника кілька запитів. Рекомендований інтервал — 60 секунд або більше. Будь ласка, не встановлюйте менше, ніж справді потрібно, щоб не створювати зайвого навантаження на інфраструктуру виробника.

### Що створює інтеграція

Усе створюється **автоматично** за даними з сайту: групи, зони, виходи PGM та канали зв'язку (SIM 1, SIM 2, Wi-Fi — залежно від вашої панелі). Для кожної панелі створюється один пристрій Home Assistant. Якщо на сайті додати або видалити групи, зони чи виходи — перезавантажте інтеграцію (або Home Assistant). Елементи, що зникли, стають *недоступними*.

> Назви сутностей і дані з панелі/сайту можуть залежати від мови даних на сайті або налаштувань Home Assistant; будь-яку сутність також можна перейменувати в Home Assistant.

#### Стан охорони груп — `alarm_control_panel` (по одній на групу)

Сутність названа за назвою групи на сайті.

| Стан | Значення |
|---|---|
| `armed_away` | Під охороною |
| `armed_home` | Під охороною, режим «Залишаюсь вдома» |
| `disarmed` | Знято з охорони |
| `unknown` | Ще не визначено |

Атрибути: `group_num`, `panel_id`, `state_label` (текстовий опис стану).

Стан **зберігається локально** і відновлюється після перезапуску Home Assistant.

#### Бінарні сенсори

| Сутність | Створюється для | `on` | `off` |
|---|---|---|---|
| Зона: `<опис зони> (<група>)` | кожної зони кожної групи | Зона порушена / не в нормі | Норма |
| Канал: `Канал SIM 1` / `SIM 2` / `Wi-Fi` | кожного каналу зв'язку | **Проблема** — сайт повідомляє про помилку тесту, або останній тест старший за таймаут каналу | Норма |
| Вихід: `Выход PGM1`, `PGM2`, … | кожного виходу PGM | Вихід активний | Вихід неактивний |
| `Основное питание` (основне живлення) | панелі | **Проблема** — основне живлення відсутнє | Норма |
| `АКБ (резервное питание)` (резервне живлення) | панелі | **Низький заряд / несправність** — АКБ розряджений або несправний | **Норма** |

Атрибути: зони — `zone_num`, `group`, `zone_type`, `state_raw`; канали — `last_test`, `channel_name`, `minutes_since_last_test`; виходи — `output_num`, `output_name`; живлення та АКБ — `state_raw`, `description`.

#### Сенсори

| Сутність | Опис |
|---|---|
| `Последнее событие: тип` | Тип останньої події |
| `Последнее событие: описание` | Опис останньої події з номером і назвою групи на початку |
| `Последнее событие: время` | Час останньої події |
| `Последний тест <канал>` | Дата й час останнього тесту кожного каналу зв'язку (по одному сенсору на канал) |

Сенсори «останньої події» також мають атрибути `group`, `group_name`, `zone`, `codetype`, `descr`, `time`.

### Як визначаються стани

- **Стан охорони** береться із журналу подій панелі (постановка, зняття, постановка в режимі «Залишаюсь вдома», звіти). Інтеграція дивиться на події за сьогодні, а якщо їх мало — за останні 7 днів. Якщо в журналі немає нічого нового, зберігається останній відомий стан.
- **Основне та резервне живлення.** Сайт не надає даних про живлення напряму, тому інтеграція відстежує **події** (втрата / відновлення живлення, несправність / відновлення АКБ). За замовчуванням живлення та АКБ вважаються **нормальними**. Останній відомий стан зберігається локально й переживає перезапуски. Якщо Home Assistant пропустить подію «АКБ відновлено», АКБ назавжди залишилась би в стані несправності — щоб цього уникнути, АКБ скидається в норму, коли основне живлення в нормі, а остання несправність АКБ не новіша за останню подію живлення. Несправність АКБ, що надійшла *пізніше* за відновлення живлення, зберігається.
- **Канали зв'язку.** Окрім результату тесту, що повідомляє сайт, інтеграція перевіряє час останнього тесту. Якщо сайт доступний і показує «Норма», але останній тест старший за налаштований **таймаут каналу**, канал позначається як **проблема**. Це виявляє ситуації, коли сайт працює, але сервер виробника перестав отримувати дані від панелі.
- **Немає зв'язку із сайтом.** Усі сутності стають **недоступними**.

Тексти подій розпізнаються російською та англійською (англійські тексти використовуються на lun.ortus.io).

### Події для автоматизацій

Інтеграція генерує такі події на шині подій Home Assistant:

| Подія | Коли виникає | Дані |
|---|---|---|
| `orlan_arm_changed` | змінився стан охорони групи | `panel_id`, `group`, `group_name`, `old_state`, `new_state` |
| `orlan_zone_changed` | змінився стан зони | `panel_id`, `zone_num`, `zone_description`, `group`, `old_state`, `new_state` |
| `orlan_new_event` | у журналі з'явилась нова подія | `panel_id`, `time`, `codetype`, `descr`, `group`, `zone` |

> `orlan_new_event` може один раз спрацювати після перезапуску Home Assistant для останньої події журналу. Якщо це важливо, перевіряйте `time` в умовах автоматизації.

Сутності та події можна використовувати у власних автоматизаціях, сценаріях і на панелях керування, а також надсилати сповіщення на телефон, у месенджер або будь-який інший сервіс.

### Конфіденційність і зберігання даних

- Ваші облікові дані зберігаються у власній конфігурації Home Assistant.
- Стан охорони та стан живлення/АКБ зберігаються **локально** в папці `.storage` Home Assistant.
- Інтеграція взаємодіє **лише** з обраним вами сайтом (orlan.ua або lun.ortus.io).
- Жодні дані не передаються третім особам. Жодної телеметрії чи аналітики.

### Усунення несправностей

- **«Невірний email або пароль»** — перевірте, що з цими самими даними можна увійти на обраному сайті, і що обрано правильний сайт.
- **Усі сутності недоступні** — сайт недоступний або не вдалося поновити сесію. Перегляньте журнал Home Assistant.
- **Журнал налагодження** — додайте до `configuration.yaml` і перезапустіть:

```yaml
logger:
  logs:
    custom_components.orlan: debug
```

### Посилання та ключові слова

- [OIB SYSTEMS (P-SEC)](https://p-sec.eu/)
- https://oib.systems
- Сайти: [orlan.ua](https://orlan.ua), [lun.ortus.io](https://lun.ortus.io)

**Ключові слова:** OIB SYSTEMS, P-SEC, Orlan, Орлан, orlan.ua, Ortus, lun.ortus.io, Лунь, LanCom, Лунь-11 Mod3, Лунь-11 Mod4, Лунь-11 Mod5, Лунь-11 Mod6, Лунь-19, Лунь-23, Лунь-25, Лунь-25 Mod2, Лунь-27C, охоронна сигналізація, охоронна панель, сигналізація, охорона, безпека дому, розумний дім, автоматизація дому, Home Assistant, HACS, інтеграція Home Assistant, стан охорони, постановка на охорону, зняття з охорони, зони, вихід PGM, моніторинг АКБ, моніторинг живлення, канал зв'язку, GSM, SIM, Wi-Fi, журнал подій, охранная сигнализация, Україна.

**Хештеги:**

#HomeAssistant #HACS #ІнтеграціяHomeAssistant #РозумнийДім #АвтоматизаціяДому #ОхороннаСигналізація #ОхороннаПанель #Сигналізація #Охорона #БезпекаДому #Лунь #Лунь11 #Лунь19 #Лунь23 #Лунь25 #Лунь27C #Орлан #OrlanUA #Ortus #LanCom #OIBSystems #PSEC #PGM #МоніторингАКБ #Україна #IoT

### Ліцензія

MIT
