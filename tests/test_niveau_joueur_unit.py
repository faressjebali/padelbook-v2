"""Tests unitaires de UC9 – Gérer son niveau de jeu : JoueurService isolé, repository remplacé par un mock.

Chaque test correspond à une étape ou un alternatif de docs/fiche-parties-ouvertes.md.
"""
from unittest.mock import MagicMock

import pytest

from app.exceptions import JoueurIntrouvableException, NiveauInvalideException
from app.services.joueur_service import JoueurService


@pytest.fixture
def service():
    service = JoueurService(MagicMock())
    service.joueurs = MagicMock()
    service.joueurs.creer.return_value = 1
    service.joueurs.trouver.return_value = {"id": 1, "nom": "Sami", "niveau": 4}
    service.joueurs.changer_niveau.return_value = True
    return service


def test_nominal_inscrire_enregistre_le_joueur(service):
    joueur = service.inscrire("Sami", 4)

    service.joueurs.creer.assert_called_once_with("Sami", 4)
    assert joueur == {"id": 1, "nom": "Sami", "niveau": 4}


@pytest.mark.parametrize("niveau", [1, 7])
def test_inscrire_accepte_les_bornes(service, niveau):
    service.inscrire("Sami", niveau)

    service.joueurs.creer.assert_called_once_with("Sami", niveau)


@pytest.mark.parametrize("niveau", [0, 8, -1])
def test_A1_inscrire_niveau_hors_limites(service, niveau):
    with pytest.raises(NiveauInvalideException):
        service.inscrire("Sami", niveau)
    service.joueurs.creer.assert_not_called()


def test_nominal_changer_niveau(service):
    service.joueurs.trouver.return_value = {"id": 1, "nom": "Sami", "niveau": 6}

    joueur = service.changer_niveau(1, 6)

    service.joueurs.changer_niveau.assert_called_once_with(1, 6)
    assert joueur["niveau"] == 6


@pytest.mark.parametrize("niveau", [0, 8])
def test_A1_changer_niveau_hors_limites(service, niveau):
    with pytest.raises(NiveauInvalideException):
        service.changer_niveau(1, niveau)
    service.joueurs.changer_niveau.assert_not_called()


def test_changer_niveau_joueur_inexistant(service):
    service.joueurs.changer_niveau.return_value = False

    with pytest.raises(JoueurIntrouvableException):
        service.changer_niveau(999, 5)
