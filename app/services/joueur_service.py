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
        self.verifier_niveau(niveau)                                         # A1
        joueur_id = self.joueurs.creer(nom, niveau)
        return dict(self.joueurs.trouver(joueur_id))

    def changer_niveau(self, joueur_id: int, niveau: int) -> dict:
        """US UC9 – Idriss Rebah. Met à jour le niveau d'un joueur existant."""
        self.verifier_niveau(niveau)                                         # A1
        if not self.joueurs.changer_niveau(joueur_id, niveau):
            raise JoueurIntrouvableException(joueur_id)
        return dict(self.joueurs.trouver(joueur_id))

    @staticmethod
    def verifier_niveau(niveau: int) -> None:
        """Étape 2 : le niveau doit être compris entre 1 et 7."""
        if not NIVEAU_MIN <= niveau <= NIVEAU_MAX:
            raise NiveauInvalideException(
                f"Niveau {niveau} invalide : il doit être compris entre {NIVEAU_MIN} et {NIVEAU_MAX}")
