# PadelBook – Vision

## 1. Vision
- **Problème** : les joueurs réservent les terrains par téléphone, ce qui crée des doubles réservations et des créneaux perdus.
- **Utilisateurs** : les joueurs de padel et le gérant du club.
- **Valeur** : réserver et payer un créneau en ligne, sans conflit.
- Le joueur voit les disponibilités en temps réel.
- Le gérant gère ses terrains et ses créneaux.

## 2. Acteurs
| Acteur | Rôle |
|---|---|
| Joueur | consulte, réserve, paie, annule |
| Gérant | gère les terrains et les créneaux |
| Système de paiement (externe) | valide les paiements |

## 3. Cas d'utilisation
| UC | Nom | Acteur |
|---|---|---|
| UC1 | S'inscrire / s'authentifier | Joueur |
| UC2 | Consulter les disponibilités | Joueur |
| UC3 | Réserver un créneau | Joueur |
| UC4 | Payer la réservation en ligne | Joueur, Système de paiement |
| UC5 | Annuler une réservation | Joueur |
| UC6 | Gérer les terrains et créneaux | Gérant |
| UC7 | Ouvrir une partie (trouver 3 partenaires) | Joueur |
| UC8 | Rejoindre une partie ouverte | Joueur |
| UC9 | Gérer son niveau de jeu | Joueur |

UC7 à UC9 forment la fonctionnalité originale **« Parties ouvertes »** : le padel se joue à 4, un joueur qui réserve un terrain peut ouvrir les 3 autres places aux joueurs de son niveau (détail dans `fiche-parties-ouvertes.md`).

**Règles métier :**
- Une réservation n'est confirmée qu'après paiement (UC3 inclut UC4).
- Une annulation ne donne pas lieu à remboursement.
- Une partie ouverte se ferme 6 heures avant le créneau ; si elle n'est pas complète, l'organisateur paie les places restantes ou annule.

## 4. Priorisation (1 = faible, 3 = fort)
| UC | Valeur métier | Risque | Impact architecture | Priorité |
|---|---|---|---|---|
| UC3 | 3 | 3 (conflits de réservation) | 3 | **1** |
| UC4 | 3 | 3 (système externe) | 2 | **1** |
| UC2 | 2 | 1 | 2 | 2 |
| UC5 | 2 | 2 | 1 | 2 |
| UC1 | 1 | 1 | 2 | 3 |
| UC6 | 2 | 1 | 1 | 3 |
| UC8 | 3 | 3 (dernière place disputée) | 2 | **1** |
| UC7 | 3 | 1 | 2 | 2 |
| UC9 | 2 | 1 | 1 | 2 |

→ On traite d'abord **UC3**, le UC à risque technique

## 5. Planification
| Phase | Itération | Contenu | Jalon de fin de phase | Tag |
|---|---|---|---|---|
| Inception | – | vision, acteurs, UC, priorisation | Objectifs du cycle de vie | `v0.0-inception` |
| Élaboration | It1 | architecture de base UC3 + CI | Architecture du cycle de vie | `v0.1-elaboration` |
| Construction | It2 | UC3 complet, UC4, UC2 | – (fin d'itération) | `v0.2-construction` |
| Construction | It3 | UC5, UC1, UC6 | Capacité opérationnelle initiale | `v0.3-construction` |
| Transition | – | déploiement, retours utilisateurs | Livraison du produit | `v1.0` |

3 itérations (It1, It2, It3) réparties sur les 4 phases. Chaque phase est un milestone GitHub, et chaque jalon est un tag Git.