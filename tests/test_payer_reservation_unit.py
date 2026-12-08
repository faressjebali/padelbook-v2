"""Tests unitaires UC4 – Payer la réservation en ligne (ticket #2).

PaiementService isolé : repositories et système de paiement remplacés par des mocks.
"""
from unittest.mock import MagicMock

import pytest

from app.exceptions import (
    PaiementIndisponibleException, PaiementRefuseException, ReservationIntrouvableException,
    ReservationNonAutoriseeException, ReservationNonPayableException,
)
from app.services.paiement_service import PaiementService
from app.services.passerelle_paiement import ResultatPaiement, SystemePaiementIndisponible

JOUEUR, AUTRE = 1, 2


@pytest.fixture
def service():
    conn = MagicMock()
    conn.in_transaction = True
    passerelle = MagicMock()
    passerelle.debiter.return_value = ResultatPaiement(accepte=True, transaction_id="tx_1")
    service = PaiementService(conn, passerelle)
    service.reservations = MagicMock()
    service.creneaux = MagicMock()
    service.paiements = MagicMock()
    service.parties = MagicMock()
    service.parties.trouver_par_creneau.return_value = None     # #16 : pas de partie sur ce créneau
    service.reservations.trouver.return_value = {"id": 7, "joueur_id": JOUEUR, "creneau_id": 3,
                                                 "statut": "EN_ATTENTE_PAIEMENT"}
    service.reservations.changer_statut_si.return_value = True
    service.creneaux.trouver.return_value = {"id": 3, "prix": 40.0}
    service.paiements.enregistrer.return_value = 11
    service.paiements.trouver.return_value = {"id": 11, "statut": "ACCEPTE"}
    return service


def transitions(service):
    return [c.args[1:] for c in service.reservations.changer_statut_si.call_args_list]


def test_paiement_accepte_confirme_la_reservation(service):
    service.payer(7, JOUEUR, "tok_ok")

    service.passerelle.debiter.assert_called_once_with(40.0, "reservation-7", "tok_ok")
    assert transitions(service) == [("EN_ATTENTE_PAIEMENT", "PAIEMENT_EN_COURS"),
                                    ("PAIEMENT_EN_COURS", "CONFIRMEE")]
    service.paiements.enregistrer.assert_called_once_with(7, 40.0, "ACCEPTE", transaction_id="tx_1")


def test_paiement_refuse_annule_et_libere_le_creneau(service):
    service.passerelle.debiter.return_value = ResultatPaiement(accepte=False, motif="Fonds insuffisants")

    with pytest.raises(PaiementRefuseException):
        service.payer(7, JOUEUR, "tok_refuse")

    assert transitions(service)[-1] == ("PAIEMENT_EN_COURS", "ANNULEE")
    service.creneaux.liberer.assert_called_once_with(3)
    service.paiements.enregistrer.assert_called_once_with(7, 40.0, "REFUSE", motif="Fonds insuffisants")


def test_reservation_inexistante(service):
    service.reservations.trouver.return_value = None

    with pytest.raises(ReservationIntrouvableException):
        service.payer(7, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()


def test_seul_le_proprietaire_paie(service):
    with pytest.raises(ReservationNonAutoriseeException):
        service.payer(7, AUTRE, "tok_ok")
    service.passerelle.debiter.assert_not_called()


def test_reservation_pas_en_attente_n_appelle_pas_le_systeme_de_paiement(service):
    service.reservations.changer_statut_si.return_value = False   # déjà payée, annulée ou en cours

    with pytest.raises(ReservationNonPayableException):
        service.payer(7, JOUEUR, "tok_ok")
    service.passerelle.debiter.assert_not_called()
    service.conn.rollback.assert_called_once()


def test_systeme_indisponible_remet_en_attente(service):
    service.passerelle.debiter.side_effect = SystemePaiementIndisponible("délai dépassé")

    with pytest.raises(PaiementIndisponibleException):
        service.payer(7, JOUEUR, "tok_ok")

    assert transitions(service)[-1] == ("PAIEMENT_EN_COURS", "EN_ATTENTE_PAIEMENT")
    service.paiements.enregistrer.assert_not_called()


def test_erreur_inattendue_du_systeme_remet_en_attente(service):
    service.passerelle.debiter.side_effect = RuntimeError("bug du prestataire")

    with pytest.raises(RuntimeError):
        service.payer(7, JOUEUR, "tok_ok")
    assert transitions(service)[-1] == ("PAIEMENT_EN_COURS", "EN_ATTENTE_PAIEMENT")


def test_reservation_annulee_pendant_le_paiement(service):
    """UC5 pendant l'appel externe : le paiement accepté reste tracé, la réservation n'est pas confirmée."""
    service.reservations.changer_statut_si.side_effect = [True, False]

    with pytest.raises(ReservationNonPayableException):
        service.payer(7, JOUEUR, "tok_ok")
    service.paiements.enregistrer.assert_called_once()
