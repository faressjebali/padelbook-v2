"""#16 – Partage du paiement en 4 (Mohamed Mehdi Frikha).

Une fois la partie COMPLETE (ou MAINTENUE, RG8), chaque joueur paie sa part du créneau
au lieu que l'organisateur paie tout (UC4). Quand toutes les parts sont payées,
la réservation de l'organisateur passe CONFIRMEE, comme après un paiement UC4.

Même déroulement en 3 temps que l'UC4, pour ne jamais verrouiller la base pendant l'appel externe :
1. transaction courte : vérifications + part EN_COURS (l'index unique empêche un double débit) ;
2. appel au système de paiement, hors transaction ;
3. transaction courte : part ACCEPTE (+ réservation CONFIRMEE si c'était la dernière)
   ou REFUSE (le joueur peut réessayer). Si le système ne répond pas, la part EN_COURS est effacée.
"""
import sqlite3

from app.exceptions import (
    NonInscritException, PaiementIndisponibleException, PartDejaPayeeException,
    PartieIntrouvableException, PartieNonPayableException, PartRefuseeException,
)
from app.repositories.creneau_repository import CreneauRepository
from app.repositories.part_paiement_repository import PartPaiementRepository
from app.repositories.partie_repository import PartieRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.passerelle_paiement import PasserellePaiement, SystemePaiementIndisponible

JOUEURS_PAR_PARTIE = 4                          # RG4
STATUTS_PAYABLES = ("COMPLETE", "MAINTENUE")    # on ne paie pas une partie qui peut encore être annulée
EN_ATTENTE = "EN_ATTENTE_PAIEMENT"
CONFIRMEE = "CONFIRMEE"


def repartir(prix: float, nb_participants: int) -> tuple[float, float]:
    """Retourne (part d'un joueur, part de l'organisateur).

    Chaque joueur paie le quart du prix, arrondi au centime inférieur. L'organisateur paie
    le reste : les centimes d'arrondi et, si la partie est MAINTENUE, les places restées vides (RG8).
    La somme des parts est toujours exactement le prix du créneau.
    """
    total = round(prix * 100)
    part = total // JOUEURS_PAR_PARTIE
    part_organisateur = total - part * (nb_participants - 1)
    return part / 100, part_organisateur / 100


