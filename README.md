# PadelBook

**A booking API for a padel club, where two players can never book the same court at the same time.**

Built for the *Unified Process & Agile approaches* course at INSAT, following the Unified Process (inception, then elaboration iterations), with tagged milestones (`v0.0-inception`, `v0.1-elaboration`, `v0.2-construction`).

![CI](https://github.com/faressjebali/padelbook-v2/actions/workflows/ci.yml/badge.svg)

## The problem

Players book courts by phone, which leads to double bookings and lost time slots. PadelBook lets players check availability, book and pay online, and lets the club manager manage courts and slots.

## What is implemented

The elaboration iteration focuses on the riskiest use case first: **UC3 — Book a slot**.

- `POST /reservations` books a slot for a player:
  - **201** — slot booked (status `EN_ATTENTE_PAIEMENT`, waiting for payment);
  - **409** — the slot was already taken;
  - **404** — the slot does not exist.
- `GET /creneaux?date=YYYY-MM-DD` lists the free slots of a day (**UC2 — Check availability**): court, start/end time and price, sorted by time; an empty list if nothing is free, **422** if the date is invalid.
- **No double booking, even under concurrency.** The slot is claimed with a single atomic SQL statement inside a transaction:

  ```sql
  UPDATE creneaux SET statut = 'RESERVE' WHERE id = ? AND statut = 'LIBRE'
  ```

  One modified row means the slot was free; zero means someone else was faster.
- **Proven by a test:** 10 players book the same slot simultaneously → exactly **1 success and 9 conflicts**.

## Architecture

Layered, each layer only talks to the one below:

```
HTTP request → Controller → Service → Repository → SQLite
```

| Layer | Role |
|---|---|
| Controller | receives the request, calls the service, returns 201 / 404 / 409 |
| Service | business rules and transaction |
| Repository | SQL reads and writes |

Design documents (in French):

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
| Open games (#17) | UC7 / UC8 / UC9 sheet | [`docs/fiche-parties-ouvertes.md`](docs/fiche-parties-ouvertes.md) |
| Open games (#17) | class diagram | [`docs/diagrammes/classes-parties.puml`](docs/diagrammes/classes-parties.puml) |
| Open games (#17) | UC8 sequence diagram | [`docs/diagrammes/sequence-uc8.puml`](docs/diagrammes/sequence-uc8.puml) |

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
uvicorn app.main:app --reload   # API on http://localhost:8000 (docs at /docs)
pytest -v                       # tests, including the concurrency test
```

## Roadmap

Next iterations: online payment (UC4), availability (UC2), cancellation (UC5), authentication (UC1) and court management (UC6).
