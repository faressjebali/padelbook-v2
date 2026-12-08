# Fiche UC1 – S'inscrire / s'authentifier

| Rubrique | Contenu |
|---|---|
| **Acteur principal** | Joueur |
| **Objectif** | Le joueur crée un compte (email + mot de passe), puis se connecte pour obtenir un jeton qui l'identifie auprès de l'API. |
| **Préconditions** | Aucune pour l'inscription. Pour la connexion : le joueur a un compte. |
| **Postconditions (succès)** | Inscription : un joueur et son compte existent, le mot de passe est stocké haché. Connexion : un jeton de session valide est remis au joueur. |
| **Postconditions (échec)** | Aucun compte ni jeton n'est créé. |

## Scénario nominal – S'inscrire
1. Le joueur indique son nom, son niveau (1 à 7), son email et un mot de passe.
2. Le système vérifie les données (niveau, format de l'email, longueur du mot de passe).
3. Le système vérifie que l'email n'est pas déjà utilisé.
4. Le système crée le joueur (comme l'UC9) et son compte, avec le mot de passe haché.
5. Le système confirme l'inscription et renvoie le joueur (sans le mot de passe).

## Scénario nominal – S'authentifier
1. Le joueur indique son email et son mot de passe.
2. Le système retrouve le compte et vérifie le mot de passe.
3. Le système crée un jeton de session aléatoire et le renvoie avec le joueur.
4. Le joueur envoie ensuite ce jeton dans l'en-tête `Authorization: Bearer <jeton>` pour être reconnu.

## Scénarios alternatifs
**A1 – Données invalides (inscription, étape 2)** : niveau hors 1–7, email sans `@`, ou mot de passe de moins de 8 caractères → refus (422).

**A2 – Email déjà utilisé (inscription, étape 3)** → refus (409).

**A3 – Identifiants incorrects (connexion, étape 2)** : email inconnu ou mauvais mot de passe → refus (401), avec le **même message** dans les deux cas.

**A4 – Jeton absent, inconnu ou révoqué** → refus (401).

## Règles métier
- **RG10** : un email ne peut être associé qu'à un seul compte.
- **RG11** : le mot de passe n'est jamais stocké en clair : il est haché avec PBKDF2-SHA256 et un sel propre à chaque compte (bibliothèque standard Python, aucune nouvelle dépendance).
- **RG12** : en cas d'échec de connexion, le système ne dit pas si c'est l'email ou le mot de passe qui est faux (on ne révèle pas quels emails ont un compte).
- **RG13** : le jeton de session est aléatoire (`secrets`), et la déconnexion le révoque.

## Routes
| Méthode | Route | Réponse |
|---|---|---|
| `POST` | `/auth/inscription` | 201 joueur · 422 (A1) · 409 (A2) |
| `POST` | `/auth/connexion` | 200 `{jeton, joueur}` · 401 (A3) |
| `GET` | `/auth/moi` | 200 joueur connecté · 401 (A4) |
| `POST` | `/auth/deconnexion` | 204 · 401 (A4) |

## Choix de conception
- **Nouvelles tables `comptes` et `sessions`**, séparées de `joueurs` : la table `joueurs` et la route `POST /joueurs` de l'UC9 ne changent pas, donc les tests existants des autres UC restent valides.
- Requêtes SQL paramétrées uniquement (exigence de sécurité : pas d'injection SQL).

## Hors périmètre (à traiter dans un autre ticket)
- **Protéger les routes existantes** (réserver, ouvrir/rejoindre une partie…) en remplaçant le `joueur_id` envoyé dans le corps par le joueur du jeton : cela touche le code et les tests de tous les UC, à planifier avec l'équipe.
- Expiration des jetons, mot de passe oublié, rôle « gérant » (UC6).
