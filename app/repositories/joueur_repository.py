"""Accès aux données des joueurs (UC9 – Gérer son niveau de jeu)."""
import sqlite3


class JoueurRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(self, nom: str, niveau: int) -> int:
        cur = self.conn.execute("INSERT INTO joueurs (nom, niveau) VALUES (?, ?)", (nom, niveau))
        return cur.lastrowid

    def trouver(self, joueur_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM joueurs WHERE id = ?", (joueur_id,)).fetchone()

    def changer_niveau(self, joueur_id: int, niveau: int) -> bool:
        """US UC9 – Idriss Rebah. Retourne True si le joueur existait."""
        cur = self.conn.execute("UPDATE joueurs SET niveau = ? WHERE id = ?", (niveau, joueur_id))
        return cur.rowcount == 1
