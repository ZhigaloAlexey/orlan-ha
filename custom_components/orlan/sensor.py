"""Платформа sensor для интеграции OIB Orlan Security."""
from __future__ import annotations

import logging

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import OrlanCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: OrlanCoordinator = hass.data[DOMAIN][entry.entry_id]
    data = coordinator.data
    panel_id = data["panel_id"]
    device_name = data["device_name"]

    entities: list[SensorEntity] = []

    # Последнее событие: тип, описание (с группой), время
    for field, name in [
        ("codetype", "Последнее событие: тип"),
        ("descr_with_group", "Последнее событие: описание"),
        ("time", "Последнее событие: время"),
    ]:
        entities.append(
            OrlanLastEventSensor(coordinator, entry, field, name, panel_id, device_name)
        )

    # Дата последнего теста для каждого канала (динамически)
    for ch in data["channels"]:
        entities.append(
            OrlanChannelTestSensor(coordinator, entry, ch, panel_id, device_name)
        )

    async_add_entities(entities)


def _device_info(panel_id: str, device_name: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, panel_id)},
        name=device_name,
        manufacturer="P-SEC",
        model=device_name,
    )


class OrlanLastEventSensor(CoordinatorEntity[OrlanCoordinator], SensorEntity):
    """Sensor для одного поля последнего события."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, field, name, panel_id, device_name):
        super().__init__(coordinator)
        self._field = field
        self._panel_id = panel_id
        self._attr_unique_id = f"orlan_{panel_id}_last_event_{field}"
        self._attr_name = name
        self._attr_device_info = _device_info(panel_id, device_name)

    def _get_last(self) -> dict:
        if not self.coordinator.data:
            return {}
        return self.coordinator.data.get("last_event") or {}

    @property
    def native_value(self) -> str | None:
        last = self._get_last()
        if not last:
            return None

        if self._field == "descr_with_group":
            # Добавляем номер и название группы к описанию события
            descr = last.get("descr") or ""
            group_num = last.get("group")
            if group_num is not None and self.coordinator.data:
                groups = self.coordinator.data.get("groups", {})
                group_name = groups.get(group_num, {}).get("name", "")
                if group_name:
                    return f"[Гр.{group_num} {group_name}] {descr}"
                return f"[Гр.{group_num}] {descr}"
            return descr

        return last.get(self._field)

    @property
    def extra_state_attributes(self) -> dict:
        last = self._get_last()
        if not last:
            return {}
        group_num = last.get("group")
        group_name = ""
        if group_num is not None and self.coordinator.data:
            group_name = self.coordinator.data.get("groups", {}).get(group_num, {}).get("name", "")
        return {
            "group": group_num,
            "group_name": group_name,
            "zone": last.get("zone"),
            "codetype": last.get("codetype"),
            "descr": last.get("descr"),
            "time": last.get("time"),
        }

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success


class OrlanChannelTestSensor(CoordinatorEntity[OrlanCoordinator], SensorEntity):
    """Sensor с датой последнего теста канала связи."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, channel, panel_id, device_name):
        super().__init__(coordinator)
        self._channel_id = channel["id"]
        safe = str(channel["name"]).replace(" ", "_").lower()
        self._attr_unique_id = f"orlan_{panel_id}_channel_{safe}_last_test"
        self._attr_name = f"Последний тест {channel['name']}"
        self._attr_device_info = _device_info(panel_id, device_name)

    def _get_channel(self) -> dict | None:
        if not self.coordinator.data:
            return None
        for ch in self.coordinator.data.get("channels", []):
            if ch["id"] == self._channel_id:
                return ch
        return None

    @property
    def native_value(self) -> str | None:
        ch = self._get_channel()
        return ch.get("last_test") if ch else None

    @property
    def extra_state_attributes(self) -> dict:
        ch = self._get_channel()
        return {"channel_name": ch.get("name"), "is_error": ch.get("is_error")} if ch else {}

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self._get_channel() is not None
