"""Tests d'intégration de UC7 – Ouvrir une partie : HTTP -> service -> base SQLite."""
import pytest

from app.repositories.creneau_repository import CreneauRepository
from app.repositories.reservation_repository import ReservationRepository


@pytest.fixture
def reserver(conn):
    """reserver(joueur_id, creneau_id) : le joueur a réservé le créneau (comme après UC3)."""
    def _reserver(joueur_id: int, creneau_id: int):
        CreneauRepository(conn).bloquer_si_libre(creneau_id)
        ReservationRepository(conn).creer(joueur_id, creneau_id, "EN_ATTENTE_PAIEMENT")
    return _reserver


def ouvrir(client, organisateur_id, creneau_id, niveau_min=3, niveau_max=5):
    return client.post("/parties", json={"organisateur_id": organisateur_id, "creneau_id": creneau_id,
                                         "niveau_min": niveau_min, "niveau_max": niveau_max})


def test_ouvrir_une_partie_renvoie_201(client, creer_joueur, creer_creneau, reserver):
    ala = creer_joueur("Ala", 4)
    creneau = creer_creneau(48)
    reserver(ala, creneau)

    reponse = ouvrir(client, ala, creneau)

    assert reponse.status_code == 201
    partie = reponse.json()
    assert partie["statut"] == "OUVERTE"
    assert partie["places_libres"] == 3
    assert partie["organisateur_id"] == ala
    assert partie["niveau_min"] == 3 and partie["niveau_max"] == 5
    assert [j["id"] for j in partie["joueurs"]] == [ala]


def test_la_partie_ouverte_est_consultable_et_listee(client, creer_joueur, creer_creneau, reserver):
    ala = creer_joueur("Ala", 4)
    creneau = creer_creneau(48)
    reserver(ala, creneau)
    partie_id = ouvrir(client, ala, creneau).json()["id"]

    assert client.get(f"/parties/{partie_id}").status_code == 200
    assert [p["id"] for p in client.get("/parties").json()] == [partie_id]


def test_creneau_reserve_par_un_autre_joueur_renvoie_403(client, creer_joueur, creer_creneau, reserver):
    ala, sami = creer_joueur("Ala", 4), creer_joueur("Sami", 4)
    creneau = creer_creneau(48)
    reserver(sami, creneau)

    assert ouvrir(client, ala, creneau).status_code == 403


def test_creneau_non_reserve_renvoie_403(client, creer_joueur, creer_creneau):
    ala = creer_joueur("Ala", 4)

    assert ouvrir(client, ala, creer_creneau(48)).status_code == 403


def test_partie_deja_ouverte_renvoie_409(client, creer_joueur, creer_creneau, reserver):
    ala = creer_joueur("Ala", 4)
    creneau = creer_creneau(48)
    reserver(ala, creneau)
    assert ouvrir(client, ala, creneau).status_code == 201

    assert ouvrir(client, ala, creneau).status_code == 409


@pytest.mark.parametrize("niveau_min, niveau_max", [(0, 5), (3, 8), (5, 3)])
def test_niveaux_invalides_renvoient_422(client, creer_joueur, creer_creneau, reserver, niveau_min, niveau_max):
    ala = creer_joueur("Ala", 4)
    creneau = creer_creneau(48)
    reserver(ala, creneau)

    assert ouvrir(client, ala, creneau, niveau_min, niveau_max).status_code == 422


def test_moins_de_6_heures_avant_le_creneau_renvoie_409(client, creer_joueur, creer_creneau, reserver):
    ala = creer_joueur("Ala", 4)
    creneau = creer_creneau(3)       # le créneau commence dans 3 h
    reserver(ala, creneau)

    assert ouvrir(client, ala, creneau).status_code == 409


def test_creneau_inexistant_renvoie_404(client, creer_joueur):
    ala = creer_joueur("Ala", 4)

    assert ouvrir(client, ala, 999).status_code == 404


def test_joueur_inexistant_renvoie_404(client, creer_creneau):
    assert ouvrir(client, 999, creer_creneau(48)).status_code == 404