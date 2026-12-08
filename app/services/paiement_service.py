"""UC4 – Payer la réservation en ligne (Khalil Chikhaoui).

Déroulement en 3 temps, pour ne jamais garder la base verrouillée pendant l'appel externe :
1. transaction courte : EN_ATTENTE_PAIEMENT -> PAIEMENT_EN_COURS (un seul paiement à la fois) ;
2. appel au système de paiement, hors transaction ;
3. transaction courte : trace du paiement, puis CONFIRMEE (accepté)
   ou ANNULEE + créneau LIBRE (refusé). Si le système ne répond pas, retour à EN_ATTENTE_PAIEMENT.
"""
import sqlite3

from app.exceptions import (
    PaiementIndisponibleException, PaiementRefuseException, ReservationIntrouvableException,
    ReservationNonAutoriseeException, ReservationNonPayableException,
)
from app.repositories.creneau_repository import CreneauRepository
from app.repositories.paiement_repository import PaiementRepository
from app.repositories.partie_repository import PartieRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.passerelle_paiement import PasserellePaiement, SystemePaiementIndisponible

EN_ATTENTE = "EN_ATTENTE_PAIEMENT"
EN_COURS = "PAIEMENT_EN_COURS"


class PaiementService:
    def __init__(self, conn: sqlite3.Connection, passerelle: PasserellePaiement):
        self.conn = conn
        self.passerelle = passerelle
        self.reservations = ReservationRepository(conn)
        self.creneaux = CreneauRepository(conn)
        self.paiements = PaiementRepository(conn)
        self.parties = PartieRepository(conn)

    def payer(self, reservation_id: int, joueur_id: int, jeton_paiement: str) -> dict:
        """404 réservation inconnue · 403 pas le propriétaire · 409 pas EN_ATTENTE_PAIEMENT
        · 402 paiement refusé (réservation annulée) · 503 système de paiement indisponible."""
        reservation = self.reservations.trouver(reservation_id)
        if reservation is None:
            raise ReservationIntrouvableException(reservation_id)                 # 404
        if reservation["joueur_id"] != joueur_id:
            raise ReservationNonAutoriseeException(                               # 403
                "Seul le joueur qui a réservé peut payer cette réservation")
        montant = self.creneaux.trouver(reservation["creneau_id"])["prix"]

        # 1. Verrou : un seul paiement à la fois pour cette réservation.
        def verrouiller():
            self._refuser_si_partie(reservation["creneau_id"])
            self._exiger(self.reservations.changer_statut_si(reservation_id, EN_ATTENTE, EN_COURS), reservation_id)
        self._transaction(verrouiller)

        # 2. Appel externe, hors transaction.
        try:
            resultat = self.passerelle.debiter(montant, f"reservation-{reservation_id}", jeton_paiement)
        except SystemePaiementIndisponible as e:
            self._transaction(lambda: self.reservations.changer_statut_si(reservation_id, EN_COURS, EN_ATTENTE))
            raise PaiementIndisponibleException(str(e)) from e                    # 503
        except Exception:
            self._transaction(lambda: self.reservations.changer_statut_si(reservation_id, EN_COURS, EN_ATTENTE))
            raise

        # 3. Résultat.
        if resultat.accepte:
            def confirmer():
                paiement_id = self.paiements.enregistrer(
                    reservation_id, montant, "ACCEPTE", transaction_id=resultat.transaction_id)
                if not self.reservations.changer_statut_si(reservation_id, EN_COURS, "CONFIRMEE"):
                    # Réservation annulée (UC5) pendant l'appel : le paiement reste tracé.
                    self.conn.commit()
                    raise ReservationNonPayableException(
                        f"La réservation {reservation_id} a été annulée pendant le paiement "
                        f"(transaction {resultat.transaction_id} enregistrée)")
                return paiement_id
            paiement_id = self._transaction(confirmer)
            return self._recapitulatif(reservation_id, paiement_id)

        def refuser():
            self.paiements.enregistrer(reservation_id, montant, "REFUSE", motif=resultat.motif)
            if self.reservations.changer_statut_si(reservation_id, EN_COURS, "ANNULEE"):
                self.creneaux.liberer(reservation["creneau_id"])
        self._transaction(refuser)
        raise PaiementRefuseException(reservation_id, resultat.motif)              # 402

    # --- outils -----------------------------------------------------------------

    def _transaction(self, action):
        try:
            self.conn.execute("BEGIN IMMEDIATE")
            resultat = action()
            self.conn.commit()
            return resultat
        except Exception:
            if self.conn.in_transaction:
                self.conn.rollback()
            raise

    def _refuser_si_partie(self, creneau_id: int) -> None:
        """#16 : sur une partie ouverte, chaque joueur paie sa part ; l'organisateur ne paie pas tout."""
        partie = self.parties.trouver_par_creneau(creneau_id)
        if partie is not None and partie["statut"] != "ANNULEE":
            raise ReservationNonPayableException(                                 # 409
                f"Une partie est ouverte sur ce créneau : chaque joueur paie sa part "
                f"(POST /parties/{partie['id']}/paiement)")

    @staticmethod
    def _exiger(ok: bool, reservation_id: int) -> None:
        if not ok:
            raise ReservationNonPayableException(                                 # 409
                f"La réservation {reservation_id} n'est pas en attente de paiement")

    def _recapitulatif(self, reservation_id: int, paiement_id: int) -> dict:
        reservation = dict(self.reservations.trouver(reservation_id))
        reservation["paiement"] = dict(self.paiements.trouver(paiement_id))
        return reservation
