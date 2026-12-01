"""Accès aux données des créneaux."""
import sqlite3


class CreneauRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(self, terrain: str, date: str, heure_debut: str, heure_fin: str, prix: float) -> int:
        cur = self.conn.execute(
            "INSERT INTO creneaux (terrain, date, heure_debut, heure_fin, prix) VALUES (?, ?, ?, ?, ?)",
            (terrain, date, heure_debut, heure_fin, prix),
        )
        return cur.lastrowid

    def trouver(self, creneau_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM creneaux WHERE id = ?", (creneau_id,)).fetchone()

    def lister_libres(self, date: str) -> list[sqlite3.Row]:
        """UC2 : créneaux LIBRE d'une date (AAAA-MM-JJ), triés par heure de début puis terrain."""
        return self.conn.execute(
            "SELECT id, terrain, date, heure_debut, heure_fin, prix FROM creneaux "
            "WHERE date = ? AND statut = 'LIBRE' ORDER BY heure_debut, terrain, id",
            (date,),
        ).fetchall()

    def bloquer_si_libre(self, creneau_id: int) -> bool:
        """Passe le créneau de LIBRE à RESERVE de façon atomique."""
        cur = self.conn.execute(
            "UPDATE creneaux SET statut = 'RESERVE' WHERE id = ? AND statut = 'LIBRE'",
            (creneau_id,),
        )
        return cur.rowcount == 1

    def liberer(self, creneau_id: int) -> bool:
        """UC4 : libérer un créneau réservé."""
        cur = self.conn.execute(
            """
            UPDATE creneaux
            SET statut = 'LIBRE'
            WHERE id = ? AND statut = 'RESERVE'
            """,
            (creneau_id,),
        )
        return cur.rowcount == 1