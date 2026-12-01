"""Tests unitaires de « Lister et filtrer les parties ouvertes » (#13) : PartieService isolé,
repository remplacé par un mock.

Chaque test correspond à un critère d'acceptation du ticket PB-13 / GitHub #13.
"""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app.services.partie_service import PartieService

MAINTENANT = datetime(2026, 12, 20, 10, 0)


def partie(id, date, heure_debut, niveau_min=3, niveau_max=5, places_libres=3):
    return {"id": id, "creneau_id": id, "organisateur_id": 1, "niveau_min": niveau_min,
            "niveau_max": niveau_max, "places_libres": places_libres, "statut": "OUVERTE",
            "terrain": "Terrain 1", "date": date, "heure_debut": heure_debut, "heure_fin": "23:00:00"}


@pytest.fixture
def service():
    service = PartieService(MagicMock())
    service.parties = MagicMock()
    return service


def test_renvoie_les_parties_ouvertes_avec_les_infos_du_creneau(service):
    service.parties.lister_ouvertes.return_value = [partie(1, "2026-12-21", "18:00:00", places_libres=2)]

    resultat = service.lister_ouvertes(None, MAINTENANT)

    assert resultat == [partie(1, "2026-12-21", "18:00:00", places_libres=2)]
    assert {"terrain", "date", "heure_debut", "places_libres", "niveau_min", "niveau_max"} <= resultat[0].keys()


def test_exclut_les_parties_a_moins_de_6_heures(service):
    service.parties.lister_ouvertes.return_value = [
        partie(1, "2026-12-20", "15:00:00"),   # dans 5 h : inscriptions fermées
        partie(2, "2026-12-20", "16:00:00"),   # pile 6 h : fermées (RG8)
        partie(3, "2026-12-20", "16:30:00"),   # dans 6 h 30 : listée
    ]

    resultat = service.lister_ouvertes(None, MAINTENANT)

    assert [p["id"] for p in resultat] == [3]


def test_transmet_le_niveau_au_repository(service):
    service.parties.lister_ouvertes.return_value = []

    service.lister_ouvertes(4, MAINTENANT)

    service.parties.lister_ouvertes.assert_called_once_with(4)


def test_sans_niveau_aucun_filtre(service):
    service.parties.lister_ouvertes.return_value = []

    service.lister_ouvertes(None, MAINTENANT)

    service.parties.lister_ouvertes.assert_called_once_with(None)


def test_garde_l_ordre_du_repository(service):
    service.parties.lister_ouvertes.return_value = [
        partie(5, "2026-12-21", "09:00:00"), partie(2, "2026-12-22", "18:00:00")]

    assert [p["id"] for p in service.lister_ouvertes(None, MAINTENANT)] == [5, 2]


def test_aucune_partie_renvoie_une_liste_vide(service):
    service.parties.lister_ouvertes.return_value = []

    assert service.lister_ouvertes(None, MAINTENANT) == []
