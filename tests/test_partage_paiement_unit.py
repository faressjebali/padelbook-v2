"""Tests unitaires #16 – Partage du paiement en 4.

PartagePaiementService isolé : repositories et système de paiement remplacés par des mocks.
"""
import sqlite3
from unittest.mock import MagicMock

import pytest

from app.exceptions import (
    NonInscritException, PaiementIndisponibleException, PartDejaPayeeException,
    PartieIntrouvableException, PartieNonPayableException, PartRefuseeException,
)
from app.services.partage_paiement_service import PartagePaiementService, repartir
from app.services.passerelle_paiement import ResultatPaiement, SystemePaiementIndisponible

ORGANISATEUR, JOUEUR = 1, 2


# --- Répartition du prix ---------------------------------------------------------

@pytest.mark.parametrize("prix, nb_participants, attendu", [
    (40.0, 4, (10.0, 10.0)),     # partie COMPLETE : 4 parts égales
    (45.0, 4, (11.25, 11.25)),
    (50.1, 4, (12.52, 12.54)),   # 5010 c / 4 : l'organisateur paie les 2 centimes d'arrondi
    (40.0, 2, (10.0, 30.0)),     # MAINTENUE à 2 : l'organisateur paie aussi les 2 places vides
    (40.0, 1, (10.0, 40.0)),     # MAINTENUE seul : il paie tout
])
def test_repartir(prix, nb_participants, attendu):
    part, part_organisateur = repartir(prix, nb_participants)

    assert (part, part_organisateur) == attendu
    assert round(part * (nb_participants - 1) + part_organisateur, 2) == prix   # la somme tombe juste


# --- Paiement d'une part -----------------------------------------------------------

@pytest.fixture
def service():
    conn = MagicMock()
    conn.in_transaction = True
    passerelle = MagicMock()
    passerelle.debiter.return_value = ResultatPaiement(accepte=True, transaction_id="tx_1")
    service = PartagePaiementService(conn, passerelle)
    service.parties = MagicMock()
    service.creneaux = MagicMock()
    service.reservations = MagicMock()
    service.parts = MagicMock()
    service.parties.trouver.return_value = {"id": 5, "creneau_id": 3, "organisateur_id": ORGANISATEUR,
                                            "statut": "COMPLETE"}
    service.parties.est_inscrit.return_value = True
    service.parties.participants.return_value = [{"id": i, "nom": f"J{i}"} for i in (1, 2, 3, 4)]
    service.creneaux.trouver.return_value = {"id": 3, "prix": 40.0}
    service.reservations.trouver_par_creneau.return_value = {"id": 7, "joueur_id": ORGANISATEUR,
                                                             "statut": "EN_ATTENTE_PAIEMENT"}
    service.reservations.trouver.return_value = {"id": 7, "statut": "EN_ATTENTE_PAIEMENT"}
    service.parts.commencer.return_value = 11
    service.parts.actives.return_value = []
    service.parts.nb_joueurs_sans_part_acceptee.return_value = 2
    return service


def test_part_acceptee(service):
    service.payer_part(5, JOUEUR, "tok_ok")

    service.parts.commencer.assert_called_once_with(5, JOUEUR, 10.0)
    service.passerelle.debiter.assert_called_once_with(10.0, "partie-5-joueur-2", "tok_ok")
    service.parts.accepter.assert_called_once_with(11, "tx_1")
    service.reservations.changer_statut_si.assert_not_called()          # il reste des parts


def test_la_derniere_part_confirme_la_reservation(service):
    service.parts.nb_joueurs_sans_part_acceptee.return_value = 0

    service.payer_part(5, JOUEUR, "tok_ok")

    service.reservations.changer_statut_si.assert_called_once_with(7, "EN_ATTENTE_PAIEMENT", "CONFIRMEE")


def test_part_refusee_est_tracee_sans_rien_annuler(service):
    service.passerelle.debiter.return_value = ResultatPaiement(accepte=False, motif="Fonds insuffisants")

    with pytest.raises(PartRefuseeException):
        service.payer_part(5, JOUEUR, "tok_refuse")

    service.parts.refuser.assert_called_once_with(11, "Fonds insuffisants")
    service.reservations.changer_statut_si.assert_not_called()


@pytest.mark.parametrize("erreur, attendue", [
    (SystemePaiementIndisponible("délai dépassé"), PaiementIndisponibleException),
    (RuntimeError("bug du prestataire"), RuntimeError),
])
def test_sans_reponse_du_systeme_la_part_en_cours_est_effacee(service, erreur, attendue):
    service.passerelle.debiter.side_effect = erreur

    with pytest.raises(attendue):
        service.payer_part(5, JOUEUR, "tok_ok")

    service.parts.supprimer.assert_called_once_with(11)
    service.parts.accepter.assert_not_called()


def test_partie_inexistante(service):
    service.parties.trouver.return_value = None

    with pytest.raises(PartieIntrouvableException):
        service.payer_part(5, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()


def test_joueur_non_inscrit(service):
    service.parties.est_inscrit.return_value = False

    with pytest.raises(NonInscritException):
        service.payer_part(5, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()


@pytest.mark.parametrize("statut", ["OUVERTE", "ANNULEE"])
def test_partie_ni_complete_ni_maintenue(service, statut):
    service.parties.trouver.return_value = {**service.parties.trouver.return_value, "statut": statut}

    with pytest.raises(PartieNonPayableException):
        service.payer_part(5, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()
    service.conn.rollback.assert_called_once()


@pytest.mark.parametrize("reservation", [
    None,                                                                    # annulée (UC5)
    {"id": 7, "joueur_id": ORGANISATEUR, "statut": "CONFIRMEE"},             # déjà payée
    {"id": 8, "joueur_id": 99, "statut": "EN_ATTENTE_PAIEMENT"},             # créneau repris par un autre
])
def test_reservation_plus_en_attente(service, reservation):
    service.reservations.trouver_par_creneau.return_value = reservation

    with pytest.raises(PartieNonPayableException):
        service.payer_part(5, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()


def test_part_deja_payee_ou_en_cours(service):
    service.parts.commencer.side_effect = sqlite3.IntegrityError("idx_part_active")

    with pytest.raises(PartDejaPayeeException):
        service.payer_part(5, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()


def test_l_organisateur_d_une_partie_maintenue_paie_les_places_vides(service):
    service.parties.trouver.return_value = {**service.parties.trouver.return_value, "statut": "MAINTENUE"}
    service.parties.participants.return_value = [{"id": 1, "nom": "J1"}, {"id": 2, "nom": "J2"}]

    service.payer_part(5, ORGANISATEUR, "tok_ok")

    service.parts.commencer.assert_called_once_with(5, ORGANISATEUR, 30.0)


def test_reservation_annulee_pendant_le_paiement(service):
    """UC5 pendant l'appel externe : la part payée reste tracée, rien n'est confirmé."""
    service.reservations.trouver.return_value = {"id": 7, "statut": "ANNULEE"}

    with pytest.raises(PartieNonPayableException):
        service.payer_part(5, JOUEUR, "tok_ok")
    service.parts.accepter.assert_called_once_with(11, "tx_1")
    service.reservations.changer_statut_si.assert_not_called()