class PartagePaiementService:
    def __init__(self, conn: sqlite3.Connection, passerelle: PasserellePaiement):
        self.conn = conn
        self.passerelle = passerelle
        self.parties = PartieRepository(conn)
        self.creneaux = CreneauRepository(conn)
        self.reservations = ReservationRepository(conn)
        self.parts = PartPaiementRepository(conn)

    def payer_part(self, partie_id: int, joueur_id: int, jeton_paiement: str) -> dict:
        """404 partie inconnue ou joueur non inscrit · 409 partie pas payable ou part déjà payée
        · 402 part refusée (on peut réessayer) · 503 système de paiement indisponible."""
        if self.parties.trouver(partie_id) is None:
            raise PartieIntrouvableException(partie_id)                           # 404

        # 1. Verrou : vérifications et part EN_COURS dans la même transaction.
        part_id, montant, reservation_id = self._transaction(lambda: self._commencer(partie_id, joueur_id))

        # 2. Appel externe, hors transaction.
        try:
            resultat = self.passerelle.debiter(
                montant, f"partie-{partie_id}-joueur-{joueur_id}", jeton_paiement)
        except SystemePaiementIndisponible as e:
            self._transaction(lambda: self.parts.supprimer(part_id))
            raise PaiementIndisponibleException(str(e)) from e                    # 503
        except Exception:
            self._transaction(lambda: self.parts.supprimer(part_id))
            raise

        # 3. Résultat.
        if not resultat.accepte:
            self._transaction(lambda: self.parts.refuser(part_id, resultat.motif))
            raise PartRefuseeException(partie_id, joueur_id, resultat.motif)      # 402

        def accepter():
            self.parts.accepter(part_id, resultat.transaction_id)
            if self.reservations.trouver(reservation_id)["statut"] != EN_ATTENTE:
                # Réservation annulée (UC5) pendant l'appel : la part payée reste tracée.
                self.conn.commit()
                raise PartieNonPayableException(
                    f"La réservation {reservation_id} a été annulée pendant le paiement "
                    f"(transaction {resultat.transaction_id} enregistrée)")
            if self.parts.nb_joueurs_sans_part_acceptee(partie_id) == 0:      # dernière part
                self.reservations.changer_statut_si(reservation_id, EN_ATTENTE, CONFIRMEE)
        self._transaction(accepter)
        return self.etat(partie_id)

    def etat(self, partie_id: int) -> dict:
        """Qui doit combien, qui a payé, et le reste à payer de la partie."""
        partie = self.parties.trouver(partie_id)
        if partie is None:
            raise PartieIntrouvableException(partie_id)                           # 404
        prix = self.creneaux.trouver(partie["creneau_id"])["prix"]
        joueurs = self.parties.participants(partie_id)
        part, part_organisateur = repartir(prix, len(joueurs))
        actives = {p["joueur_id"]: p for p in self.parts.actives(partie_id)}
        reservation = self._reservation_de(partie)

        parts = []
        for joueur in joueurs:
            organisateur = joueur["id"] == partie["organisateur_id"]
            payee = actives.get(joueur["id"])
            parts.append({
                "joueur_id": joueur["id"],
                "nom": joueur["nom"],
                "places": JOUEURS_PAR_PARTIE - len(joueurs) + 1 if organisateur else 1,
                "montant": part_organisateur if organisateur else part,
                "statut": payee["statut"] if payee else "A_PAYER",
                "transaction_id": payee["transaction_id"] if payee else None,
            })
        reste = sum(p["montant"] for p in parts if p["statut"] != "ACCEPTE")
        return {
            "partie_id": partie_id,
            "statut_partie": partie["statut"],
            "payable": partie["statut"] in STATUTS_PAYABLES,
            "prix": prix,
            "reservation": {"id": reservation["id"], "statut": reservation["statut"]} if reservation else None,
            "parts": parts,
            "reste_a_payer": round(reste, 2),
        }

    # --- outils -----------------------------------------------------------------

    def _commencer(self, partie_id: int, joueur_id: int) -> tuple[int, float, int]:
        """Appelée dans la transaction du verrou : relit l'état, puis enregistre la part EN_COURS."""
        partie = self.parties.trouver(partie_id)
        if not self.parties.est_inscrit(partie_id, joueur_id):
            raise NonInscritException(                                            # 404
                f"Le joueur {joueur_id} n'est pas inscrit à la partie {partie_id}")
        if partie["statut"] not in STATUTS_PAYABLES:
            raise PartieNonPayableException(                                      # 409
                f"La partie {partie_id} est {partie['statut']} : les parts se paient "
                f"une fois la partie COMPLETE (ou MAINTENUE)")
        reservation = self._reservation_de(partie)
        if reservation is None or reservation["statut"] != EN_ATTENTE:
            raise PartieNonPayableException(                                      # 409
                f"La réservation du créneau de la partie {partie_id} n'est plus en attente de paiement")

        prix = self.creneaux.trouver(partie["creneau_id"])["prix"]
        part, part_organisateur = repartir(prix, len(self.parties.participants(partie_id)))
        montant = part_organisateur if joueur_id == partie["organisateur_id"] else part
        try:
            part_id = self.parts.commencer(partie_id, joueur_id, montant)
        except sqlite3.IntegrityError:
            raise PartDejaPayeeException(                                         # 409
                f"La part du joueur {joueur_id} est déjà payée ou en cours de paiement")
        return part_id, montant, reservation["id"]

    def _reservation_de(self, partie):
        """La réservation active de l'organisateur sur le créneau de la partie, ou None."""
        reservation = self.reservations.trouver_par_creneau(partie["creneau_id"])
        if reservation is None or reservation["joueur_id"] != partie["organisateur_id"]:
            return None
        return reservation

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
