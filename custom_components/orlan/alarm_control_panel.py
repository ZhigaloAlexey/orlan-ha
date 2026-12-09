"""Платформа alarm_control_panel для интеграции Orlan Security."""
from __future__ import annotations

import logging

from homeassistant.components.alarm_control_panel import (
    AlarmControlPanelEntity,
    AlarmControlPanelEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ARM_STATE_ARMED, ARM_STATE_ARMED_HOME, ARM_STATE_DISARMED, ARM_STATE_UNKNOWN, DOMAIN
from .coordinator import OrlanCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Создаёт сущности alarm_control_panel — по одной на каждую группу."""
    coordinator: OrlanCoordinator = hass.data[DOMAIN][entry.entry_id]
    data = coordinator.data

    entities = []
    for group_num, group_info in data["groups"].items():
        entities.append(
            OrlanAlarmPanel(
                coordinator=coordinator,
                entry=entry,
                group_num=group_num,
                group_name=group_info["name"],
                panel_id=data["panel_id"],
                device_name=data["device_name"],
            )
        )

    async_add_entities(entities)


class OrlanAlarmPanel(CoordinatorEntity[OrlanCoordinator], AlarmControlPanelEntity):
    """Сущность охранной панели для одной группы."""

    _attr_has_entity_name = True
    # Только просмотр статуса — управление через мобильное приложение
    _attr_supported_features = AlarmControlPanelEntityFeature(0)
    _attr_code_arm_required = False

    def __init__(
        self,
        coordinator: OrlanCoordinator,
        entry: ConfigEntry,
        group_num: int,
        group_name: str,
        panel_id: str,
        device_name: str,
    ) -> None:
        super().__init__(coordinator)
        self._group_num = group_num
        self._group_name = group_name
        self._panel_id = panel_id
        self._device_name = device_name

        self._attr_unique_id = f"orlan_{panel_id}_group_{group_num}_alarm"
        self._attr_name = group_name

        # Все группы одной панели относятся к одному устройству
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, panel_id)},
            name=device_name,
            manufacturer="P-SEC",
            model=device_name,
        )

    @property
    def state(self) -> str:
        """Возвращает текущий статус охраны для этой группы."""
        if not self.coordinator.data:
            return ARM_STATE_UNKNOWN
        arm = self.coordinator.data.get("arm_states", {})
        raw = arm.get(self._group_num, ARM_STATE_UNKNOWN)
        return raw

    @property
    def extra_state_attributes(self) -> dict:
        """Дополнительные атрибуты сущности."""
        state = self.state
        state_labels = {
            ARM_STATE_ARMED: "Под охраной (не дома)",
            ARM_STATE_ARMED_HOME: "Под охраной (дома)",
            ARM_STATE_DISARMED: "Снят с охраны",
            ARM_STATE_UNKNOWN: "Неизвестно",
        }
        return {
            "group_num": self._group_num,
            "panel_id": self._panel_id,
            "state_label": state_labels.get(state, state),
        }

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success

    def _handle_coordinator_update(self) -> None:
        """Обновление при новых данных от coordinator."""
        # Проверяем, не появилась ли новая группа (динамически)
        if self.coordinator.data:
            groups = self.coordinator.data.get("groups", {})
            if self._group_num in groups:
                new_name = groups[self._group_num]["name"]
                if new_name != self._group_name:
                    self._group_name = new_name
                    self._attr_name = new_name
        super()._handle_coordinator_update()
