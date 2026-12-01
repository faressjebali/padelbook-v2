"""Tests unitaires de UC8 – Rejoindre une partie : PartieService isolé, repositories remplacés par des mocks.

Chaque test correspond à une étape ou un alternatif de docs/fiche-parties-ouvertes.md.
"""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app.exceptions import (
    DejaInscritException, InscriptionsFermeesException, NiveauIncompatibleException,
    PartieCompleteException, PartieIntrouvableException,
)
from app.services.partie_service import PartieService

MAINTENANT = datetime(2026, 12, 20, 10, 0)
CRENEAU = {"date": "2026-12-20", "heure_debut": "18:00:00"}   # dans 8 h : inscriptions ouvertes


@pytest.fixture
def service():
    service = PartieService(MagicMock())
    service.parties = MagicMock()
    service.creneaux = MagicMock()
    service.joueurs = MagicMock()
    service.parties.trouver.return_value = {"id": 1, "creneau_id": 7, "niveau_min": 3, "niveau_max": 5,
                                            "places_libres": 2, "statut": "OUVERTE"}
    service.parties.participants.return_value = []
    service.creneaux.trouver.return_value = CRENEAU
    service.joueurs.trouver.return_value = {"id": 9, "niveau": 4}
    service.parties.est_inscrit.return_value = False
    service.parties.prendre_place_si_libre.return_value = True
    return service


def test_nominal_le_joueur_prend_une_place(service):
    """Scénario nominal, étapes 3 à 7."""
    service.rejoindre(partie_id=1, joueur_id=9, maintenant=MAINTENANT)

    service.conn.execute.assert_called_once_with("BEGIN IMMEDIATE")
    service.parties.prendre_place_si_libre.assert_called_once_with(1)
    service.parties.ajouter_participant.assert_called_once_with(1, 9)
    service.conn.commit.assert_called_once()


def test_A1_partie_inexistante(service):
    service.parties.trouver.return_value = None

    with pytest.raises(PartieIntrouvableException):
        service.rejoindre(1, 9, MAINTENANT)
    service.parties.prendre_place_si_libre.assert_not_called()


def test_A2_inscriptions_fermees_a_moins_de_6_heures(service):
    with pytest.raises(InscriptionsFermeesException):
        service.rejoindre(1, 9, datetime(2026, 12, 20, 12, 30))
    service.parties.prendre_place_si_libre.assert_not_called()


def test_A3_niveau_incompatible(service):
    service.joueurs.trouver.return_value = {"id": 9, "niveau": 7}

    with pytest.raises(NiveauIncompatibleException):
        service.rejoindre(1, 9, MAINTENANT)
    service.parties.prendre_place_si_libre.assert_not_called()


def test_A4_joueur_deja_inscrit(service):
    service.parties.est_inscrit.return_value = True

    with pytest.raises(DejaInscritException):
        service.rejoindre(1, 9, MAINTENANT)
    service.parties.prendre_place_si_libre.assert_not_called()


def test_A5_partie_complete(service):
    service.parties.prendre_place_si_libre.return_value = False

    with pytest.raises(PartieCompleteException):
        service.rejoindre(1, 9, MAINTENANT)
    service.parties.ajouter_participant.assert_not_called()
    service.conn.rollback.assert_called_once()
    service.conn.commit.assert_not_called()
