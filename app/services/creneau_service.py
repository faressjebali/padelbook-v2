"""Logique métier de l'UC2 - Consulter les disponibilités."""
import sqlite3
from datetime import date

from app.repositories.creneau_repository import CreneauRepository


class CreneauService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.creneaux = CreneauRepository(conn)

    def consulter_disponibilites(self, jour: date) -> list[dict]:
        """UC2 : créneaux LIBRE du jour demandé (terrain, heures, prix).

        Une date sans créneau libre renvoie une liste vide.
        """
        return [dict(creneau) for creneau in self.creneaux.lister_libres(jour.isoformat())]
