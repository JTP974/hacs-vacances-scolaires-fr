"""Constantes de l'intégration Vacances scolaires France."""

from datetime import timedelta

DOMAIN = "vacances_scolaires_fr"

CONF_ZONE = "zone"
ZONES = ("A", "B", "C")

# Jeu de données « Calendrier scolaire » (data.education.gouv.fr, Licence Ouverte).
API_URL = (
    "https://data.education.gouv.fr/api/explore/v2.1/catalog/datasets/"
    "fr-en-calendrier-scolaire/records"
)

# Champ de zone confirmé : « zones ». « zone » reste en repli.
ZONE_FIELDS = ("zones", "zone")

PAGE_SIZE = 100
API_TIMEOUT = 15  # secondes

# Intervalle de recalcul de l'état (vacances en cours / à venir).
UPDATE_INTERVAL = timedelta(minutes=15)
# Intervalle de re-téléchargement du calendrier depuis l'API.
FETCH_INTERVAL = timedelta(hours=12)

UPCOMING_COUNT = 5

# Historique : nombre de versions du calendrier conservées sur le disque.
MAX_SNAPSHOTS = 5
STORAGE_VERSION = 1
