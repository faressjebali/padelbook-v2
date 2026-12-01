"""Tests unitaires de l'UC5 : Annuler une reservation (GitHub #4)."""

from unittest.mock import MagicMock

import pytest

from app.exceptions import (
    ReservationIntrouvableException,
    ReservationNonAutoriseeException,
    ReservationDejaAnnuleeException,
    ConflitReservationException,
)

from app.services.reservation_service import ReservationService


RESERVATION = {
    "id": 1,
    "joueur_id": 3,
    "creneau_id": 7,
    "statut": "EN_ATTENTE_PAIEMENT",
}


@pytest.fixture
def service():
    service = ReservationService(MagicMock())
    service.creneaux = MagicMock()
    service.reservations = MagicMock()
    return service


def test_nominal_annuler_reservation(service):
    """UC5 : annulation par le proprietaire."""

    service.reservations.trouver.side_effect = [
        RESERVATION.copy(),
        {**RESERVATION, "statut": "ANNULEE"},
    ]

    service.reservations.annuler.return_value = True
    service.creneaux.liberer.return_value = True

    reservation = service.annuler(
        reservation_id=1,
        joueur_id=3,
    )

    service.reservations.annuler.assert_called_once_with(1)
    service.creneaux.liberer.assert_called_once_with(7)

    service.conn.execute.assert_called_once_with(
        "BEGIN IMMEDIATE"
    )

    service.conn.commit.assert_called_once()
    service.conn.rollback.assert_not_called()

    assert reservation["statut"] == "ANNULEE"


def test_reservation_inexistante(service):
    """La reservation n'existe pas."""

    service.reservations.trouver.return_value = None

    with pytest.raises(ReservationIntrouvableException):
        service.annuler(reservation_id=999, joueur_id=3)

    service.reservations.annuler.assert_not_called()
    service.creneaux.liberer.assert_not_called()
    service.conn.commit.assert_not_called()
    service.conn.rollback.assert_called_once()


def test_annulation_non_autorisee(service):
    """Un joueur ne peut pas annuler la reservation d'un autre."""

    service.reservations.trouver.return_value = RESERVATION.copy()

    with pytest.raises(ReservationNonAutoriseeException):
        service.annuler(reservation_id=1, joueur_id=5)

    service.reservations.annuler.assert_not_called()
    service.creneaux.liberer.assert_not_called()
    service.conn.commit.assert_not_called()
    service.conn.rollback.assert_called_once()


def test_reservation_deja_annulee(service):
    """Une reservation annulee ne peut pas etre annulee deux fois."""

    service.reservations.trouver.return_value = {
        **RESERVATION,
        "statut": "ANNULEE",
    }

    with pytest.raises(ReservationDejaAnnuleeException):
        service.annuler(reservation_id=1, joueur_id=3)

    service.reservations.annuler.assert_not_called()
    service.creneaux.liberer.assert_not_called()
    service.conn.commit.assert_not_called()
    service.conn.rollback.assert_called_once()


def test_echec_liberation_creneau_rollback(service):
    """Si la liberation echoue, la transaction est annulee."""

    service.reservations.trouver.return_value = RESERVATION.copy()
    service.reservations.annuler.return_value = True
    service.creneaux.liberer.return_value = False

    with pytest.raises(ConflitReservationException):
        service.annuler(reservation_id=1, joueur_id=3)

    service.reservations.annuler.assert_called_once_with(1)
    service.creneaux.liberer.assert_called_once_with(7)

    service.conn.rollback.assert_called_once()
    service.conn.commit.assert_not_called()