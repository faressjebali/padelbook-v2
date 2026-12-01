"""Tests du socle des parties ouvertes : tables, repositories, règles partagées et routes."""
from datetime import datetime

from app.repositories.partie_repository import PartieRepository
from app.services.partie_service import PartieService


def test_une_partie_creee_est_ouverte_avec_3_places(conn, creer_partie):
    partie_id, organisateur_id = creer_partie()

    partie = PartieRepository(conn).trouver(partie_id)
    assert partie["statut"] == "OUVERTE"
    assert partie["places_libres"] == 3
    assert PartieRepository(conn).est_inscrit(partie_id, organisateur_id)


def test_details_liste_les_joueurs(conn, creer_partie):
    partie_id, organisateur_id = creer_partie()

    details = PartieService(conn).details(partie_id)
    assert [j["id"] for j in details["joueurs"]] == [organisateur_id]


def test_RG8_inscriptions_fermees_a_moins_de_6_heures(conn):
    service = PartieService(conn)
    creneau = {"date": "2026-12-20", "heure_debut": "18:00:00"}

    assert not service.inscriptions_fermees(creneau, datetime(2026, 12, 20, 11, 59))
    assert service.inscriptions_fermees(creneau, datetime(2026, 12, 20, 12, 0))


def test_RG5_niveau_compatible():
    partie = {"niveau_min": 3, "niveau_max": 5}

    assert PartieService.niveau_compatible(3, partie)
    assert PartieService.niveau_compatible(5, partie)
    assert not PartieService.niveau_compatible(2, partie)
    assert not PartieService.niveau_compatible(6, partie)


def test_voir_une_partie(client, creer_partie):
    partie_id, _ = creer_partie()

    reponse = client.get(f"/parties/{partie_id}")
    assert reponse.status_code == 200
    assert len(reponse.json()["joueurs"]) == 1


def test_voir_une_partie_inexistante_renvoie_404(client):
    assert client.get("/parties/999").status_code == 404
