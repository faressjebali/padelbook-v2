"""Tests d'intégration de l'UC2 – Consulter les disponibilités :
GET /creneaux?date= (contrôleur -> service -> repository -> base)."""
from datetime import date, timedelta

import pytest

from app.database import connect
from app.repositories.creneau_repository import CreneauRepository

# Dates futures : un créneau passé ne peut plus être réservé (bug #20)
JOUR = (date.today() + timedelta(days=30)).isoformat()
VEILLE = (date.today() + timedelta(days=29)).isoformat()
LENDEMAIN = (date.today() + timedelta(days=31)).isoformat()


@pytest.fixture
def creneaux(client):
    """creneaux(terrain, jour, heure_debut, heure_fin, prix) -> id d'un créneau LIBRE."""
    conn = connect()
    repo = CreneauRepository(conn)
    yield lambda terrain="Terrain 1", jour=JOUR, debut="18:00", fin="19:30", prix=40.0: \
        repo.creer(terrain, jour, debut, fin, prix)
    conn.close()


def consulter(client, jour):
    return client.get("/creneaux", params={"date": jour})


def test_liste_les_creneaux_libres_avec_terrain_heures_et_prix(client, creneaux):
    creneau_id = creneaux("Terrain 2", JOUR, "10:00", "11:30", 35.0)

    reponse = consulter(client, JOUR)

    assert reponse.status_code == 200
    assert reponse.json() == [{"id": creneau_id, "terrain": "Terrain 2", "date": JOUR,
                               "heure_debut": "10:00", "heure_fin": "11:30", "prix": 35.0}]


def test_seuls_les_creneaux_de_la_date_demandee(client, creneaux):
    du_jour = creneaux(jour=JOUR)
    creneaux(jour=VEILLE)
    creneaux(jour=LENDEMAIN)

    assert [c["id"] for c in consulter(client, JOUR).json()] == [du_jour]


def test_un_creneau_reserve_n_apparait_plus(client, creneaux):
    reserve = creneaux(debut="10:00")
    libre = creneaux(debut="12:00")
    assert client.post("/reservations", json={"joueur_id": 1, "creneau_id": reserve}).status_code == 201

    assert [c["id"] for c in consulter(client, JOUR).json()] == [libre]


def test_tri_par_heure_puis_terrain(client, creneaux):
    soir_t2 = creneaux("Terrain 2", debut="18:00")
    matin = creneaux("Terrain 1", debut="09:00")
    soir_t1 = creneaux("Terrain 1", debut="18:00")

    assert [c["id"] for c in consulter(client, JOUR).json()] == [matin, soir_t1, soir_t2]


def test_date_sans_creneau_renvoie_une_liste_vide(client, creneaux):
    creneaux(jour=LENDEMAIN)

    reponse = consulter(client, JOUR)

    assert reponse.status_code == 200
    assert reponse.json() == []


def test_date_invalide_renvoie_422(client):
    assert consulter(client, "08/12/2026").status_code == 422


def test_date_obligatoire(client):
    assert client.get("/creneaux").status_code == 422
