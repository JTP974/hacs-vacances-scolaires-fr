"""Flux de configuration : choix de la zone scolaire."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import VacancesApiError, async_fetch_holidays
from .const import CONF_ZONE, DOMAIN, ZONES

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_ZONE, default="A"): SelectSelector(
            SelectSelectorConfig(
                options=[SelectOptionDict(value=z, label=f"Zone {z}") for z in ZONES],
                mode=SelectSelectorMode.DROPDOWN,
            )
        ),
    }
)


class VacancesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Une entrée par zone : on peut ajouter A, B et C séparément."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            zone = user_input[CONF_ZONE]
            await self.async_set_unique_id(zone)
            self._abort_if_unique_id_configured()

            try:
                await async_fetch_holidays(async_get_clientsession(self.hass), zone)
            except VacancesApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title=f"Zone {zone}", data={CONF_ZONE: zone})

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
