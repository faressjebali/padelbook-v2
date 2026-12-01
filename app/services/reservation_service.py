"""Logique métier de l'UC3 - Réserver un créneau."""
import sqlite3
from datetime import datetime

from app.exceptions import ConflitReservationException, CreneauIntrouvableException, CreneauPasseException
from app.repositories.creneau_repository import CreneauRepository
from app.repositories.reservation_repository import ReservationRepository
from app.exceptions import (
    ReservationIntrouvableException,
    ReservationNonAutoriseeException,
    ReservationDejaAnnuleeException,
)


class ReservationService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.creneaux = CreneauRepository(conn)
        self.reservations = ReservationRepository(conn)

    def reserver(self, joueur_id: int, creneau_id: int, maintenant: datetime | None = None) -> dict:
        creneau = self.creneaux.trouver(creneau_id)
        if creneau is None:
            raise CreneauIntrouvableException(creneau_id)
        if self.est_commence(creneau, maintenant or datetime.now()):     # Bug #20
            raise CreneauPasseException(creneau_id)

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            if not self.creneaux.bloquer_si_libre(creneau_id):
                raise ConflitReservationException(creneau_id)
            reservation_id = self.reservations.creer(joueur_id, creneau_id, "EN_ATTENTE_PAIEMENT")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        return dict(self.reservations.trouver(reservation_id))

    @staticmethod
    def est_commence(creneau, maintenant: datetime) -> bool:
        """Bug #20 : un créneau dont l'heure de début est atteinte ne peut plus être réservé."""
        return maintenant >= datetime.fromisoformat(f"{creneau['date']}T{creneau['heure_debut']}")

    def annuler(self, reservation_id: int, joueur_id: int) -> dict:
        """UC5 : annuler une réservation sans remboursement (RG3)."""

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            reservation = self.reservations.trouver(reservation_id)

            if reservation is None:
                raise ReservationIntrouvableException(reservation_id)

            if reservation["joueur_id"] != joueur_id:
                raise ReservationNonAutoriseeException(
                    "Seul le propriétaire peut annuler cette réservation"
                )

            if reservation["statut"] == "ANNULEE":
                raise ReservationDejaAnnuleeException(reservation_id)

            self.reservations.annuler(reservation_id)

            if not self.creneaux.liberer(reservation["creneau_id"]):
                raise ConflitReservationException(
                    reservation["creneau_id"]
                )

            self.conn.commit()

        except Exception:
            self.conn.rollback()
            raise

        return dict(self.reservations.trouver(reservation_id))
