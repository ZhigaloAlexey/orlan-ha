"""Coordinator для интеграции OIB Orlan Security."""
from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ARM_HOME_KEYWORDS,
    ARM_KEYWORDS,
    ARM_STATE_ARMED,
    ARM_STATE_ARMED_HOME,
    ARM_STATE_DISARMED,
    ARM_STATE_UNKNOWN,
    BATTERY_OK_KEYWORDS,
    BATTERY_PROBLEM_KEYWORDS,
    BATTERY_STATE_OK,
    BATTERY_STATE_PROBLEM,
    CONF_CHANNEL_TIMEOUT,
    DEFAULT_CHANNEL_TIMEOUT,
    CONF_EMAIL,
    CONF_MAKE_REQUEST_STATE,
    CONF_PASSWORD,
    CONF_REQUEST_STATE_DELAY,
    CONF_SCAN_INTERVAL,
    CONF_SITE,
    DEFAULT_REQUEST_STATE_DELAY,
    DEFAULT_SCAN_INTERVAL,
    DISARM_KEYWORDS,
    DOMAIN,
    EVENT_ARM_CHANGED,
    EVENT_NEW_EVENT,
    EVENT_ZONE_CHANGED,
    IGNORE_CODE_TYPES,
    POWER_LOST_KEYWORDS,
    POWER_OK_KEYWORDS,
    POWER_STATE_LOST,
    POWER_STATE_OK,
    SITES,
    STORAGE_KEY,
    STORAGE_KEY_POWER,
    STORAGE_VERSION,
    USER_AGENT,
)

_LOGGER = logging.getLogger(__name__)


