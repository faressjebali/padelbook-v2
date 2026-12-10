# PadelBook

**A booking API for a padel club: book and pay a court online with no double booking, and find 3 partners of your level to play 4.**

Built for the *Unified Process & Agile approaches* course at INSAT by a team of 6, following the Unified Process and 2TUP (TP1), then Scrum with Jira (TP2). Each milestone is a Git tag: `v0.0-inception`, `v0.1-elaboration`, `v0.2-construction`, `v0.2.1-2tup`, `v0.3-construction`.

![CI](https://github.com/faressjebali/padelbook-v2/actions/workflows/ci.yml/badge.svg)

## The problem

Players book courts by phone, which leads to double bookings and lost time slots. And padel is played by 4: finding 3 partners of the same level is the other daily problem. PadelBook lets players book and pay online, open their court to players of their level, and lets the club manager manage courts and slots.

## What is implemented

All 9 use cases are implemented and tested (265 automated tests).

| Use case | Routes |
|---|---|
| UC1 – Sign up / log in | `POST /inscription`, `POST /connexion`, `GET /moi`, `POST /deconnexion` (token, PBKDF2-hashed passwords) |
| UC2 – Check availability | `GET /creneaux?date=YYYY-MM-DD` |
| UC3 – Book a slot | `POST /reservations` (201, 404, 409; a past slot is refused) |
| UC4 – Pay online | `POST /reservations/{id}/paiement` (external payment system behind a gateway, stubbed in tests) |
| UC5 – Cancel a booking | `POST /reservations/{id}/annuler` (no refund, owner only) |
| UC6 – Manage courts and slots | `POST /terrains`, `GET /terrains`, `PUT /terrains/{id}`, `POST /creneaux/gestion`, `PUT/DELETE /creneaux/{id}` (manager only, 403 otherwise) |
| UC7 – Open a game | `POST /parties` (the 3 other places of a booked court, for a level range) |
| UC8 – Join an open game | `POST /parties/{id}/joueurs`, `GET /parties?niveau=`, `GET /parties/{id}` |
| UC9 – Playing level (1 to 7) | `POST /joueurs`, `PUT /joueurs/{id}/niveau` |
| 6-hour rule | `DELETE /parties/{id}/joueurs/{joueur_id}` (leave), `POST /parties/{id}/decision` (keep or cancel at H-6, automatic cancellation at H-2) |
| Split payment | `POST /parties/{id}/paiement`, `GET /parties/{id}/paiement` (each player pays price / 4) |

**UC7 to UC9 form the original feature, "Parties ouvertes" (open games)**, added in TP2. Full rules in [`docs/fiche-parties-ouvertes.md`](docs/fiche-parties-ouvertes.md).

### No double booking, even under concurrency

A slot (or the last place of a game) is claimed with a single atomic SQL statement inside a transaction:

```sql
UPDATE creneaux SET statut = 'RESERVE' WHERE id = ? AND statut = 'LIBRE'
```

One modified row means the slot was free; zero means someone else was faster. Tests prove it: 10 players book the same slot at once → **1 success, 9 conflicts**; 5 players take the last place of a game at once → **1 success, 4 conflicts**.

## Architecture

Layered, each layer only talks to the one below:

```
HTTP request → Controller → Service → Repository → SQLite
```

| Layer | Folder | Role |
|---|---|---|
| Controller | `app/controllers/` | receives the request, calls the service, returns the HTTP code |
| Service | `app/services/` | business rules (RG1 to RG16) and transactions |
| Repository | `app/repositories/` | parameterized SQL reads and writes |

A scheduler (`app/planificateur.py`) cancels open games with no decision at H-2. The external payment system sits behind `PasserellePaiement`.

## Team and Scrum

| Member | Scrum role | GitHub |
|---|---|---|
| Idriss Rebah | Product Owner | [@idrissrb](https://github.com/idrissrb) |
| Fares Jebali | Scrum Master | [@faressjebali](https://github.com/faressjebali) |
| Ala Bouzidi | Developer | [@Ala-Bouzidi](https://github.com/Ala-Bouzidi) |
| Rayen Guedri | Developer | [@RayenGuedrii](https://github.com/RayenGuedrii) |
| Khalil Chikhaoui | Developer | [@khalilchikhaoui00](https://github.com/khalilchikhaoui00) |
| Mohamed Mehdi Frikha | Developer | [@exotic-zenith](https://github.com/exotic-zenith) |

The work was run in **3 Sprints of 3 days** (1 to 9 December 2026) in the Jira Scrum project **PadelBook** (key `PB`): 3 Epics, 12 Stories, 5 Tasks, 1 Bug, 86 Story Points, all done. Every Jira ticket matches a GitHub issue with the same assignee, every story was built on its own `feature/…` branch and merged through a Pull Request with a green CI.

| Sprint | Goal | Delivered |
|---|---|---|
| Sprint 1 – Partenaires | A player finds 3 partners of their level | UC7, UC8, UC9, list games, 6-hour rule, UC2, UC5, bug fix (45 pts) |
| Sprint 2 – Paiement | A player pays a booking online, or their share of a game | UC4, split payment (13 pts) |
| Sprint 3 – Comptes et rendu | Players and manager have an account, the club manages its courts | UC1, UC6, TP2 report (15 pts) |

## Deliverables

Design documents are in French.

| TP | Deliverable | File |
|---|---|---|
| TP1 – Énoncé | vision, actors, UC, prioritization, planning | [`docs/vision.md`](docs/vision.md) |
| TP1 – Partie 1 | use-case diagram (PlantUML) | [`docs/diagrammes/uc.puml`](docs/diagrammes/uc.puml) |
| TP1 – Partie 1 | base architecture | [`docs/architecture.md`](docs/architecture.md) |
| TP1 – Partie 2 | UC3 sheet | [`docs/fiche-uc3.md`](docs/fiche-uc3.md) |
| TP1 – Partie 2 | class & sequence diagrams | [`docs/diagrammes/`](docs/diagrammes/) |
| TP1 – Partie 2 | traceability UC → ticket → branch → classes → tests | [`docs/tracabilite.md`](docs/tracabilite.md) |
| Suite TP1 (2TUP) – Q1 | functional / technical requirements | [`docs/exigences.md`](docs/exigences.md) |
| Suite TP1 (2TUP) – Q2 | Y diagram | [`docs/diagrammes/y-2tup.puml`](docs/diagrammes/y-2tup.puml) |
| Suite TP1 (2TUP) – Q3 | answers | [`docs/reponses-2tup.md`](docs/reponses-2tup.md) |
| TP2 – Original feature | UC7 / UC8 / UC9 sheet, 6-hour rule, split payment | [`docs/fiche-parties-ouvertes.md`](docs/fiche-parties-ouvertes.md) |
| TP2 – Original feature | class diagram, UC8 sequence diagram | [`docs/diagrammes/classes-parties.puml`](docs/diagrammes/classes-parties.puml), [`docs/diagrammes/sequence-uc8.puml`](docs/diagrammes/sequence-uc8.puml) |
| TP2 | UC1 and UC4 sheets | [`docs/fiche-uc1.md`](docs/fiche-uc1.md), [`docs/fiche-uc4.md`](docs/fiche-uc4.md) |
| TP2 – Scrum | report: team, Product Goal, backlog, sprints, user stories, DoD, burndown, Jira | [`docs/rapport-tp2-scrum.pdf`](docs/rapport-tp2-scrum.pdf) |

## Diagrams

**Use cases**

![Use-case diagram](docs/diagrammes/uc.png)

**UC3 – Class diagram**

![UC3 class diagram](docs/diagrammes/classes-uc3.png)

**UC3 – Sequence diagram**

![UC3 sequence diagram](docs/diagrammes/sequence-uc3.png)

**Open games – Class diagram (UC7, UC8, UC9, 6-hour rule)**

![Open games class diagram](docs/diagrammes/classes-parties.png)

**UC8 – Join an open game – Sequence diagram**

![UC8 sequence diagram](docs/diagrammes/sequence-uc8.png)

**2TUP – Y cycle (the two branches merge at design)**

![2TUP Y diagram](docs/diagrammes/y-2tup.png)

## Stack

Python 3.12 · FastAPI · SQLite · pytest · GitHub Actions (tests on every push)

## Run it

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload   # API on http://localhost:8000 (interactive docs at /docs)
pytest -v                       # 265 tests, including the concurrency tests
```

## Next

Transition phase (`v1.0`): deployment and feedback from real players.
