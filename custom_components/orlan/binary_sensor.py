"""Платформа binary_sensor для интеграции OIB Orlan Security."""
from __future__ import annotations

import logging

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import BATTERY_STATE_OK, DOMAIN, POWER_STATE_OK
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

    entities: list[BinarySensorEntity] = []

    # Зоны
    for zone_key in data["zones"]:
        entities.append(OrlanZoneSensor(coordinator, entry, zone_key, panel_id, device_name))

    # Каналы связи
    for ch in data["channels"]:
        entities.append(OrlanChannelSensor(coordinator, entry, ch, panel_id, device_name))

    # Выходы PGM
    for out in data["outputs"]:
        entities.append(OrlanOutputSensor(coordinator, entry, out, panel_id, device_name))

    # Питание и АКБ — по одному на панель
    entities.append(OrlanPowerSensor(coordinator, entry, panel_id, device_name))
    entities.append(OrlanBatterySensor(coordinator, entry, panel_id, device_name))

    async_add_entities(entities)


def _device_info(panel_id: str, device_name: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, panel_id)},
        name=device_name,
        manufacturer="P-SEC",
        model=device_name,
    )


# ---------------------------------------------------------------------------
# Зона
# ---------------------------------------------------------------------------

class OrlanZoneSensor(CoordinatorEntity[OrlanCoordinator], BinarySensorEntity):
    """Binary sensor зоны. on = нарушена, off = норма."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.SAFETY

    def __init__(self, coordinator, entry, zone_key, panel_id, device_name):
        super().__init__(coordinator)
        self._zone_key = zone_key
        group_num, zone_num = zone_key
        self._attr_unique_id = f"orlan_{panel_id}_zone_{zone_num}_group_{group_num}"
        self._attr_device_info = _device_info(panel_id, device_name)
        self._update_name()

    def _get_zone(self):
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("zones", {}).get(self._zone_key)

    def _update_name(self):
        zone = self._get_zone()
        if zone:
            groups = (self.coordinator.data or {}).get("groups", {})
            group_name = groups.get(zone["group"], {}).get("name", f"Гр.{zone['group']}")
            self._attr_name = f"{zone['description']} ({group_name})"
        else:
            g, z = self._zone_key
            self._attr_name = f"Зона {z} (Гр.{g})"

    @property
    def is_on(self):
        zone = self._get_zone()
        return None if zone is None else zone["state"] != 1

    @property
    def extra_state_attributes(self):
        zone = self._get_zone()
        if not zone:
            return {}
        return {
            "zone_num": zone["num"],
            "group": zone["group"],
            "zone_type": zone["zone_type"],
            "state_raw": zone["state"],
        }

    @property
    def available(self):
        return self.coordinator.last_update_success and self._get_zone() is not None

    def _handle_coordinator_update(self):
        self._update_name()
        super()._handle_coordinator_update()


# ---------------------------------------------------------------------------
# Канал связи (SIM / Wi-Fi)
# ---------------------------------------------------------------------------

class OrlanChannelSensor(CoordinatorEntity[OrlanCoordinator], BinarySensorEntity):
    """Binary sensor канала связи. on = ошибка теста, off = OK."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, entry, channel, panel_id, device_name):
        super().__init__(coordinator)
        self._channel_id = channel["id"]
        safe = str(channel["name"]).replace(" ", "_").lower()
        self._attr_unique_id = f"orlan_{panel_id}_channel_{safe}"
        self._attr_name = f"Канал {channel['name']}"
        self._attr_device_info = _device_info(panel_id, device_name)

    def _get_channel(self):
        if not self.coordinator.data:
            return None
        for ch in self.coordinator.data.get("channels", []):
            if ch["id"] == self._channel_id:
                return ch
        return None

    @property
    def is_on(self):
        ch = self._get_channel()
        return None if ch is None else bool(ch.get("is_error", False))

    @property
    def extra_state_attributes(self):
        ch = self._get_channel()
        if not ch:
            return {}
        attrs = {
            "last_test": ch.get("last_test"),
            "channel_name": ch.get("name"),
        }
        elapsed = ch.get("timeout_elapsed_min")
        if elapsed is not None:
            attrs["minutes_since_last_test"] = elapsed
        return attrs

    @property
    def available(self):
        return self.coordinator.last_update_success and self._get_channel() is not None


