"""Classe de base commune aux entités de l'intégration."""

from __future__ import annotations

from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import VacancesCoordinator, VacancesData


def local_iso(value: datetime) -> str:
    return dt_util.as_local(value).isoformat()


class VacancesEntity(CoordinatorEntity[VacancesCoordinator]):
    """Une entité par zone, rattachée à un appareil « Vacances scolaires zone X »."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: VacancesCoordinator, entry: ConfigEntry, key: str
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Vacances scolaires zone {coordinator.zone}",
            manufacturer="Ministère de l'Éducation nationale",
            model="Calendrier scolaire (data.education.gouv.fr)",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def data(self) -> VacancesData:
        return self.coordinator.data
