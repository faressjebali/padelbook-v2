"""Logique métier des parties ouvertes (UC7, UC8) – règles RG4 à RG8.

Voir docs/fiche-parties-ouvertes.md. Les règles partagées (RG5, RG8) sont dans le
socle ; chaque User Story a sa méthode, à implémenter par son responsable.
"""
import sqlite3
from datetime import datetime, timedelta

from app.exceptions import (
    ActionNonAutoriseeException, ChoixInvalideException, CompositionFigeeException,
    DecisionImpossibleException, ReservationDejaPayeeException,
    DejaInscritException, InscriptionsFermeesException, JoueurIntrouvableException,
    NiveauIncompatibleException, NiveauInvalideException, NonInscritException,
    PartieCompleteException, PartieDejaOuverteException, PartieIntrouvableException,
    ReservationNonAutoriseeException,
)
from app.repositories.creneau_repository import CreneauRepository
from app.repositories.joueur_repository import JoueurRepository
from app.repositories.partie_repository import PartieRepository
from app.repositories.reservation_repository import ReservationRepository
from app.services.joueur_service import JoueurService
from app.exceptions import CreneauIntrouvableException

OUVERTE = "OUVERTE"
COMPLETE = "COMPLETE"
MAINTENUE = "MAINTENUE"
ANNULEE = "ANNULEE"

DELAI_FERMETURE = timedelta(hours=6)          # RG8 : inscriptions fermées 6 h avant
DELAI_ANNULATION_AUTO = timedelta(hours=2)    # RG8 : sans décision, annulation 2 h avant


