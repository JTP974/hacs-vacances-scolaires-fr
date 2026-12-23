# Vacances scolaires France pour Home Assistant

Intégration personnalisée (HACS) qui récupère le calendrier scolaire officiel depuis l'API open data de l'Éducation nationale (data.education.gouv.fr) et expose, pour une zone donnée (A, B ou C), l'état des vacances dans Home Assistant.

## Installation

1. Dans HACS, ouvrez **Intégrations → menu ⋮ → Dépôts personnalisés**.
2. Ajoutez l'URL `https://github.com/JTP974/hacs-vacances-scolaires-fr`, catégorie **Intégration**.
3. Installez **Vacances scolaires France**, puis redémarrez Home Assistant.
4. **Paramètres → Appareils et services → Ajouter une intégration** → « Vacances scolaires France ».
5. Choisissez votre zone (A, B ou C). Pour suivre plusieurs zones, ajoutez l'intégration une fois par zone.

## Entités créées (par zone)

| Entité | Type | Description |
| --- | --- | --- |
| En vacances | `binary_sensor` | `on` pendant une période de vacances. Attributs : `vacances`, `debut`, `fin`. |
| Prochaines vacances | `sensor` | Nom de la prochaine période (ex. « Vacances de Noël »). Attributs : `debut`, `fin`, `jours_restants`, `a_venir` (5 prochaines périodes). |
| Jours avant les prochaines vacances | `sensor` | Nombre de jours calendaires avant le début de la prochaine période. |

Les entity_id dépendent de votre installation (par exemple `binary_sensor.vacances_scolaires_zone_a_en_vacances`). Vérifiez-les dans **Paramètres → Appareils et services**.

## Fonctionnement

- Le calendrier est téléchargé à la configuration puis rafraîchi toutes les 12 h.
- L'état (en vacances ou non, prochaine période, jours restants) est recalculé toutes les 15 min.
- Seules les périodes dont la description contient « vacances » sont conservées, pour la population « Élèves ».
- Les dates de l'API sont des instants ; une période commence à `debut` et se termine à `fin` (la rentrée).
- Si l'API est injoignable ou renvoie un calendrier vide, le dernier calendrier valide reste utilisé et un avertissement est écrit dans le journal.
- Le calendrier est sauvegardé sur le disque : les capteurs fonctionnent aussi après un redémarrage pendant une panne de l'API.

## Historique et restauration

- Les 5 dernières versions du calendrier de chaque zone sont conservées sur le disque, avec la date de téléchargement.
- **Restaurer le calendrier précédent** (bouton) : utilise l'avant-dernière version et suspend les mises à jour. Pratique si un nouveau calendrier est erroné.
- **Reprendre les mises à jour** (bouton) : lève la suspension et télécharge à nouveau le calendrier.
- L'attribut `calendrier_fige` de « Prochaines vacances » indique si la version précédente est imposée.
- Supprimer l'intégration supprime aussi son historique.

## Limites

- Zones A, B et C uniquement (la Corse n'est pas proposée).
- Dépend de la disponibilité de data.education.gouv.fr.

## Exemple d'utilisation

```yaml
automation:
  - alias: "Vacances : rappel la veille des vacances"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.vacances_scolaires_zone_a_jours_avant_les_prochaines_vacances
        below: 2
    conditions:
      - condition: numeric_state
        entity_id: sensor.vacances_scolaires_zone_a_jours_avant_les_prochaines_vacances
        above: 0
    actions:
      - action: notify.mobile_app_mon_telephone
        data:
          message: "Les vacances commencent bientôt : {{ states('sensor.vacances_scolaires_zone_a_prochaines_vacances') }}"
```

## Développement

Structure :

```
hacs.json
custom_components/vacances_scolaires_fr/
├── __init__.py        # setup / unload
├── api.py             # client de l'API et parsing
├── binary_sensor.py   # « En vacances »
├── config_flow.py     # choix de la zone
├── const.py
├── coordinator.py     # cache et calcul de l'état
├── entity.py          # base commune (appareil par zone)
├── manifest.json
├── sensor.py          # prochaines vacances, jours restants
├── strings.json
└── translations/fr.json
```

Licence des données : Licence Ouverte (Etalab), source data.education.gouv.fr.
