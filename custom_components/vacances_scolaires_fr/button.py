"""Boutons : restaurer le calendrier précédent ou reprendre les mises à jour."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import VacancesEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            RestaurerPrecedentButton(coordinator, entry),
            ReprendreMisesAJourButton(coordinator, entry),
        ]
    )


class RestaurerPrecedentButton(VacancesEntity, ButtonEntity):
    _attr_translation_key = "restaurer_precedent"
    _attr_icon = "mdi:history"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "restaurer_precedent")

    async def async_press(self) -> None:
        await self.coordinator.async_restore_previous()


class ReprendreMisesAJourButton(VacancesEntity, ButtonEntity):
    _attr_translation_key = "reprendre_mises_a_jour"
    _attr_icon = "mdi:refresh"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "reprendre_mises_a_jour")

    async def async_press(self) -> None:
        await self.coordinator.async_resume_updates()
