"""Интеграция Orlan Security для Home Assistant."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_SCAN_INTERVAL, DOMAIN, PLATFORMS
from .coordinator import OrlanCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Вызывается при добавлении интеграции или запуске HA."""
    coordinator = OrlanCoordinator(
        hass,
        config=dict(entry.data),
        options=dict(entry.options),
    )

    # Загружаем сохранённый статус охраны из хранилища
    await coordinator.async_setup()

    # Первый опрос — если не удастся, HA покажет ошибку и не будет добавлять сущности
    await coordinator.async_config_entry_first_refresh()

    # Сохраняем coordinator в hass.data для доступа из платформ
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    # Регистрируем платформы (alarm_control_panel, binary_sensor, sensor)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Слушаем изменения настроек (OptionsFlow)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Вызывается при удалении интеграции."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator: OrlanCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Вызывается при изменении настроек через OptionsFlow — перезагружает интеграцию."""
    coordinator: OrlanCoordinator = hass.data[DOMAIN][entry.entry_id]
    coordinator.update_options(dict(entry.options))
    await coordinator.async_request_refresh()
    _LOGGER.debug("Orlan: настройки обновлены: %s", entry.options)
