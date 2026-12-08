
"""Tests unitaires UC6 : logique métier des terrains."""

import pytest

from app.database import connect, init_db
from app.services.terrain_service import TerrainService
from app.exceptions import (
    TerrainInvalideException,
    TerrainDejaExistantException,
    TerrainIntrouvableException,
)


@pytest.fixture
def conn(tmp_path):
    """Base SQLite isolée pour chaque test."""
    db_path = str(tmp_path / "test_terrains.db")
    init_db(db_path)
    connection = connect(db_path)

    yield connection

    connection.close()


def test_creer_terrain(conn):
    service = TerrainService(conn)

    terrain = service.creer("Terrain Central")

    assert terrain["id"] > 0
    assert terrain["nom"] == "Terrain Central"


def test_creer_terrain_supprime_espaces(conn):
    service = TerrainService(conn)

    terrain = service.creer("  Terrain Central  ")

    assert terrain["nom"] == "Terrain Central"


def test_refuser_nom_vide(conn):
    service = TerrainService(conn)

    with pytest.raises(TerrainInvalideException):
        service.creer("   ")


def test_refuser_nom_trop_long(conn):
    service = TerrainService(conn)

    with pytest.raises(TerrainInvalideException):
        service.creer("T" * 81)


def test_refuser_doublon(conn):
    service = TerrainService(conn)

    service.creer("Terrain Central")

    with pytest.raises(TerrainDejaExistantException):
        service.creer("terrain central")


def test_modifier_terrain(conn):
    service = TerrainService(conn)

    terrain = service.creer("Terrain A")

    resultat = service.modifier(
        terrain["id"],
        "Terrain B"
    )

    assert resultat["nom"] == "Terrain B"


def test_modifier_terrain_inexistant(conn):
    service = TerrainService(conn)

    with pytest.raises(TerrainIntrouvableException):
        service.modifier(999, "Terrain B")


def test_lister_terrains(conn):
    service = TerrainService(conn)

    service.creer("Terrain B")
    service.creer("Terrain A")

    terrains = service.lister()

    assert len(terrains) == 2
    assert terrains[0]["nom"] == "Terrain A"
    assert terrains[1]["nom"] == "Terrain B"
