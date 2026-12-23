"""Client de l'API calendrier scolaire (data.education.gouv.fr)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, time
from typing import Any

import aiohttp
from homeassistant.util import dt as dt_util

from .const import API_TIMEOUT, API_URL, PAGE_SIZE, ZONE_FIELDS


class VacancesApiError(Exception):
    """L'API n'a pas pu être interrogée ou a renvoyé des données inexploitables."""


class _UnknownFieldError(Exception):
    """L'API a refusé la requête (champ inconnu, probablement)."""


@dataclass(frozen=True)
class Holiday:
    """Une période de vacances."""

    name: str
    start: datetime
    end: datetime


def _parse_datetime(value: str | None) -> datetime | None:
    """Convertit une date ou une date-heure ISO en datetime aware."""
    if not value:
        return None
    if (parsed := dt_util.parse_datetime(value)) is not None:
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
        return parsed
    if (day := dt_util.parse_date(value)) is not None:
        return datetime.combine(day, time.min, tzinfo=dt_util.get_default_time_zone())
    return None


async def _get_page(
    session: aiohttp.ClientSession, where: str, offset: int
) -> dict[str, Any]:
    params = {
        "where": where,
        "order_by": "start_date",
        "limit": PAGE_SIZE,
        "offset": offset,
    }
    try:
        async with asyncio.timeout(API_TIMEOUT):
            async with session.get(API_URL, params=params) as resp:
                if resp.status == 400:
                    raise _UnknownFieldError(where)
                resp.raise_for_status()
                return await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise VacancesApiError(f"Requête vers l'API échouée : {err}") from err


async def _fetch_all(session: aiohttp.ClientSession, where: str) -> list[dict[str, Any]]:
    """Récupère toutes les pages d'un filtre."""
    records: list[dict[str, Any]] = []
    offset = 0
    while True:
        payload = await _get_page(session, where, offset)
        page = payload.get("results", [])
        records.extend(page)
        offset += len(page)
        if not page or offset >= payload.get("total_count", 0):
            return records


async def async_fetch_holidays(session: aiohttp.ClientSession, zone: str) -> list[Holiday]:
    """Retourne les périodes de vacances d'une zone (A, B ou C), triées par date."""
    raw: list[dict[str, Any]] | None = None
    for field in ZONE_FIELDS:
        try:
            raw = await _fetch_all(session, f'{field}="Zone {zone}"')
            break
        except _UnknownFieldError:
            continue
    if raw is None:
        raise VacancesApiError("Aucun champ de zone reconnu par l'API")

    holidays: dict[tuple[datetime, datetime], Holiday] = {}
    for record in raw:
        name = (record.get("description") or "").strip()
        if "vacances" not in name.lower():
            # Exclut « Début des cours », « Rentrée », « Pont », etc.
            continue
        # La population vaut « Élèves », « - » (vacances communes) ou « Enseignants » :
        # on exclut seulement les enseignants pour éviter les doublons.
        population = (record.get("population") or "").lower()
        if "enseign" in population:
            continue
        start = _parse_datetime(record.get("start_date"))
        end = _parse_datetime(record.get("end_date"))
        if start is None or end is None or end <= start:
            continue
        holidays.setdefault((start, end), Holiday(name=name, start=start, end=end))

    return sorted(holidays.values(), key=lambda h: h.start)
