"""Accès à la base SQLite : connexion et création des tables."""
import os
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS creneaux (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    terrain      TEXT    NOT NULL,
    date         TEXT    NOT NULL,
    heure_debut  TEXT    NOT NULL,
    heure_fin    TEXT    NOT NULL,
    prix         REAL    NOT NULL,
    statut       TEXT    NOT NULL DEFAULT 'LIBRE'
);

CREATE TABLE IF NOT EXISTS reservations (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    joueur_id     INTEGER NOT NULL,
    creneau_id    INTEGER NOT NULL REFERENCES creneaux(id),
    statut        TEXT    NOT NULL,
    date_creation TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_reservation_active
ON reservations(creneau_id)
WHERE statut != 'ANNULEE';

-- Parties ouvertes (UC7, UC8, UC9) : voir docs/fiche-parties-ouvertes.md
CREATE TABLE IF NOT EXISTS joueurs (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    nom     TEXT    NOT NULL,
    niveau  INTEGER NOT NULL CHECK (niveau BETWEEN 1 AND 7)
);

CREATE TABLE IF NOT EXISTS parties (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    creneau_id      INTEGER NOT NULL UNIQUE REFERENCES creneaux(id),
    organisateur_id INTEGER NOT NULL REFERENCES joueurs(id),
    niveau_min      INTEGER NOT NULL CHECK (niveau_min BETWEEN 1 AND 7),
    niveau_max      INTEGER NOT NULL CHECK (niveau_max BETWEEN 1 AND 7),
    places_libres   INTEGER NOT NULL DEFAULT 3 CHECK (places_libres BETWEEN 0 AND 3),
    statut          TEXT    NOT NULL DEFAULT 'OUVERTE',
    date_creation   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS participations (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    partie_id        INTEGER NOT NULL REFERENCES parties(id),
    joueur_id        INTEGER NOT NULL REFERENCES joueurs(id),
    date_inscription TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (partie_id, joueur_id)
);

-- UC1 – S'inscrire / s'authentifier : voir docs/fiche-uc1.md
CREATE TABLE IF NOT EXISTS comptes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    joueur_id        INTEGER NOT NULL UNIQUE REFERENCES joueurs(id),
    email            TEXT    NOT NULL UNIQUE,
    mot_de_passe     TEXT    NOT NULL,          -- haché (RG11), jamais en clair
    sel              TEXT    NOT NULL,
    date_creation    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    jeton            TEXT    PRIMARY KEY,
    joueur_id        INTEGER NOT NULL REFERENCES joueurs(id),
    date_creation    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db_path() -> str:
    return os.environ.get("PADELBOOK_DB", "padelbook.db")


def connect(db_path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or get_db_path(), timeout=10,
                           check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str | None = None) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)