
"""Logique métier des créneaux (UC2, UC3, UC4, UC5 et UC6)."""

import math
import sqlite3

from datetime import date, time

from app.exceptions import (
    CreneauIntrouvableException,
    CreneauInvalideException,
    CreneauReserveException,
    CreneauNonSupprimableException,
    TerrainIntrouvableException,
)
from app.repositories.creneau_repository import CreneauRepository
from app.repositories.terrain_repository import TerrainRepository


class CreneauService:

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.creneaux = CreneauRepository(conn)
        self.terrains = TerrainRepository(conn)

    # ---------------------------------------------------------
    # UC2 : Consultation des disponibilités
    # ---------------------------------------------------------

    def consulter_disponibilites(self, jour: date) -> list[dict]:
        """Retourne les créneaux libres d'une date."""

        return [
            dict(creneau)
            for creneau in self.creneaux.lister_libres(jour.isoformat())
        ]

    # ---------------------------------------------------------
    # UC6 : Validation des données
    # ---------------------------------------------------------

    @staticmethod
    def verifier_donnees(
        jour: str,
        heure_debut: str,
        heure_fin: str,
        prix: float
    ) -> tuple[str, str, str, float]:
        """Valide la date, les horaires et le prix."""

        try:
            date_validee = date.fromisoformat(jour)
            debut = time.fromisoformat(heure_debut)
            fin = time.fromisoformat(heure_fin)
        except (ValueError, TypeError):
            raise CreneauInvalideException(
                "Date ou format horaire invalide"
            )

        if date_validee.isoformat() != jour:
            raise CreneauInvalideException(
                "La date doit respecter le format AAAA-MM-JJ"
            )

        if fin <= debut:
            raise CreneauInvalideException(
                "L'heure de fin doit être après l'heure de début"
            )

        if (
            isinstance(prix, bool)
            or not isinstance(prix, (int, float))
            or not math.isfinite(prix)
            or prix < 0
        ):
            raise CreneauInvalideException(
                "Le prix doit être un nombre positif ou nul"
            )

        return (
            jour,
            heure_debut,
            heure_fin,
            float(prix)
        )

    # ---------------------------------------------------------
    # UC6 : Création d'un créneau
    # ---------------------------------------------------------

    def creer(
        self,
        terrain_id: int,
        jour: str,
        heure_debut: str,
        heure_fin: str,
        prix: float
    ) -> dict:
        """Crée un créneau pour un terrain existant."""

        donnees = self.verifier_donnees(
            jour, heure_debut, heure_fin, prix
        )

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            terrain = self.terrains.trouver(terrain_id)

            if terrain is None:
                raise TerrainIntrouvableException(terrain_id)

            creneau_id = self.creneaux.creer(
                terrain["nom"],
                *donnees
            )

            self.conn.commit()

        except Exception:
            self.conn.rollback()
            raise

        return dict(self.creneaux.trouver(creneau_id))

    # ---------------------------------------------------------
    # UC6 : Modification d'un créneau
    # ---------------------------------------------------------

    def modifier(
        self,
        creneau_id: int,
        terrain_id: int,
        jour: str,
        heure_debut: str,
        heure_fin: str,
        prix: float
    ) -> dict:
        """Modifie un créneau libre."""

        donnees = self.verifier_donnees(
            jour, heure_debut, heure_fin, prix
        )

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            creneau = self.creneaux.trouver(creneau_id)

            if creneau is None:
                raise CreneauIntrouvableException(creneau_id)

            if creneau["statut"] != "LIBRE":
                raise CreneauReserveException(
                    f"Le créneau {creneau_id} est réservé"
                )

            terrain = self.terrains.trouver(terrain_id)

            if terrain is None:
                raise TerrainIntrouvableException(terrain_id)

            self.creneaux.modifier(
                creneau_id,
                terrain["nom"],
                *donnees
            )

            self.conn.commit()

        except Exception:
            self.conn.rollback()
            raise

        return dict(self.creneaux.trouver(creneau_id))

    # ---------------------------------------------------------
    # UC6 : Suppression d'un créneau
    # ---------------------------------------------------------

    def supprimer(self, creneau_id: int) -> None:
        """Supprime uniquement un créneau libre sans historique."""

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            creneau = self.creneaux.trouver(creneau_id)

            if creneau is None:
                raise CreneauIntrouvableException(creneau_id)

            if creneau["statut"] != "LIBRE":
                raise CreneauReserveException(
                    f"Le créneau {creneau_id} est réservé"
                )

            supprime = self.creneaux.supprimer_si_libre(
                creneau_id
            )

            if not supprime:
                raise CreneauNonSupprimableException(
                    "Le créneau possède un historique "
                    "ou une référence existante"
                )

            self.conn.commit()

        except Exception:
            self.conn.rollback()
            raise
