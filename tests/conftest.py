import os
import tempfile
from datetime import datetime, timedelta

# Base de test isolée, définie AVANT d'importer l'application
os.environ["PADELBOOK_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from fastapi.testclient import TestClient

from app.database import connect, init_db
from app.main import create_app
from app.repositories.creneau_repository import CreneauRepository


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = str(tmp_path / "padelbook_test.db")
    monkeypatch.setenv("PADELBOOK_DB", db_path)
    init_db(db_path)
    return TestClient(create_app())


@pytest.fixture
def creneau_libre(client):
    conn = connect()
    demain = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")    # futur : voir bug #20
    creneau_id = CreneauRepository(conn).creer("Terrain 1", demain, "18:00", "19:30", 40.0)
    conn.close()
    return creneau_id

# --- Parties ouvertes : fixtures partagées par toutes les User Stories -------

from datetime import datetime, timedelta

from app.repositories.joueur_repository import JoueurRepository
from app.repositories.partie_repository import PartieRepository


@pytest.fixture
def conn(client):
    """Connexion à la base de test (après création des tables par `client`)."""
    connexion = connect()
    yield connexion
    connexion.close()


@pytest.fixture
def creer_joueur(conn):
    """creer_joueur("Sami", 4) -> id du joueur."""
    return lambda nom="Joueur", niveau=4: JoueurRepository(conn).creer(nom, niveau)


@pytest.fixture
def creer_creneau(conn):
    """creer_creneau(dans_heures=48) -> id d'un créneau LIBRE qui commence dans N heures."""
    def _creer(dans_heures: float = 48):
        debut = datetime.now() + timedelta(hours=dans_heures)
        return CreneauRepository(conn).creer(
            "Terrain 1", debut.strftime("%Y-%m-%d"), debut.strftime("%H:%M:%S"), "23:59:59", 40.0)
    return _creer


@pytest.fixture
def creer_partie(conn, creer_joueur, creer_creneau):
    """creer_partie(dans_heures=48, niveau_min=3, niveau_max=5) -> (partie_id, organisateur_id).

    Prépare directement en base une partie OUVERTE avec son organisateur inscrit,
    sans passer par UC7 : permet de tester UC8, la liste et la règle des 6 h séparément.
    """
    def _creer(dans_heures: float = 48, niveau_min: int = 3, niveau_max: int = 5):
        organisateur_id = creer_joueur("Organisateur", niveau_min)
        creneau_id = creer_creneau(dans_heures)
        CreneauRepository(conn).bloquer_si_libre(creneau_id)
        parties = PartieRepository(conn)
        partie_id = parties.creer(creneau_id, organisateur_id, niveau_min, niveau_max)
        parties.ajouter_participant(partie_id, organisateur_id)
        return partie_id, organisateur_id
    return _creer
