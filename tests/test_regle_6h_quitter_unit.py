"""Tests unitaires de la règle des 6 heures et de « quitter une partie » (ticket #15).

PartieService isolé, repositories remplacés par des mocks. Créneau le 20/12/2026 à 18 h :
H-6 = 12 h, H-2 = 16 h.
"""
from datetime import datetime
from unittest.mock import MagicMock

import pytest

from app.exceptions import (
    ActionNonAutoriseeException, ChoixInvalideException, DecisionImpossibleException,
    InscriptionsFermeesException, NonInscritException, PartieIntrouvableException,
)
from app.services.partie_service import PartieService

CRENEAU = {"date": "2026-12-20", "heure_debut": "18:00:00"}
AVANT_H6 = datetime(2026, 12, 20, 10, 0)       # 8 h avant
ENTRE_H6_ET_H2 = datetime(2026, 12, 20, 13, 0)  # 5 h avant
APRES_H2 = datetime(2026, 12, 20, 16, 30)       # 1 h 30 avant
ORGANISATEUR, JOUEUR = 1, 9


@pytest.fixture
def service():
    service = PartieService(MagicMock())
    service.parties = MagicMock()
    service.creneaux = MagicMock()
    service.parties.trouver.return_value = {"id": 5, "creneau_id": 7, "organisateur_id": ORGANISATEUR,
                                            "places_libres": 1, "statut": "OUVERTE"}
    service.parties.participants.return_value = []
    service.parties.est_inscrit.return_value = True
    service.parties.liberer_place.return_value = True
    service.parties.paiement_commence.return_value = False      # #16 : aucune part payée
    service.parties.maintenir_si_ouverte.return_value = True
    service.parties.annuler_si_ouverte.return_value = True
    service.creneaux.trouver.return_value = CRENEAU
    return service


# --- Quitter une partie -------------------------------------------------------

def test_quitter_plus_de_6_heures_avant_libere_la_place(service):
    service.quitter(5, JOUEUR, AVANT_H6)

    service.conn.execute.assert_called_once_with("BEGIN IMMEDIATE")
    service.parties.liberer_place.assert_called_once_with(5, JOUEUR)
    service.conn.commit.assert_called_once()


def test_quitter_partie_inexistante(service):
    service.parties.trouver.return_value = None

    with pytest.raises(PartieIntrouvableException):
        service.quitter(5, JOUEUR, AVANT_H6)


def test_l_organisateur_ne_peut_pas_quitter_sa_partie(service):
    with pytest.raises(ActionNonAutoriseeException):
        service.quitter(5, ORGANISATEUR, AVANT_H6)
    service.parties.liberer_place.assert_not_called()


def test_quitter_apres_h6_est_refuse(service):
    with pytest.raises(InscriptionsFermeesException):
        service.quitter(5, JOUEUR, ENTRE_H6_ET_H2)
    service.parties.liberer_place.assert_not_called()


def test_quitter_exactement_a_h6_est_refuse(service):
    with pytest.raises(InscriptionsFermeesException):
        service.quitter(5, JOUEUR, datetime(2026, 12, 20, 12, 0))


def test_quitter_sans_etre_inscrit(service):
    service.parties.est_inscrit.return_value = False

    with pytest.raises(NonInscritException):
        service.quitter(5, JOUEUR, AVANT_H6)
    service.parties.liberer_place.assert_not_called()


def test_quitter_deux_fois_en_meme_temps_annule_la_transaction(service):
    """La 2e demande trouve la place déjà rendue : rollback, rien n'est modifié."""
    service.parties.liberer_place.return_value = False

    with pytest.raises(NonInscritException):
        service.quitter(5, JOUEUR, AVANT_H6)
    service.conn.rollback.assert_called_once()
    service.conn.commit.assert_not_called()


# --- Décision de l'organisateur à H-6 ---------------------------------------

def test_maintenir_apres_h6(service):
    service.decider(5, ORGANISATEUR, "MAINTENIR", ENTRE_H6_ET_H2)

    service.parties.maintenir_si_ouverte.assert_called_once_with(5)
    service.parties.annuler_si_ouverte.assert_not_called()
    service.conn.commit.assert_called_once()


def test_annuler_apres_h6(service):
    service.decider(5, ORGANISATEUR, "ANNULER", ENTRE_H6_ET_H2)

    service.parties.annuler_si_ouverte.assert_called_once_with(5)
    service.parties.maintenir_si_ouverte.assert_not_called()
    service.conn.commit.assert_called_once()


def test_seul_l_organisateur_decide(service):
    with pytest.raises(ActionNonAutoriseeException):
        service.decider(5, JOUEUR, "MAINTENIR", ENTRE_H6_ET_H2)
    service.parties.maintenir_si_ouverte.assert_not_called()


def test_decider_avant_h6_est_refuse(service):
    with pytest.raises(DecisionImpossibleException):
        service.decider(5, ORGANISATEUR, "ANNULER", AVANT_H6)
    service.parties.annuler_si_ouverte.assert_not_called()


def test_decider_apres_h2_est_refuse(service):
    with pytest.raises(DecisionImpossibleException):
        service.decider(5, ORGANISATEUR, "MAINTENIR", APRES_H2)


def test_decider_sur_partie_complete_ou_deja_decidee(service):
    service.parties.maintenir_si_ouverte.return_value = False

    with pytest.raises(DecisionImpossibleException):
        service.decider(5, ORGANISATEUR, "MAINTENIR", ENTRE_H6_ET_H2)
    service.conn.rollback.assert_called_once()


def test_decider_partie_inexistante(service):
    service.parties.trouver.return_value = None

    with pytest.raises(PartieIntrouvableException):
        service.decider(5, ORGANISATEUR, "MAINTENIR", ENTRE_H6_ET_H2)


def test_choix_invalide(service):
    with pytest.raises(ChoixInvalideException):
        service.decider(5, ORGANISATEUR, "REPORTER", ENTRE_H6_ET_H2)


# --- Annulation automatique à H-2 -------------------------------------------

def test_annulation_automatique_seulement_a_h2_ou_moins(service):
    service.parties.lister_ouvertes_avec_creneau.return_value = [
        {"id": 1, "date": "2026-12-20", "heure_debut": "18:00:00"},   # H-2 atteint à 16 h
        {"id": 2, "date": "2026-12-20", "heure_debut": "20:00:00"},   # H-2 = 18 h : pas encore
    ]

    annulees = service.annuler_parties_sans_decision(APRES_H2)

    assert annulees == [1]
    service.parties.annuler_si_ouverte.assert_called_once_with(1)


def test_annulation_automatique_ignore_une_partie_decidee_entre_temps(service):
    service.parties.lister_ouvertes_avec_creneau.return_value = [
        {"id": 1, "date": "2026-12-20", "heure_debut": "18:00:00"}]
    service.parties.annuler_si_ouverte.return_value = False

    assert service.annuler_parties_sans_decision(APRES_H2) == []