# ---------------------------------------------------------------------------
# Выход PGM
# ---------------------------------------------------------------------------

class OrlanOutputSensor(CoordinatorEntity[OrlanCoordinator], BinarySensorEntity):
    """Binary sensor выхода PGM. on = активен, off = неактивен."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.POWER

    def __init__(self, coordinator, entry, output, panel_id, device_name):
        super().__init__(coordinator)
        self._output_num = output["OutputNum"]
        self._attr_unique_id = f"orlan_{panel_id}_output_{self._output_num}"
        self._attr_name = f"Выход {output.get('OutputName', self._output_num)}"
        self._attr_device_info = _device_info(panel_id, device_name)

    def _get_output(self):
        if not self.coordinator.data:
            return None
        for out in self.coordinator.data.get("outputs", []):
            if out.get("OutputNum") == self._output_num:
                return out
        return None

    @property
    def is_on(self):
        out = self._get_output()
        return None if out is None else bool(out.get("State", False))

    @property
    def extra_state_attributes(self):
        out = self._get_output()
        return {"output_num": self._output_num, "output_name": out.get("OutputName")} if out else {}

    @property
    def available(self):
        return self.coordinator.last_update_success and self._get_output() is not None


# ---------------------------------------------------------------------------
# Основное питание
# ---------------------------------------------------------------------------

class OrlanPowerSensor(CoordinatorEntity[OrlanCoordinator], BinarySensorEntity):
    """Binary sensor основного питания.
    off = питание в норме (is_on=False — всё хорошо).
    on  = питание отсутствует (проблема).
    device_class POWER отображает: on=Включено/off=Выключено,
    поэтому используем PROBLEM для правильного отображения состояния.
    """

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, entry, panel_id, device_name):
        super().__init__(coordinator)
        self._panel_id = panel_id
        self._attr_unique_id = f"orlan_{panel_id}_power"
        self._attr_name = "Основное питание"
        self._attr_device_info = _device_info(panel_id, device_name)

    @property
    def is_on(self) -> bool | None:
        """True = проблема (питание отсутствует), False = норма."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("power", POWER_STATE_OK) != POWER_STATE_OK

    @property
    def extra_state_attributes(self):
        if not self.coordinator.data:
            return {}
        raw = self.coordinator.data.get("power", POWER_STATE_OK)
        return {
            "state_raw": raw,
            "description": "Норма" if raw == POWER_STATE_OK else "Отсутствует",
        }

    @property
    def available(self):
        return self.coordinator.last_update_success


# ---------------------------------------------------------------------------
# АКБ (резервное питание)
# ---------------------------------------------------------------------------

class OrlanBatterySensor(CoordinatorEntity[OrlanCoordinator], BinarySensorEntity):
    """Binary sensor АКБ.
    off = АКБ в норме.
    on  = АКБ разряжен / проблема.
    """

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.BATTERY

    def __init__(self, coordinator, entry, panel_id, device_name):
        super().__init__(coordinator)
        self._panel_id = panel_id
        self._attr_unique_id = f"orlan_{panel_id}_battery"
        self._attr_name = "АКБ (резервное питание)"
        self._attr_device_info = _device_info(panel_id, device_name)

    @property
    def is_on(self) -> bool | None:
        """True = проблема АКБ, False = норма."""
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get("battery", BATTERY_STATE_OK) != BATTERY_STATE_OK

    @property
    def extra_state_attributes(self):
        if not self.coordinator.data:
            return {}
        raw = self.coordinator.data.get("battery", BATTERY_STATE_OK)
        return {
            "state_raw": raw,
            "description": "Норма" if raw == BATTERY_STATE_OK else "Разряжен / ниже нормы",
        }

    @property
    def available(self):
        return self.coordinator.last_update_success
