"""Coordinateur par zone scolaire : téléchargement, historique persistant et état."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Holiday, VacancesApiError, async_fetch_holidays
from .const import (
    CONF_ZONE,
    DOMAIN,
    FETCH_INTERVAL,
    MAX_SNAPSHOTS,
    STORAGE_VERSION,
    UPCOMING_COUNT,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class VacancesData:
    """État calculé à partir du calendrier à un instant donné."""

    current: Holiday | None
    next_holiday: Holiday | None
    upcoming: tuple[Holiday, ...]
    pinned: bool


def compute_state(holidays: list[Holiday], now: datetime, pinned: bool) -> VacancesData:
    current = next((h for h in holidays if h.start <= now < h.end), None)
    upcoming = tuple(h for h in holidays if h.start > now)
    return VacancesData(
        current=current,
        next_holiday=upcoming[0] if upcoming else None,
        upcoming=upcoming[:UPCOMING_COUNT],
        pinned=pinned,
    )


def _holiday_to_dict(holiday: Holiday) -> dict[str, str]:
    return {
        "name": holiday.name,
        "start": holiday.start.isoformat(),
        "end": holiday.end.isoformat(),
    }


def _holiday_from_dict(item: dict[str, Any]) -> Holiday:
    start = dt_util.parse_datetime(item["start"])
    end = dt_util.parse_datetime(item["end"])
    if start is None or end is None:
        raise ValueError("date invalide")
    return Holiday(name=item["name"], start=start, end=end)


class VacancesCoordinator(DataUpdateCoordinator[VacancesData]):
    """Télécharge le calendrier, garde les 5 dernières versions et recalcule l'état."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.zone: str = entry.data[CONF_ZONE]
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} zone {self.zone}",
            update_interval=UPDATE_INTERVAL,
        )
        self._store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._snapshots: list[dict[str, Any]] = []  # la plus récente en premier
        self._pinned = False  # True : la version précédente est imposée, sans mise à jour
        self._holidays: list[Holiday] = []
        self._last_fetch: datetime | None = None

    # ----- persistance -------------------------------------------------------

    async def async_load(self) -> None:
        """Recharge l'historique sauvegardé sur le disque."""
        stored = await self._store.async_load() or {}
        self._snapshots = [s for s in stored.get("snapshots", []) if isinstance(s, dict)]
        self._pinned = bool(stored.get("pinned", False))
        self._apply_selected_snapshot()

    async def _async_save(self) -> None:
        await self._store.async_save(
            {"snapshots": self._snapshots, "pinned": self._pinned}
        )

    def _apply_selected_snapshot(self) -> None:
        """Charge en mémoire la version utilisée : la plus récente, ou la précédente si épinglée."""
        if not self._snapshots:
            self._holidays, self._last_fetch = [], None
            return
        index = 1 if self._pinned and len(self._snapshots) > 1 else 0
        snapshot = self._snapshots[index]
        try:
            self._holidays = [_holiday_from_dict(h) for h in snapshot["holidays"]]
            self._last_fetch = dt_util.parse_datetime(snapshot["fetched_at"])
        except (KeyError, TypeError, ValueError):
            _LOGGER.warning("Historique illisible pour la zone %s, il est ignoré", self.zone)
            self._snapshots, self._holidays, self._last_fetch = [], [], None
            self._pinned = False

    # ----- actions (boutons) -------------------------------------------------

    async def async_restore_previous(self) -> None:
        """Impose la version précédente et suspend les mises à jour."""
        if len(self._snapshots) < 2:
            raise HomeAssistantError(
                "Aucune version précédente n'est disponible pour cette zone."
            )
        self._pinned = True
        self._apply_selected_snapshot()
        await self._async_save()
        await self.async_request_refresh()

    async def async_resume_updates(self) -> None:
        """Lève l'épinglage et force un nouveau téléchargement."""
        self._pinned = False
        self._apply_selected_snapshot()
        self._last_fetch = None
        await self._async_save()
        await self.async_request_refresh()

    # ----- mise à jour -------------------------------------------------------

    def _needs_fetch(self, now: datetime) -> bool:
        return (
            not self._holidays
            or self._last_fetch is None
            or now - self._last_fetch >= FETCH_INTERVAL
        )

    async def _async_refresh_calendar(self, now: datetime) -> None:
        try:
            holidays = await async_fetch_holidays(
                async_get_clientsession(self.hass), self.zone
            )
            if not holidays:
                raise VacancesApiError("l'API n'a renvoyé aucune période de vacances")
        except VacancesApiError as err:
            if not self._holidays:
                raise UpdateFailed(str(err)) from err
            _LOGGER.warning(
                "Mise à jour du calendrier zone %s impossible, cache conservé : %s",
                self.zone,
                err,
            )
            return

        self._holidays = holidays
        self._last_fetch = now
        serialized = [_holiday_to_dict(h) for h in holidays]
        head = self._snapshots[0].get("holidays") if self._snapshots else None
        if serialized != head:
            self._snapshots.insert(
                0, {"fetched_at": now.isoformat(), "holidays": serialized}
            )
            del self._snapshots[MAX_SNAPSHOTS:]
            await self._async_save()

    async def _async_update_data(self) -> VacancesData:
        now = dt_util.utcnow()
        if not self._pinned and self._needs_fetch(now):
            await self._async_refresh_calendar(now)
        if not self._holidays:
            raise UpdateFailed(f"Aucun calendrier disponible pour la zone {self.zone}")
        return compute_state(self._holidays, now, self._pinned)
