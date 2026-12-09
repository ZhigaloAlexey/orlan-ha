"""Config flow для интеграции OIB Orlan Security."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_CHANNEL_TIMEOUT,
    CONF_EMAIL,
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_SITE,
    DEFAULT_CHANNEL_TIMEOUT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SITE,
    DOMAIN,
    SITES,
)


def _setup_schema(defaults: dict = {}) -> vol.Schema:
    return vol.Schema({
        vol.Required(
            CONF_SITE,
            default=defaults.get(CONF_SITE, DEFAULT_SITE),
        ): SelectSelector(SelectSelectorConfig(
            options=list(SITES.keys()),
            mode=SelectSelectorMode.DROPDOWN,
        )),
        vol.Required(
            CONF_EMAIL,
            default=defaults.get(CONF_EMAIL, ""),
        ): TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL)),
        vol.Required(
            CONF_PASSWORD,
            default=defaults.get(CONF_PASSWORD, ""),
        ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        vol.Optional(
            CONF_SCAN_INTERVAL,
            default=defaults.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        ): NumberSelector(NumberSelectorConfig(
            min=10, max=3600, step=1, mode=NumberSelectorMode.BOX,
        )),
        vol.Optional(
            CONF_CHANNEL_TIMEOUT,
            default=defaults.get(CONF_CHANNEL_TIMEOUT, DEFAULT_CHANNEL_TIMEOUT),
        ): NumberSelector(NumberSelectorConfig(
            min=1, max=60, step=1, mode=NumberSelectorMode.BOX,
        )),
    })


def _options_schema(current: dict) -> vol.Schema:
    return vol.Schema({
        vol.Optional(
            CONF_SCAN_INTERVAL,
            default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        ): NumberSelector(NumberSelectorConfig(
            min=10, max=3600, step=1, mode=NumberSelectorMode.BOX,
        )),
        vol.Optional(
            CONF_CHANNEL_TIMEOUT,
            default=current.get(CONF_CHANNEL_TIMEOUT, DEFAULT_CHANNEL_TIMEOUT),
        ): NumberSelector(NumberSelectorConfig(
            min=1, max=60, step=1, mode=NumberSelectorMode.BOX,
        )),
    })


class OrlanConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Форма первоначальной настройки."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            # NumberSelector возвращает float — конвертируем в int
            if CONF_SCAN_INTERVAL in user_input:
                user_input[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
            if CONF_CHANNEL_TIMEOUT in user_input:
                user_input[CONF_CHANNEL_TIMEOUT] = int(user_input[CONF_CHANNEL_TIMEOUT])

            await self.async_set_unique_id(
                f"{user_input[CONF_SITE]}_{user_input[CONF_EMAIL]}"
            )
            self._abort_if_unique_id_configured()

            from .coordinator import OrlanApiClient
            client = OrlanApiClient(self.hass, user_input)
            try:
                ok = await client.async_login()
                if not ok:
                    errors["base"] = "invalid_auth"
            except Exception:
                errors["base"] = "cannot_connect"
            finally:
                await client.async_close()

            if not errors:
                return self.async_create_entry(
                    title=f"Orlan ({user_input[CONF_EMAIL]})",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_setup_schema(user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OrlanOptionsFlow(config_entry)


class OrlanOptionsFlow(config_entries.OptionsFlow):
    """Форма изменения настроек."""

    def __init__(self, config_entry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict | None = None) -> FlowResult:
        if user_input is not None:
            if CONF_SCAN_INTERVAL in user_input:
                user_input[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
            if CONF_CHANNEL_TIMEOUT in user_input:
                user_input[CONF_CHANNEL_TIMEOUT] = int(user_input[CONF_CHANNEL_TIMEOUT])
            return self.async_create_entry(title="", data=user_input)

        current = {**self._config_entry.data, **self._config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(current),
        )
