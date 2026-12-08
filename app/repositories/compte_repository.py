"""Accès aux données des comptes et des sessions (UC1 – S'inscrire / s'authentifier)."""
import sqlite3


class CompteRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(self, joueur_id: int, email: str, mot_de_passe: str, sel: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO comptes (joueur_id, email, mot_de_passe, sel) VALUES (?, ?, ?, ?)",
            (joueur_id, email, mot_de_passe, sel),
        )
        return cur.lastrowid

    def trouver_par_email(self, email: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM comptes WHERE email = ?", (email,)).fetchone()

    def creer_session(self, jeton: str, joueur_id: int) -> None:
        self.conn.execute("INSERT INTO sessions (jeton, joueur_id) VALUES (?, ?)", (jeton, joueur_id))

    def joueur_de_session(self, jeton: str) -> int | None:
        row = self.conn.execute("SELECT joueur_id FROM sessions WHERE jeton = ?", (jeton,)).fetchone()
        return row["joueur_id"] if row else None

    def supprimer_session(self, jeton: str) -> bool:
        """Retourne True si le jeton existait."""
        cur = self.conn.execute("DELETE FROM sessions WHERE jeton = ?", (jeton,))
        return cur.rowcount == 1
