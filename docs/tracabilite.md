# PadelBook – Traçabilité UC → ticket → branche → classes → tests

| UC | Ticket | Branche | Classes | Tests |
|---|---|---|---|---|
| UC3 – Réserver un créneau | #1 | `feature/UC3-reserver-creneau` | `ReservationController`, `ReservationService`, `CreneauRepository`, `ReservationRepository` (voir `diagrammes/classes-uc3.puml`) | unitaires : `tests/test_reservation_service_unit.py` · intégration : `tests/test_reserver_creneau.py` |
| UC4 – Payer la réservation en ligne | #2 | `feature/UC4-paiement-en-ligne` | à venir (It2) | à venir |
| UC2 – Consulter les disponibilités | #3 | `feature/UC2-consulter-disponibilites` | à venir (It2) | à venir |
| UC5 – Annuler une réservation | #4 | `feature/UC5-annuler-reservation` | à venir (It3) | à venir |
| UC1 – S'inscrire / s'authentifier | #5 | `feature/UC1-authentification` | à venir (It3) | à venir |
| UC6 – Gérer les terrains et créneaux | #6 | `feature/UC6-gerer-terrains` | à venir (It3) | à venir |

## Lien entre les tests de l'UC3 et la fiche UC

| Fiche UC3 | Test unitaire (service isolé) | Test d'intégration (HTTP → base) |
|---|---|---|
| Scénario nominal (étapes 3 à 6) | `test_nominal_cree_la_reservation` | `test_reserver_un_creneau_libre` (201) |
| A1 – créneau inexistant | `test_A1_creneau_inexistant` | `test_reserver_un_creneau_inexistant_renvoie_404` |
| A2 – créneau déjà réservé | `test_A2_creneau_deja_reserve` | `test_reserver_un_creneau_deja_pris_renvoie_409` |
| RG1 – risque technique (accès simultanés) | – | `test_reservations_simultanees_un_seul_gagnant` (1 succès, 9 conflits) |