class OrlanApiClient:
    """Клиент для работы с API сайта Orlan."""

    def __init__(self, hass: HomeAssistant, config: dict) -> None:
        self._hass = hass
        # ВАЖНО: config[CONF_SITE] хранит ключ словаря ("orlan.ua"),
        # ищем URL в SITES, если не найден — используем как есть
        site_key = config[CONF_SITE]
        self._site = SITES.get(site_key, site_key).rstrip("/")
        self._email = config[CONF_EMAIL]
        self._password = config[CONF_PASSWORD]
        self._session: aiohttp.ClientSession | None = None

    def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={"user-agent": USER_AGENT},
            )
        return self._session

    async def async_close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
            self._session = None

    def _is_logged_in(self) -> bool:
        if self._session is None:
            return False
        cookies = self._session.cookie_jar.filter_cookies(self._site)
        return ".AspNet.ApplicationCookie" in {c for c in cookies}

    async def async_login(self) -> bool:
        """Логин: GET главной → antiforgery токен → POST логина → cookie сессии."""
        session = self._get_session()
        try:
            async with session.get(
                f"{self._site}/", timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                html = await resp.text()

            match = re.search(
                r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', html
            )
            if not match:
                _LOGGER.error("OIB Orlan: не нашёл __RequestVerificationToken в HTML")
                return False
            form_token = match.group(1)

            async with session.post(
                f"{self._site}/Account/LoginUser",
                data={
                    "__RequestVerificationToken": form_token,
                    "email": self._email,
                    "password": self._password,
                },
                headers={
                    "content-type": "application/x-www-form-urlencoded",
                    "origin": self._site,
                    "referer": f"{self._site}/",
                },
                timeout=aiohttp.ClientTimeout(total=15),
                allow_redirects=True,
            ) as resp:
                await resp.text()

            if not self._is_logged_in():
                _LOGGER.error("OIB Orlan: логин не прошёл (неверный email/пароль?)")
                return False

            _LOGGER.debug("OIB Orlan: логин успешен (%s)", self._site)
            return True

        except aiohttp.ClientError as err:
            _LOGGER.error("OIB Orlan: ошибка подключения при логине: %s", err)
            return False

    async def _ensure_logged_in(self) -> bool:
        if self._is_logged_in():
            return True
        _LOGGER.debug("OIB Orlan: сессия истекла, повторный логин...")
        return await self.async_login()

    async def _post_json(self, path: str, data: dict | None = None) -> Any:
        if not await self._ensure_logged_in():
            raise UpdateFailed("OIB Orlan: не удалось залогиниться")

        session = self._get_session()
        headers = {
            "accept": "application/json, text/javascript, */*; q=0.01",
            "x-requested-with": "XMLHttpRequest",
            "origin": self._site,
            "referer": f"{self._site}/Objects/Index",
        }
        if data is not None:
            headers["content-type"] = "application/x-www-form-urlencoded; charset=UTF-8"

        try:
            async with session.post(
                f"{self._site}{path}",
                data=data,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status in (401, 403):
                    _LOGGER.debug("OIB Orlan: %s вернул %s, перелогинюсь", path, resp.status)
                    self._session = None
                    if not await self.async_login():
                        raise UpdateFailed(f"OIB Orlan: не удалось перелогиниться после {resp.status}")
                    return await self._post_json(path, data)
                text = await resp.text()
                return json.loads(text)
        except aiohttp.ClientError as err:
            raise UpdateFailed(f"OIB Orlan: сетевая ошибка {path}: {err}") from err
        except json.JSONDecodeError as err:
            raise UpdateFailed(f"OIB Orlan: некорректный JSON от {path}: {err}") from err

    async def get_objects_data(self) -> list:
        return await self._post_json("/Objects/GetObjectsData") or []

    async def get_panel_zones(self, panel_id: str, group_num: int) -> list:
        return await self._post_json(
            "/Zones/GetPanelZones",
            data={"panelId": panel_id, "groupNum": str(group_num)},
        ) or []

    async def get_device_list(self, panel_id: str, group_num: int = 1) -> list:
        return await self._post_json(
            "/Device/GetPanelDeviceList",
            data={"panelId": panel_id, "groupNum": str(group_num)},
        ) or []

    async def get_device_outputs(self, panel_id: str) -> list:
        return await self._post_json(
            "/Device/GetDeviceOutputsList",
            data={"panelId": panel_id},
        ) or []

    async def get_panel_events(
        self, panel_id: str, start_date: str, end_date: str, timeoffset: int = -180
    ) -> list:
        payload = json.dumps({
            "panelId": panel_id,
            "startPeriod": start_date,
            "endPeriod": end_date,
            "groupId": None,
            "timeoffset": timeoffset,
        }, ensure_ascii=False)
        return await self._post_json(
            "/Events/GetPanelEvents",
            data={"data": payload},
        ) or []

    async def make_request_state(self, panel_id: str, group_id: int) -> Any:
        return await self._post_json(
            "/RemoteCommand/MakeRequestState",
            data={"panelId": panel_id, "groupId": str(group_id)},
        )


class OrlanCoordinator(DataUpdateCoordinator):
    """Центральный координатор: опрашивает API и обновляет все сущности."""

    def __init__(self, hass: HomeAssistant, config: dict, options: dict) -> None:
        self._config = config
        self._options = options
        self._client = OrlanApiClient(hass, config)

        scan_interval = options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

        # Постоянное хранилище статуса охраны
        self._store = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._stored_arm_states: dict[str, dict[str, str]] = {}

        # Постоянное хранилище питания и АКБ
        self._store_power = Store(hass, STORAGE_VERSION, STORAGE_KEY_POWER)
        # {panel_id: {"power": "ok"|"lost", "battery": "ok"|"problem"}}
        self._stored_power_states: dict[str, dict[str, str]] = {}

        self._prev_zones: dict = {}
        self._prev_arm: dict = {}
        self._prev_last_event: dict = {}

    async def async_setup(self) -> None:
        """Загружает сохранённые состояния из хранилища."""
        stored_arm = await self._store.async_load()
        if stored_arm:
            self._stored_arm_states = stored_arm
            _LOGGER.debug("OIB Orlan: загружен статус охраны: %s", stored_arm)

        stored_power = await self._store_power.async_load()
        if stored_power:
            self._stored_power_states = stored_power
            _LOGGER.debug("OIB Orlan: загружен статус питания: %s", stored_power)

    async def async_shutdown(self) -> None:
        await self._client.async_close()

    def get_options(self) -> dict:
        return self._options

    def update_options(self, options: dict) -> None:
        self._options = options
        self.update_interval = timedelta(
            seconds=options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )

    # ----------- Хранилище -----------

    async def _save_arm_states(self, panel_id: str, arm_states: dict[int, str]) -> None:
        if panel_id not in self._stored_arm_states:
            self._stored_arm_states[panel_id] = {}
        for group, state in arm_states.items():
            self._stored_arm_states[panel_id][str(group)] = state
        await self._store.async_save(self._stored_arm_states)

    def get_stored_arm_state(self, panel_id: str, group_num: int) -> str:
        return self._stored_arm_states.get(panel_id, {}).get(str(group_num), ARM_STATE_UNKNOWN)

    async def _save_power_states(
        self,
        panel_id: str,
        power: str,
        battery: str,
        power_time: str = "",
        battery_time: str = "",
    ) -> None:
        self._stored_power_states[panel_id] = {
            "power": power,
            "battery": battery,
            "power_time": power_time,
            "battery_time": battery_time,
        }
        await self._store_power.async_save(self._stored_power_states)

    def get_stored_power_times(self, panel_id: str) -> tuple[str, str]:
        """Время последних событий питания и АКБ (пусто, если не сохранено)."""
        stored = self._stored_power_states.get(panel_id, {})
        return stored.get("power_time", ""), stored.get("battery_time", "")

    def get_stored_power_state(self, panel_id: str) -> str:
        return self._stored_power_states.get(panel_id, {}).get("power", POWER_STATE_OK)

    def get_stored_battery_state(self, panel_id: str) -> str:
        return self._stored_power_states.get(panel_id, {}).get("battery", BATTERY_STATE_OK)

    # ----------- Определение статусов из событий -----------

    @staticmethod
    def _determine_arm_states_from_events(events: list) -> dict[int, str]:
        sorted_ev = sorted(events, key=lambda e: e.get("TimeEvent", ""), reverse=True)
        result: dict[int, str] = {}
        for ev in sorted_ev:
            group = ev.get("Group")
            if group is None or group in result:
                continue
            code_type = (ev.get("CodeType") or "").lower().strip()
            if code_type in IGNORE_CODE_TYPES:
                continue
            # Объединяем CodeType и EventDescr — проверяем оба поля для всех событий.
            # IGNORE_CODE_TYPES уже отфильтровал "Запрос состояния" и "Проблема опроса",
            # поэтому ложных срабатываний от чужих групп не будет.
            text_all = code_type + " " + (ev.get("EventDescr") or "").lower()
            if any(kw in text_all for kw in DISARM_KEYWORDS):
                result[group] = ARM_STATE_DISARMED
            elif any(kw in text_all for kw in ARM_HOME_KEYWORDS):
                result[group] = ARM_STATE_ARMED_HOME
            elif any(kw in text_all for kw in ARM_KEYWORDS):
                result[group] = ARM_STATE_ARMED
        return result

    @staticmethod
    def _determine_power_from_events(
        events: list,
        current_power: str,
        current_battery: str,
        current_power_time: str = "",
        current_battery_time: str = "",
    ) -> tuple[str, str, str, str]:
        """Определяет статус питания и АКБ.
        Возвращает (power, battery, power_time, battery_time).
        Если событий нет — остаются сохранённые значения (вместе со временем).

        Защита от пропущенного события "АКБ в норме":
        если основное питание в норме, а "проблема АКБ" НЕ новее последнего
        события питания (или времени проблемы нет), АКБ считается нормой.
        Если "проблема АКБ" пришла позже — это реальная неисправность, остаётся.
        Время событий хранится, поэтому правило работает и после перезагрузки HA,
        даже если нужных событий уже нет в окне опроса.
        """
        sorted_ev = sorted(events, key=lambda e: e.get("TimeEvent", ""), reverse=True)
        power = None
        battery = None
        power_time = ""
        battery_time = ""

        for ev in sorted_ev:
            text = (
                (ev.get("CodeType") or "") + " " + (ev.get("EventDescr") or "")
            ).lower()
            ev_time = ev.get("TimeEvent") or ""

            if power is None:
                if any(kw in text for kw in POWER_LOST_KEYWORDS):
                    power = POWER_STATE_LOST
                    power_time = ev_time
                elif any(kw in text for kw in POWER_OK_KEYWORDS):
                    power = POWER_STATE_OK
                    power_time = ev_time

            if battery is None:
                if any(kw in text for kw in BATTERY_PROBLEM_KEYWORDS):
                    battery = BATTERY_STATE_PROBLEM
                    battery_time = ev_time
                elif any(kw in text for kw in BATTERY_OK_KEYWORDS):
                    battery = BATTERY_STATE_OK
                    battery_time = ev_time

            if power is not None and battery is not None:
                break

        # Если событий не нашли — оставляем сохранённое состояние и его время
        new_power = power if power is not None else current_power
        new_battery = battery if battery is not None else current_battery
        new_power_time = power_time if power is not None else current_power_time
        new_battery_time = battery_time if battery is not None else current_battery_time

        # Питание в норме, а "проблема АКБ" не новее события питания -> АКБ в норме
        # (время "YYYY-MM-DD HH:MM:SS" сравнивается как строка)
        if (
            new_power == POWER_STATE_OK
            and new_battery == BATTERY_STATE_PROBLEM
            and new_battery_time <= new_power_time
        ):
            new_battery = BATTERY_STATE_OK

        return new_power, new_battery, new_power_time, new_battery_time

    # ----------- Основной цикл -----------

    async def _async_update_data(self) -> dict:
        use_request_state = self._options.get(CONF_MAKE_REQUEST_STATE, False)
        request_delay = self._options.get(CONF_REQUEST_STATE_DELAY, DEFAULT_REQUEST_STATE_DELAY)

        try:
            objects_raw = await self._client.get_objects_data()
            groups = _parse_groups(objects_raw)
            if not groups:
                raise UpdateFailed("OIB Orlan: GetObjectsData вернул пустой список")

            panel_id = next(iter(groups.values()))["panel_id"]

            if use_request_state:
                for g_num in groups:
                    try:
                        await self._client.make_request_state(panel_id, g_num)
                    except UpdateFailed:
                        pass
                _LOGGER.debug("OIB Orlan: MakeRequestState отправлен, ждём %s сек...", request_delay)
                await asyncio.sleep(request_delay)

            # Зоны по всем группам
            zones_results = {}
            for g_num in groups:
                try:
                    zones_results[g_num] = await self._client.get_panel_zones(panel_id, g_num)
                except UpdateFailed:
                    zones_results[g_num] = []

            device_raw = await self._client.get_device_list(panel_id)
            device_name, channels = _parse_device(device_raw)
            channel_timeout = self._options.get(CONF_CHANNEL_TIMEOUT, DEFAULT_CHANNEL_TIMEOUT)
            channels = _check_channel_timeout(channels, channel_timeout)
            outputs_raw = await self._client.get_device_outputs(panel_id)

            # События за сегодня
            today = datetime.now().strftime("%Y-%m-%d")
            events = await self._client.get_panel_events(
                panel_id, f"{today}T00:00:00", f"{today}T23:59:59"
            )

            # Если мало событий — берём за 7 дней для определения статусов
            events_for_states = events
            if len(events) < 3:
                week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
                events_for_states = await self._client.get_panel_events(
                    panel_id, f"{week_ago}T00:00:00", f"{today}T23:59:59"
                )

            # Статус охраны
            arm_from_events = self._determine_arm_states_from_events(events_for_states)
            final_arm: dict[int, str] = {}
            for g_num in groups:
                final_arm[g_num] = arm_from_events.get(
                    g_num, self.get_stored_arm_state(panel_id, g_num)
                )
            await self._save_arm_states(panel_id, final_arm)

            # Статус питания и АКБ из событий
            cur_power = self.get_stored_power_state(panel_id)
            cur_battery = self.get_stored_battery_state(panel_id)
            cur_power_time, cur_battery_time = self.get_stored_power_times(panel_id)
            (
                new_power,
                new_battery,
                new_power_time,
                new_battery_time,
            ) = self._determine_power_from_events(
                events_for_states,
                cur_power,
                cur_battery,
                cur_power_time,
                cur_battery_time,
            )
            await self._save_power_states(
                panel_id, new_power, new_battery, new_power_time, new_battery_time
            )

            zones_flat = _flatten_zones(zones_results)
            last_event = _get_last_event(events)

            data: dict = {
                "panel_id": panel_id,
                "device_name": device_name,
                "groups": groups,
                "arm_states": final_arm,
                "zones": zones_flat,
                "channels": channels,
                "outputs": outputs_raw,
                "events": events,
                "last_event": last_event,
                "power": new_power,
                "battery": new_battery,
            }

            self._fire_change_events(data)
            self._prev_zones = {k: v["state"] for k, v in zones_flat.items()}
            self._prev_arm = dict(final_arm)
            self._prev_last_event = last_event.copy() if last_event else {}

            return data

        except UpdateFailed:
            raise
        except Exception as err:
            raise UpdateFailed(f"OIB Orlan: неожиданная ошибка: {err}") from err

    def _fire_change_events(self, data: dict) -> None:
        panel_id = data["panel_id"]

        for zone_key, zone in data["zones"].items():
            prev_state = self._prev_zones.get(zone_key)
            if prev_state is not None and prev_state != zone["state"]:
                self.hass.bus.async_fire(
                    EVENT_ZONE_CHANGED,
                    {
                        "panel_id": panel_id,
                        "zone_num": zone["num"],
                        "zone_description": zone["description"],
                        "group": zone["group"],
                        "old_state": prev_state,
                        "new_state": zone["state"],
                    },
                )

        for group_num, arm_state in data["arm_states"].items():
            prev = self._prev_arm.get(group_num)
            if prev is not None and prev != arm_state:
                group_name = data["groups"].get(group_num, {}).get("name", str(group_num))
                self.hass.bus.async_fire(
                    EVENT_ARM_CHANGED,
                    {
                        "panel_id": panel_id,
                        "group": group_num,
                        "group_name": group_name,
                        "old_state": prev,
                        "new_state": arm_state,
                    },
                )

        last = data.get("last_event") or {}
        if last and last.get("time") != self._prev_last_event.get("time"):
            self.hass.bus.async_fire(
                EVENT_NEW_EVENT,
                {
                    "panel_id": panel_id,
                    "time": last.get("time"),
                    "codetype": last.get("codetype"),
                    "descr": last.get("descr"),
                    "group": last.get("group"),
                    "zone": last.get("zone"),
                },
            )


# ---------------------------------------------------------------------------
# Вспомогательные функции парсинга
# ---------------------------------------------------------------------------

def _parse_groups(objects_raw: list) -> dict[int, dict]:
    groups: dict[int, dict] = {}
    for obj in objects_raw:
        g = obj.get("Group")
        if g is not None:
            groups[g] = {
                "name": obj.get("Name", f"Группа {g}"),
                "panel_id": str(obj.get("PanelId", "")),
            }
        for child in obj.get("children", []):
            gc = child.get("Group")
            if gc is not None:
                groups[gc] = {
                    "name": child.get("Name", f"Группа {gc}"),
                    "panel_id": str(child.get("PanelId", "")),
                }
    return groups


def _parse_device(device_raw: list) -> tuple[str, list]:
    if not device_raw:
        return "Unknown", []
    dev = device_raw[0]
    name = dev.get("Name", "Unknown")
    channels = []
    for ch in dev.get("children", []):
        channels.append({
            "id": ch.get("Id"),
            "name": ch.get("Name", "?"),
            "last_test": ch.get("lastTest"),
            "is_error": ch.get("isZStatus", False),
        })
    return name, channels


def _check_channel_timeout(channels: list, timeout_minutes: int) -> list:
    """Проверяет время последнего теста каждого канала.
    Если с момента последнего теста прошло больше timeout_minutes —
    помечаем канал как проблемный (is_error=True), независимо от isZStatus.
    Формат lastTest от сайта: "DD.MM.YYYY HH:MM:SS"
    """
    from datetime import datetime as dt
    now = dt.now()
    result = []
    for ch in channels:
        ch_copy = dict(ch)
        last_test_str = ch.get("last_test")
        if last_test_str:
            try:
                last_test_dt = dt.strptime(last_test_str, "%d.%m.%Y %H:%M:%S")
                elapsed_minutes = (now - last_test_dt).total_seconds() / 60
                if elapsed_minutes > timeout_minutes:
                    ch_copy["is_error"] = True
                    ch_copy["timeout_elapsed_min"] = round(elapsed_minutes)
                else:
                    ch_copy["timeout_elapsed_min"] = round(elapsed_minutes)
            except ValueError:
                pass  # не удалось распарсить дату — оставляем как есть
        result.append(ch_copy)
    return result


def _flatten_zones(zones_by_group: dict[int, list]) -> dict[tuple, dict]:
    result: dict[tuple, dict] = {}
    for group_num, zones in zones_by_group.items():
        for z in zones:
            num = z.get("Num")
            if num is not None:
                result[(group_num, num)] = {
                    "num": num,
                    "group": group_num,
                    "description": z.get("ZoneDescription", f"Зона {num}"),
                    "state": z.get("State", 1),
                    "zone_type": z.get("ZoneType", ""),
                    "patrol": z.get("Patrol"),
                    "alarm_button": z.get("AlarmButton"),
                }
    return result


def _get_last_event(events: list) -> dict:
    if not events:
        return {}
    ev = sorted(events, key=lambda e: e.get("TimeEvent", ""), reverse=True)[0]
    return {
        "time": ev.get("TimeEvent"),
        "codetype": ev.get("CodeType"),
        "descr": ev.get("EventDescr"),
        "group": ev.get("Group"),
        "zone": ev.get("Zone"),
    }