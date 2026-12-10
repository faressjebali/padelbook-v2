# PadelBook – Traçabilité UC → ticket → branche → classes → tests

| UC | Ticket | Branche | Classes | Tests |
|---|---|---|---|---|
| UC3 – Réserver un créneau | #1 | `feature/UC3-reserver-creneau` | `ReservationController`, `ReservationService`, `CreneauRepository`, `ReservationRepository` (voir `diagrammes/classes-uc3.puml`) | unitaires : `tests/test_reservation_service_unit.py` · intégration : `tests/test_reserver_creneau.py` |
| UC4 – Payer la réservation en ligne | #2 | `feature/UC4-paiement-en-ligne` | `paiement_controller`, `PaiementService`, `PasserellePaiement` / `PasserelleSimulee`, `PaiementRepository`, `ReservationRepository.changer_statut_si` (fiche : `docs/fiche-uc4.md`) | unitaires : `tests/test_payer_reservation_unit.py` · intégration et concurrence : `tests/test_payer_reservation.py` |
| UC2 – Consulter les disponibilités | #3 | `feature/UC2-consulter-disponibilites` | `creneau_controller`, `CreneauService.consulter_disponibilites`, `CreneauRepository.lister_libres` | unitaires : `tests/test_consulter_disponibilites_unit.py` · intégration : `tests/test_consulter_disponibilites.py` |
| UC5 – Annuler une réservation | #4 | `feature/UC5-annuler-reservation` | `reservation_controller.annuler_reservation`, `ReservationService.annuler`, `ReservationRepository.annuler`, `CreneauRepository.liberer` | unitaires : `tests/test_annuler_reservation_unit.py` · intégration : `tests/test_annuler_reservation.py` |
| UC1 – S'inscrire / s'authentifier | #5 | `feature/UC1-authentification` | `AuthService`, `CompteRepository`, `auth_controller` (fiche : `docs/fiche-uc1.md`) | unitaires : `tests/test_authentification_unit.py` · intégration et concurrence : `tests/test_authentification.py` |
| UC6 – Gérer les terrains et créneaux | #6 | `feature/UC6-gerer-terrains` | `terrain_controller` (accès gérant via `AuthService.verifier_gerant`), `TerrainService`, `TerrainRepository`, `CreneauService.creer` / `modifier` / `supprimer`, `CreneauRepository.supprimer_si_libre` | unitaires : `tests/test_gerer_terrains_unit.py`, `tests/test_gerer_creneaux_unit.py` · intégration : `tests/test_gerer_terrains.py`, `tests/test_gerer_creneaux.py` |
| **Epic Parties ouvertes** | #10 | – | socle : `PartieRepository`, `JoueurRepository`, `PartieService`, `JoueurService`, `partie_controller` (voir `diagrammes/classes-parties.puml`) | socle : `tests/test_parties_socle.py` · parcours complet : `tests/test_parcours_parties.py` |
| UC9 – Gérer son niveau de jeu | #11 | `feature/UC9-niveau-jeu` | `JoueurService`, `JoueurRepository` | unitaires : `tests/test_niveau_joueur_unit.py` · intégration : `tests/test_niveau_joueur.py` |
| UC7 – Ouvrir une partie | #12 | `feature/UC7-ouvrir-partie` | `PartieService.ouvrir_partie`, `PartieService.verifier_niveaux`, `ReservationRepository.trouver_par_creneau` | intégration et concurrence : `tests/test_ouvrir_partie.py` |
| Lister et filtrer les parties | #13 | `feature/parties-lister-filtrer` | `PartieService.lister_ouvertes`, `PartieRepository.lister_ouvertes` | unitaires : `tests/test_lister_parties_unit.py` · intégration : `tests/test_lister_parties.py` |
| UC8 – Rejoindre une partie | #14 | `feature/UC8-rejoindre-partie` | `PartieService.rejoindre`, `PartieRepository.prendre_place_si_libre` (voir `diagrammes/sequence-uc8.puml`) | unitaires : `tests/test_rejoindre_partie_unit.py` · intégration et concurrence : `tests/test_rejoindre_partie.py` |
| Règle des 6 heures + quitter | #15 | `feature/parties-regle-6h-quitter` | `PartieService.quitter`, `decider`, `annuler_parties_sans_decision`, `PartieRepository.liberer_place`, `maintenir_si_ouverte`, `annuler_si_ouverte`, `app/planificateur.py` | unitaires : `tests/test_regle_6h_quitter_unit.py` · intégration et concurrence : `tests/test_regle_6h_quitter.py` |
| Diagrammes + tests d'intégration | #17 | `feature/parties-conception-tests` | diagrammes : `diagrammes/classes-parties.puml`, `diagrammes/sequence-uc8.puml` | intégration inter-US : `tests/test_parcours_parties.py` |
| Partage du paiement en 4 | #16 | `feature/partage-paiement-4` | `PartagePaiementService`, `repartir`, `PartPaiementRepository`, routes `POST`/`GET /parties/{id}/paiement` (`paiement_controller`) ; garde-fous dans `PaiementService` (UC4), `PartieService.ouvrir_partie` (UC7) et `quitter`, `PartieRepository.paiement_commence` (fiche : `docs/fiche-parties-ouvertes.md`) | unitaires : `tests/test_partage_paiement_unit.py` · intégration et concurrence : `tests/test_partage_paiement.py` |
| Bug : réserver un créneau déjà passé | #20 | `fix/20-creneau-passe` | `ReservationService.est_commence` | unitaires : `test_bug20_creneau_passe_est_refuse`, `test_bug20_creneau_qui_commence_maintenant_est_refuse` (`tests/test_reservation_service_unit.py`) · intégration : `test_bug20_reserver_un_creneau_passe_renvoie_409` (`tests/test_reserver_creneau.py`) |

