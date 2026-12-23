"""Capteur binaire : l'élève est-il en vacances ?"""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VacancesEntity, local_iso


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([InVacancesBinarySensor(entry.runtime_data, entry)])


class InVacancesBinarySensor(VacancesEntity, BinarySensorEntity):
    _attr_translation_key = "en_vacances"
    _attr_icon = "mdi:beach"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "en_vacances")

    @property
    def is_on(self) -> bool:
        return self.data.current is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        current = self.data.current
        if current is None:
            return {}
        return {
            "vacances": current.name,
            "debut": local_iso(current.start),
            "fin": local_iso(current.end),
        }
