# PadelBook – Fiche « Parties ouvertes » (UC7, UC8, UC9)

## Pourquoi cette fonctionnalité
Le padel se joue toujours **à 4 (2 contre 2)**. Réserver un terrain ne suffit pas : un joueur doit aussi trouver **3 partenaires de son niveau**. Les « parties ouvertes » permettent à un joueur qui a réservé un créneau d'ouvrir les 3 places restantes aux autres joueurs du club.

## Statuts d'une partie
| Statut | Signification |
|---|---|
| `OUVERTE` | il reste au moins une place libre, les inscriptions sont possibles |
| `COMPLETE` | les 4 places sont prises |
| `MAINTENUE` | à H-6 la partie n'était pas complète, l'organisateur a choisi de payer les places restantes |
| `ANNULEE` | l'organisateur a annulé (ou n'a pas décidé à temps), le créneau est libéré |

## Règles métier
- **RG4** : une partie compte **4 joueurs** : l'organisateur + 3 places ouvertes.
- **RG5** : un joueur ne peut rejoindre une partie que si **son niveau** (1 à 7) est compris entre le niveau minimum et le niveau maximum de la partie.
- **RG6** : un joueur ne peut pas être inscrit deux fois à la même partie.
- **RG7** : une place ne peut être prise **qu'une seule fois**, même si plusieurs joueurs la demandent en même temps (même risque que RG1 pour l'UC3).
- **RG8 – règle des 6 heures** : **6 heures avant le début du créneau**, les inscriptions et désinscriptions sont fermées. Si la partie n'est pas complète, l'organisateur choisit :
  - **maintenir** la partie en payant les places restantes → statut `MAINTENUE` ;
  - **annuler** la partie → statut `ANNULEE`, le créneau redevient `LIBRE`.

  Sans décision **2 heures avant** le créneau, la partie est annulée automatiquement.
- **RG9** : le partage du prix en 4 dépend du paiement en ligne (UC4) : il sera traité dans un sprint ultérieur.

---

## UC7 – Ouvrir une partie
| Rubrique | Contenu |
|---|---|
| **Acteur principal** | Joueur (organisateur) |
| **Objectif** | Ouvrir aux autres joueurs les 3 places restantes d'un créneau qu'il a réservé. |
| **Préconditions** | Le joueur a réservé le créneau (UC3) et a un niveau de jeu (UC9). Il reste plus de 6 heures avant le créneau. |
| **Postconditions (succès)** | Une partie `OUVERTE` existe avec 3 places libres ; l'organisateur en est le premier participant. |

**Scénario nominal**
1. L'organisateur choisit une de ses réservations.
2. Il indique le niveau minimum et maximum souhaités.
3. Le système vérifie que la réservation appartient bien à l'organisateur.
4. Le système crée la partie `OUVERTE` avec 3 places libres et inscrit l'organisateur.
5. Le système confirme l'ouverture de la partie.

**Alternatifs**
- **A1 (étape 3)** : le créneau n'est pas réservé par ce joueur → refus (403).
- **A2 (étape 3)** : une partie existe déjà sur ce créneau → refus (409).
- **A3 (étape 2)** : niveaux invalides (hors 1–7 ou min > max) → refus (422).

## UC8 – Rejoindre une partie ouverte
| Rubrique | Contenu |
|---|---|
| **Acteur principal** | Joueur |
| **Objectif** | Prendre une des places libres d'une partie ouverte. |
| **Préconditions** | Le joueur a un niveau de jeu (UC9). |
| **Postconditions (succès)** | Le joueur est inscrit, la partie a une place libre de moins ; à la 4e place elle passe `COMPLETE`. |

**Scénario nominal**
1. Le joueur consulte les parties ouvertes compatibles avec son niveau et en choisit une.
2. Le joueur demande à rejoindre la partie.
3. Le système vérifie que la partie existe et que les inscriptions ne sont pas fermées (RG8).
4. Le système vérifie que le niveau du joueur est compatible (RG5) et qu'il n'est pas déjà inscrit (RG6).
5. Le système prend une place libre de façon atomique (RG7) et inscrit le joueur.
6. Si c'était la dernière place, la partie passe `COMPLETE`.
7. Le système confirme l'inscription.

**Alternatifs**
- **A1 (étape 3)** : partie inexistante → 404.
- **A2 (étape 3)** : moins de 6 heures avant le créneau → inscriptions fermées (409).
- **A3 (étape 4)** : niveau incompatible → refus (403).
- **A4 (étape 4)** : joueur déjà inscrit → refus (409).
- **A5 (étape 5)** : plus aucune place, éventuellement prise au même instant par un autre joueur → partie complète (409).

## UC9 – Gérer son niveau de jeu
| Rubrique | Contenu |
|---|---|
| **Acteur principal** | Joueur |
| **Objectif** | Déclarer son niveau (1 = débutant, 7 = compétition) pour trouver des partenaires adaptés. |
| **Postconditions (succès)** | Le niveau du joueur est enregistré. |

**Scénario nominal**
1. Le joueur indique son nom et son niveau.
2. Le système vérifie que le niveau est compris entre 1 et 7.
3. Le système enregistre le joueur (ou met à jour son niveau).

**Alternatif**
- **A1 (étape 2)** : niveau hors de 1–7 → refus (422).

---

## Répartition dans l'équipe
| User Story | Ticket | Responsable | Branche |
|---|---|---|---|
| UC7 – Ouvrir une partie | #12 | Ala Bouzidi | `feature/UC7-ouvrir-partie` |
| UC8 – Rejoindre une partie (concurrence) | #14 | Fares Jebali | `feature/UC8-rejoindre-partie` |
| UC9 – Niveau de jeu | #11 | Idriss Rebah | `feature/UC9-niveau-jeu` |
| Lister et filtrer les parties ouvertes | #13 | Rayen Guedri | `feature/parties-lister-filtrer` |
| Règle des 6 heures + quitter une partie | #15 | Khalil Chikhaoui | `feature/parties-regle-6h-quitter` |
| Diagrammes de classes/séquence + tests d'intégration | #17 | Mohamed Mehdi Frikha | `feature/parties-conception-tests` |

Epic : #10 · Backlog : Partage du paiement en 4 (#16, dépend de UC4).
