"""Logique métier des joueurs (UC9 – Gérer son niveau de jeu)."""
import sqlite3

from app.exceptions import JoueurIntrouvableException, NiveauInvalideException
from app.repositories.joueur_repository import JoueurRepository

NIVEAU_MIN = 1
NIVEAU_MAX = 7


class JoueurService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.joueurs = JoueurRepository(conn)

    def inscrire(self, nom: str, niveau: int) -> dict:
        """US UC9 – Idriss Rebah. Enregistre un joueur avec son niveau (A1 : niveau hors 1–7)."""
        raise NotImplementedError("UC9 – à implémenter (Idriss Rebah)")

    def changer_niveau(self, joueur_id: int, niveau: int) -> dict:
        """US UC9 – Idriss Rebah. Met à jour le niveau d'un joueur existant."""
        raise NotImplementedError("UC9 – à implémenter (Idriss Rebah)")
