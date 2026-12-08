
"""Accès aux données des comptes et des sessions (UC1 / UC6)."""
import sqlite3


ROLES_AUTORISES = {"JOUEUR", "GERANT"}


class CompteRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(
        self,
        joueur_id: int,
        email: str,
        mot_de_passe: str,
        sel: str
    ) -> int:
        """Crée un compte. Le rôle JOUEUR est attribué par défaut."""
        cur = self.conn.execute(
            """
            INSERT INTO comptes
                (joueur_id, email, mot_de_passe, sel)
            VALUES (?, ?, ?, ?)
            """,
            (joueur_id, email, mot_de_passe, sel),
        )
        return cur.lastrowid

    def trouver_par_email(self, email: str) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM comptes WHERE email = ?",
            (email,)
        ).fetchone()

    def creer_session(self, jeton: str, joueur_id: int) -> None:
        self.conn.execute(
            "INSERT INTO sessions (jeton, joueur_id) VALUES (?, ?)",
            (jeton, joueur_id)
        )

    def joueur_de_session(self, jeton: str) -> int | None:
        row = self.conn.execute(
            "SELECT joueur_id FROM sessions WHERE jeton = ?",
            (jeton,)
        ).fetchone()

        return row["joueur_id"] if row else None

    def role_de_session(self, jeton: str) -> str | None:
        """Récupère le rôle associé au jeton de session."""
        row = self.conn.execute(
            """
            SELECT comptes.role
            FROM sessions
            JOIN comptes ON comptes.joueur_id = sessions.joueur_id
            WHERE sessions.jeton = ?
            """,
            (jeton,)
        ).fetchone()

        return row["role"] if row else None

    def changer_role(self, joueur_id: int, role: str) -> bool:
        """
        Modifie le rôle d'un compte.
        Méthode réservée à l'administration interne.
        Aucun endpoint public ne doit permettre cette opération.
        """
        if role not in ROLES_AUTORISES:
            raise ValueError(f"Rôle invalide : {role}")

        cur = self.conn.execute(
            "UPDATE comptes SET role = ? WHERE joueur_id = ?",
            (role, joueur_id)
        )

        return cur.rowcount == 1

    def supprimer_session(self, jeton: str) -> bool:
        """Retourne True si le jeton existait."""
        cur = self.conn.execute(
            "DELETE FROM sessions WHERE jeton = ?",
            (jeton,)
        )

        return cur.rowcount == 1
