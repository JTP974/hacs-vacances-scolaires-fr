"""Capteurs : prochaines vacances et nombre de jours avant leur début."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .entity import VacancesEntity, local_iso


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ProchainesVacancesSensor(coordinator, entry),
            JoursAvantVacancesSensor(coordinator, entry),
        ]
    )


class ProchainesVacancesSensor(VacancesEntity, SensorEntity):
    _attr_translation_key = "prochaines_vacances"
    _attr_icon = "mdi:calendar-star"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "prochaines_vacances")

    @property
    def native_value(self) -> str | None:
        nxt = self.data.next_holiday
        return nxt.name if nxt else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        nxt = self.data.next_holiday
        days = None
        if nxt is not None:
            today = dt_util.as_local(dt_util.now()).date()
            days = (dt_util.as_local(nxt.start).date() - today).days
        return {
            "debut": local_iso(nxt.start) if nxt else None,
            "fin": local_iso(nxt.end) if nxt else None,
            "jours_restants": days,
            "calendrier_fige": self.data.pinned,
            "a_venir": [
                {"nom": h.name, "debut": local_iso(h.start), "fin": local_iso(h.end)}
                for h in self.data.upcoming
            ],
        }


class JoursAvantVacancesSensor(VacancesEntity, SensorEntity):
    _attr_translation_key = "jours_avant_vacances"
    _attr_icon = "mdi:calendar-clock"
    _attr_native_unit_of_measurement = "jours"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "jours_avant_vacances")

    @property
    def native_value(self) -> int | None:
        nxt = self.data.next_holiday
        if nxt is None:
            return None
        today = dt_util.as_local(dt_util.now()).date()
        return (dt_util.as_local(nxt.start).date() - today).days
