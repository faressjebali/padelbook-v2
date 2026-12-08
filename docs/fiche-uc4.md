# Fiche UC4 – Payer la réservation en ligne

| Rubrique | Contenu |
|---|---|
| **Acteur principal** | Joueur |
| **Acteur secondaire** | Système de paiement (externe) |
| **Objectif** | Le joueur paie sa réservation pour qu'elle soit confirmée. |
| **Préconditions** | Le joueur a réservé un créneau (UC3) : réservation au statut `EN_ATTENTE_PAIEMENT`. |
| **Postconditions (succès)** | Réservation `CONFIRMEE`, paiement `ACCEPTE` enregistré. |
| **Postconditions (échec)** | Paiement refusé : réservation `ANNULEE`, créneau `LIBRE`, paiement `REFUSE` enregistré. |

## Scénario nominal
1. Le joueur demande à payer sa réservation (`POST /reservations/{id}/paiement`).
2. Le système vérifie que la réservation existe et appartient au joueur.
3. Le système passe la réservation à `PAIEMENT_EN_COURS` (un seul paiement à la fois).
4. Le système demande au système de paiement de débiter le prix du créneau.
5. Le système de paiement accepte.
6. Le système enregistre le paiement et passe la réservation à `CONFIRMEE`.

## Scénarios alternatifs
**A1 – Paiement refusé (à l'étape 5)**
- 5a. Le système de paiement refuse.
- 5b. Le système enregistre le refus, annule la réservation et libère le créneau (402). Fin de l'UC.

**A2 – Système de paiement indisponible (à l'étape 4)**
- 4a. Le système de paiement ne répond pas.
- 4b. La réservation revient à `EN_ATTENTE_PAIEMENT` : le joueur peut réessayer (503). Fin de l'UC.

**A3 – Réservation non payable (à l'étape 3)**
- 3a. La réservation est déjà payée, annulée ou un paiement est déjà en cours (double clic).
- 3b. Le système refuse sans contacter le système de paiement (409). Fin de l'UC.

## Règles métier
- **RG2** : une réservation n'est confirmée qu'après paiement ; elle ne peut être payée qu'une fois
  (index unique sur les paiements `ACCEPTE`).
- **RG13** : le montant débité est le prix du créneau ; l'API reçoit un jeton de paiement, jamais un numéro de carte.

## Codes HTTP
| Cas | Code |
|---|---|
| Paiement accepté | 200 |
| Paiement refusé (A1) | 402 |
| Pas le propriétaire de la réservation | 403 |
| Réservation inexistante | 404 |
| Réservation non payable (A3) | 409 |
| Système de paiement indisponible (A2) | 503 |

## Conception
- `PasserellePaiement` (interface) isole le système externe : `PasserelleSimulee` en fonctionnement,
  bouchon `BouchonPaiement` dans les tests.
- L'appel externe se fait **hors transaction** : la base n'est jamais verrouillée pendant l'attente
  du prestataire ; le statut `PAIEMENT_EN_COURS` empêche un double débit.
- Limite connue : si le serveur s'arrête pendant l'appel externe, la réservation reste `PAIEMENT_EN_COURS`
  (à rapprocher avec le prestataire dans une version réelle).