class PartieService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.parties = PartieRepository(conn)
        self.creneaux = CreneauRepository(conn)
        self.joueurs = JoueurRepository(conn)
        self.reservations = ReservationRepository(conn)

    # --- Règles partagées (socle) ---------------------------------------------

    @staticmethod
    def debut_creneau(creneau) -> datetime:
        return datetime.fromisoformat(f"{creneau['date']}T{creneau['heure_debut']}")

    def inscriptions_fermees(self, creneau, maintenant: datetime) -> bool:
        """RG8 : à moins de 6 heures du créneau, plus d'inscription ni de désinscription."""
        return maintenant >= self.debut_creneau(creneau) - DELAI_FERMETURE

    @staticmethod
    def niveau_compatible(niveau: int, partie) -> bool:
        """RG5 : le niveau du joueur est dans la fourchette de la partie."""
        return partie["niveau_min"] <= niveau <= partie["niveau_max"]

    def details(self, partie_id: int) -> dict:
        """La partie et la liste de ses joueurs, prête à être renvoyée par l'API."""
        partie = dict(self.parties.trouver(partie_id))
        partie["joueurs"] = [dict(j) for j in self.parties.participants(partie_id)]
        return partie

    # --- User Stories ----------------------------------------------------------

    def ouvrir_partie(self, organisateur_id: int, creneau_id: int,
                      niveau_min: int, niveau_max: int, maintenant: datetime) -> dict:
        """US UC7 – Ala Bouzidi."""
        self.verifier_niveaux(niveau_min, niveau_max)                        # 422
        creneau = self.creneaux.trouver(creneau_id)
        if creneau is None:
            raise CreneauIntrouvableException(creneau_id)                    # 404
        if self.joueurs.trouver(organisateur_id) is None:
            raise JoueurIntrouvableException(organisateur_id)                # 404
        reservation = self.reservations.trouver_par_creneau(creneau_id)
        if reservation is None or reservation["joueur_id"] != organisateur_id:
            raise ReservationNonAutoriseeException(                          # 403
                f"Le créneau {creneau_id} n'est pas réservé par le joueur {organisateur_id}")
        if self.parties.trouver_par_creneau(creneau_id) is not None:         # 409
            raise PartieDejaOuverteException(f"Une partie est déjà ouverte sur le créneau {creneau_id}")
        if self.inscriptions_fermees(creneau, maintenant):                   # 409 (moins de 6 h)
            raise InscriptionsFermeesException("Impossible d'ouvrir une partie à moins de 6 heures du créneau")

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            # #16 : relu dans la transaction, pour ne pas croiser un paiement UC4 qui démarre.
            reservation = self.reservations.trouver_par_creneau(creneau_id)
            if reservation is not None and reservation["statut"] != "EN_ATTENTE_PAIEMENT":   # 409
                raise ReservationDejaPayeeException(
                    f"La réservation du créneau {creneau_id} est déjà payée (ou en cours de paiement) : "
                    "impossible d'y ouvrir une partie, les places seraient payées deux fois")
            partie_id = self.parties.creer(creneau_id, organisateur_id, niveau_min, niveau_max)
            self.parties.ajouter_participant(partie_id, organisateur_id)     # l'organisateur = 1er joueur
            self.conn.commit()
        except sqlite3.IntegrityError:
            # Deux ouvertures en même temps sur le même créneau : la base refuse la 2e.
            self.conn.rollback()
            raise PartieDejaOuverteException(f"Une partie est déjà ouverte sur le créneau {creneau_id}")
        except Exception:
            self.conn.rollback()
            raise

        return self.details(partie_id)

    @staticmethod
    def verifier_niveaux(niveau_min: int, niveau_max: int) -> None:
        """Chaque niveau entre 1 et 7, et minimum <= maximum."""
        JoueurService.verifier_niveau(niveau_min)
        JoueurService.verifier_niveau(niveau_max)
        if niveau_min > niveau_max:
            raise NiveauInvalideException(
                f"Niveau minimum {niveau_min} supérieur au niveau maximum {niveau_max}")

    def rejoindre(self, partie_id: int, joueur_id: int, maintenant: datetime) -> dict:
        """US UC8 – Fares Jebali. Scénario nominal et alternatifs A1–A5 de la fiche."""
        partie = self.parties.trouver(partie_id)
        if partie is None:                                                   # A1
            raise PartieIntrouvableException(partie_id)
        if self.inscriptions_fermees(self.creneaux.trouver(partie["creneau_id"]), maintenant):
            raise InscriptionsFermeesException("Inscriptions fermées : moins de 6 heures avant le créneau")  # A2
        joueur = self.joueurs.trouver(joueur_id)
        if joueur is None:
            raise JoueurIntrouvableException(joueur_id)
        if not self.niveau_compatible(joueur["niveau"], partie):             # A3
            raise NiveauIncompatibleException(
                f"Niveau {joueur['niveau']} hors de la fourchette {partie['niveau_min']}-{partie['niveau_max']}")
        if self.parties.est_inscrit(partie_id, joueur_id):                   # A4
            raise DejaInscritException(f"Le joueur {joueur_id} est déjà inscrit à cette partie")

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            if not self.parties.prendre_place_si_libre(partie_id):          # A5 (RG7)
                raise PartieCompleteException(f"La partie {partie_id} est complète")
            self.parties.ajouter_participant(partie_id, joueur_id)
            self.conn.commit()
        except sqlite3.IntegrityError:
            # Le même joueur a envoyé deux demandes en même temps : la contrainte UNIQUE tranche.
            self.conn.rollback()
            raise DejaInscritException(f"Le joueur {joueur_id} est déjà inscrit à cette partie")
        except Exception:
            self.conn.rollback()
            raise

        return self.details(partie_id)

    def lister_ouvertes(self, niveau: int | None, maintenant: datetime) -> list[dict]:
        """US Lister et filtrer – Rayen Guedri. Parties encore ouvertes aux inscriptions.

        Seules les parties OUVERTE à plus de 6 h du créneau (RG8) sont renvoyées,
        filtrées sur le niveau du joueur si `niveau` est donné (RG5), triées par date de créneau.
        """
        return [dict(partie) for partie in self.parties.lister_ouvertes(niveau)
                if not self.inscriptions_fermees(partie, maintenant)]

    def quitter(self, partie_id: int, joueur_id: int, maintenant: datetime) -> dict:
        """US Quitter une partie – Khalil Chikhaoui. Interdit à l'organisateur et après H-6.

        404 partie inexistante ou joueur non inscrit · 403 organisateur · 409 après H-6.
        La place est rendue ; une partie COMPLETE redevient OUVERTE.
        """
        partie = self.parties.trouver(partie_id)
        if partie is None:
            raise PartieIntrouvableException(partie_id)                          # 404
        if partie["organisateur_id"] == joueur_id:
            raise ActionNonAutoriseeException(                                   # 403
                "L'organisateur ne peut pas quitter sa propre partie")
        if self.inscriptions_fermees(self.creneaux.trouver(partie["creneau_id"]), maintenant):
            raise InscriptionsFermeesException(                                  # 409 (RG8)
                "Désinscriptions fermées : moins de 6 heures avant le créneau")
        if not self.parties.est_inscrit(partie_id, joueur_id):
            raise NonInscritException(                                           # 404
                f"Le joueur {joueur_id} n'est pas inscrit à la partie {partie_id}")

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            if self.parties.paiement_commence(partie_id):                       # 409 (#16)
                raise CompositionFigeeException(
                    "Le paiement des parts a commencé : plus personne ne peut quitter la partie")
            if not self.parties.liberer_place(partie_id, joueur_id):
                # Le joueur a quitté entre-temps (double clic) : rien n'est modifié.
                raise NonInscritException(
                    f"Le joueur {joueur_id} n'est pas inscrit à la partie {partie_id}")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        return self.details(partie_id)

    def decider(self, partie_id: int, organisateur_id: int, choix: str, maintenant: datetime) -> dict:
        """US Règle des 6 heures – Khalil Chikhaoui. choix = 'MAINTENIR' ou 'ANNULER'.

        Possible seulement entre H-6 et H-2, sur une partie encore OUVERTE (donc incomplète).
        404 partie inexistante · 403 pas l'organisateur · 409 hors délai ou déjà décidée · 422 choix invalide.
        """
        if choix not in ("MAINTENIR", "ANNULER"):
            raise ChoixInvalideException(f"Choix {choix!r} invalide : MAINTENIR ou ANNULER")  # 422
        partie = self.parties.trouver(partie_id)
        if partie is None:
            raise PartieIntrouvableException(partie_id)                          # 404
        if partie["organisateur_id"] != organisateur_id:
            raise ActionNonAutoriseeException(                                   # 403
                "Seul l'organisateur peut maintenir ou annuler la partie")
        debut = self.debut_creneau(self.creneaux.trouver(partie["creneau_id"]))
        if maintenant < debut - DELAI_FERMETURE:
            raise DecisionImpossibleException(                                   # 409
                "La décision n'est possible qu'à moins de 6 heures du créneau")
        if maintenant >= debut - DELAI_ANNULATION_AUTO:
            raise DecisionImpossibleException(                                   # 409
                "Trop tard : sans décision 2 heures avant, la partie est annulée automatiquement")

        try:
            self.conn.execute("BEGIN IMMEDIATE")
            fait = (self.parties.maintenir_si_ouverte(partie_id) if choix == "MAINTENIR"
                    else self.parties.annuler_si_ouverte(partie_id))
            if not fait:
                raise DecisionImpossibleException(                               # 409
                    f"La partie {partie_id} n'est plus OUVERTE (complète ou déjà décidée)")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

        return self.details(partie_id)

    def annuler_parties_sans_decision(self, maintenant: datetime) -> list[int]:
        """US Règle des 6 heures – Khalil Chikhaoui. Annule les parties incomplètes à H-2.

        Toute partie encore OUVERTE à 2 heures ou moins de son créneau passe ANNULEE
        et son créneau redevient LIBRE. Retourne les identifiants des parties annulées.
        Appelée périodiquement par app/planificateur.py.
        """
        a_annuler = [partie["id"] for partie in self.parties.lister_ouvertes_avec_creneau()
                     if maintenant >= self.debut_creneau(partie) - DELAI_ANNULATION_AUTO]
        annulees = []
        for partie_id in a_annuler:
            try:
                self.conn.execute("BEGIN IMMEDIATE")
                if self.parties.annuler_si_ouverte(partie_id):   # False : décidée entre-temps
                    annulees.append(partie_id)
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise
        return annulees
