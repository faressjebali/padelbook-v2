
"""Tests unitaires UC6 : logique métier des créneaux."""

import pytest

from app.database import connect, init_db
from app.services.terrain_service import TerrainService
from app.services.creneau_service import CreneauService

from app.exceptions import (
    CreneauInvalideException,
    CreneauReserveException,
    CreneauNonSupprimableException,
    TerrainIntrouvableException,
)


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test_creneaux.db")
    init_db(db_path)
    connection = connect(db_path)

    yield connection

    connection.close()


@pytest.fixture
def terrain(conn):
    return TerrainService(conn).creer("Terrain A")


@pytest.fixture
def service(conn):
    return CreneauService(conn)


def creer_creneau(service, terrain):
    return service.creer(
        terrain["id"],
        "2030-05-15",
        "10:00",
        "11:30",
        40.0
    )


def test_creer_creneau(service, terrain):
    creneau = creer_creneau(service, terrain)

    assert creneau["id"] > 0
    assert creneau["terrain"] == "Terrain A"
    assert creneau["prix"] == 40.0
    assert creneau["statut"] == "LIBRE"


def test_refuser_date_invalide(service, terrain):
    with pytest.raises(CreneauInvalideException):
        service.creer(
            terrain["id"], "15/05/2030",
            "10:00", "11:30", 40
        )


def test_refuser_heure_fin_avant_debut(service, terrain):
    with pytest.raises(CreneauInvalideException):
        service.creer(
            terrain["id"], "2030-05-15",
            "11:30", "10:00", 40
        )


def test_refuser_prix_negatif(service, terrain):
    with pytest.raises(CreneauInvalideException):
        service.creer(
            terrain["id"], "2030-05-15",
            "10:00", "11:30", -10
        )


def test_refuser_terrain_inexistant(service):
    with pytest.raises(TerrainIntrouvableException):
        service.creer(
            999, "2030-05-15",
            "10:00", "11:30", 40
        )


def test_modifier_creneau_libre(service, terrain):
    creneau = creer_creneau(service, terrain)

    resultat = service.modifier(
        creneau["id"],
        terrain["id"],
        "2030-05-16",
        "14:00",
        "15:30",
        55.0
    )

    assert resultat["date"] == "2030-05-16"
    assert resultat["heure_debut"] == "14:00"
    assert resultat["prix"] == 55.0


def test_refuser_modification_creneau_reserve(
    conn, service, terrain
):
    creneau = creer_creneau(service, terrain)

    conn.execute(
        "UPDATE creneaux SET statut = 'RESERVE' WHERE id = ?",
        (creneau["id"],)
    )

    with pytest.raises(CreneauReserveException):
        service.modifier(
            creneau["id"],
            terrain["id"],
            "2030-05-16",
            "14:00",
            "15:30",
            55.0
        )


def test_supprimer_creneau_libre(service, terrain):
    creneau = creer_creneau(service, terrain)

    service.supprimer(creneau["id"])

    assert service.creneaux.trouver(creneau["id"]) is None


def test_refuser_suppression_creneau_reserve(
    conn, service, terrain
):
    creneau = creer_creneau(service, terrain)

    conn.execute(
        "UPDATE creneaux SET statut = 'RESERVE' WHERE id = ?",
        (creneau["id"],)
    )

    with pytest.raises(CreneauReserveException):
        service.supprimer(creneau["id"])


def test_refuser_suppression_creneau_avec_historique(
    conn, service, terrain
):
    creneau = creer_creneau(service, terrain)

    conn.execute(
        """
        INSERT INTO reservations
            (joueur_id, creneau_id, statut)
        VALUES (?, ?, ?)
        """,
        (1, creneau["id"], "ANNULEE")
    )

    with pytest.raises(CreneauNonSupprimableException):
        service.supprimer(creneau["id"])
