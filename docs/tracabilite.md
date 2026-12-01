# PadelBook – Traçabilité UC → ticket → branche → classes → tests

| UC | Ticket | Branche | Classes | Tests |
|---|---|---|---|---|
| UC3 – Réserver un créneau | #1 | `feature/UC3-reserver-creneau` | `ReservationController`, `ReservationService`, `CreneauRepository`, `ReservationRepository` (voir `diagrammes/classes-uc3.puml`) | unitaires : `tests/test_reservation_service_unit.py` · intégration : `tests/test_reserver_creneau.py` |
| UC4 – Payer la réservation en ligne | #2 | `feature/UC4-paiement-en-ligne` | à venir (It2) | à venir |
| UC2 – Consulter les disponibilités | #3 | `feature/UC2-consulter-disponibilites` | `creneau_controller`, `CreneauService.consulter_disponibilites`, `CreneauRepository.lister_libres` | unitaires : `tests/test_consulter_disponibilites_unit.py` · intégration : `tests/test_consulter_disponibilites.py` |
| UC5 – Annuler une réservation | #4 | `feature/UC5-annuler-reservation` | à venir (It3) | à venir |
| UC1 – S'inscrire / s'authentifier | #5 | `feature/UC1-authentification` | à venir (It3) | à venir |
| UC6 – Gérer les terrains et créneaux | #6 | `feature/UC6-gerer-terrains` | à venir (It3) | à venir |
| **Epic Parties ouvertes** | #10 | – | socle : `PartieRepository`, `JoueurRepository`, `PartieService`, `JoueurService`, `partie_controller` | socle : `tests/test_parties_socle.py` |
| UC9 – Gérer son niveau de jeu | #11 | `feature/UC9-niveau-jeu` | `JoueurService`, `JoueurRepository` | unitaires : `tests/test_niveau_joueur_unit.py` · intégration : `tests/test_niveau_joueur.py` |
| UC7 – Ouvrir une partie | #12 | `feature/UC7-ouvrir-partie` | `PartieService.ouvrir_partie` | en cours |
| Lister et filtrer les parties | #13 | `feature/parties-lister-filtrer` | `PartieService.lister_ouvertes`, `PartieRepository.lister_ouvertes` | unitaires : `tests/test_lister_parties_unit.py` · intégration : `tests/test_lister_parties.py` |
| UC8 – Rejoindre une partie | #14 | `feature/UC8-rejoindre-partie` | `PartieService.rejoindre`, `PartieRepository.prendre_place_si_libre` | unitaires : `tests/test_rejoindre_partie_unit.py` · intégration et concurrence : `tests/test_rejoindre_partie.py` |
| Règle des 6 heures + quitter | #15 | `feature/parties-regle-6h-quitter` | `PartieService.quitter`, `decider`, `annuler_parties_sans_decision`, `PartieRepository.liberer_place`, `maintenir_si_ouverte`, `annuler_si_ouverte`, `app/planificateur.py` | unitaires : `tests/test_regle_6h_quitter_unit.py` · intégration et concurrence : `tests/test_regle_6h_quitter.py` |
| Diagrammes + tests d'intégration | #17 | `feature/parties-conception-tests` | – | en cours |
| Partage du paiement en 4 | #16 | – (backlog, dépend de UC4) | à venir | à venir |
| Bug : réserver un créneau déjà passé | #20 | à créer par Idriss Rebah | `ReservationService` | à venir (Sprint 2) |

## Lien entre les tests de l'UC3 et la fiche UC

| Fiche UC3 | Test unitaire (service isolé) | Test d'intégration (HTTP → base) |
|---|---|---|
| Scénario nominal (étapes 3 à 6) | `test_nominal_cree_la_reservation` | `test_reserver_un_creneau_libre` (201) |
| A1 – créneau inexistant | `test_A1_creneau_inexistant` | `test_reserver_un_creneau_inexistant_renvoie_404` |
| A2 – créneau déjà réservé | `test_A2_creneau_deja_reserve` | `test_reserver_un_creneau_deja_pris_renvoie_409` |
| RG1 – risque technique (accès simultanés) | – | `test_reservations_simultanees_un_seul_gagnant` (1 succès, 9 conflits) |
