"""Tests unitaires de l'UC2 – Consulter les disponibilités : CreneauService isolé,
repository remplacé par un mock. Un test par critère d'acceptation (PB-5 / GitHub #3)."""
from datetime import date
from unittest.mock import MagicMock

import pytest

from app.services.creneau_service import CreneauService

JOUR = date(2026, 12, 8)


def creneau(id, terrain="Terrain 1", heure_debut="18:00", heure_fin="19:30", prix=40.0):
    return {"id": id, "terrain": terrain, "date": "2026-12-08",
            "heure_debut": heure_debut, "heure_fin": heure_fin, "prix": prix}


@pytest.fixture
def service():
    service = CreneauService(MagicMock())
    service.creneaux = MagicMock()
    return service


def test_demande_les_creneaux_libres_de_la_date_au_format_iso(service):
    service.creneaux.lister_libres.return_value = []

    service.consulter_disponibilites(JOUR)

    service.creneaux.lister_libres.assert_called_once_with("2026-12-08")


def test_chaque_creneau_indique_terrain_heures_et_prix(service):
    service.creneaux.lister_libres.return_value = [creneau(1, "Terrain 2", "10:00", "11:30", 35.0)]

    resultat = service.consulter_disponibilites(JOUR)

    assert resultat == [creneau(1, "Terrain 2", "10:00", "11:30", 35.0)]
    assert {"terrain", "heure_debut", "heure_fin", "prix"} <= resultat[0].keys()


def test_garde_l_ordre_du_repository(service):
    service.creneaux.lister_libres.return_value = [creneau(3, heure_debut="09:00"), creneau(1, heure_debut="18:00")]

    assert [c["id"] for c in service.consulter_disponibilites(JOUR)] == [3, 1]


def test_date_sans_creneau_renvoie_une_liste_vide(service):
    service.creneaux.lister_libres.return_value = []

    assert service.consulter_disponibilites(JOUR) == []