## Lien entre les tests de l'UC3 et la fiche UC

| Fiche UC3 | Test unitaire (service isolé) | Test d'intégration (HTTP → base) |
|---|---|---|
| Scénario nominal (étapes 3 à 6) | `test_nominal_cree_la_reservation` | `test_reserver_un_creneau_libre` (201) |
| A1 – créneau inexistant | `test_A1_creneau_inexistant` | `test_reserver_un_creneau_inexistant_renvoie_404` |
| A2 – créneau déjà réservé | `test_A2_creneau_deja_reserve` | `test_reserver_un_creneau_deja_pris_renvoie_409` |
| RG1 – risque technique (accès simultanés) | – | `test_reservations_simultanees_un_seul_gagnant` (1 succès, 9 conflits) |

## Parcours des parties ouvertes : enchaînement des User Stories (#17)

Les tests de chaque User Story préparent leurs données directement en base. `tests/test_parcours_parties.py` enchaîne au contraire les US **uniquement par l'API**, dans l'ordre réel d'utilisation (seul le créneau est créé en base : le test a été écrit avant les routes de l'UC6).

| Étape du parcours | User Story | Route | Vérification |
|---|---|---|---|
| 4 joueurs déclarent leur niveau | UC9 (#11) | `POST /joueurs` | 201 |
| L'organisateur réserve le créneau | UC3 (#1) | `POST /reservations` | 201, `EN_ATTENTE_PAIEMENT` |
| Il ouvre une partie niveaux 3–5 | UC7 (#12) | `POST /parties` | 201, `OUVERTE`, 3 places, organisateur inscrit |
| La partie est proposée au niveau 4 | Lister et filtrer (#13) | `GET /parties?niveau=4` | partie présente |
| 3 joueurs rejoignent | UC8 (#14) | `POST /parties/{id}/joueurs` | places 2 → 1 → 0 |
| La partie est complète | UC8 étape 6 (RG4, RG7) | `GET /parties/{id}` | `COMPLETE`, 4 joueurs dans l'ordre d'arrivée |
| Elle n'est plus proposée, un 5e est refusé | Lister (#13) + UC8-A5 | `GET /parties`, `POST /parties/{id}/joueurs` | absente de la liste, 409 |

| Autre enchaînement | User Stories | Test |
|---|---|---|
| Refusé pour son niveau, le joueur le met à jour puis rejoint | UC9 → UC8-A3 → UC9 → UC8 | `test_changer_son_niveau_permet_de_rejoindre` |
| Un joueur quitte une partie complète, un autre prend sa place | UC8 → quitter (#15) → liste → UC8 | `test_quitter_une_partie_complete_rouvre_une_place` |
