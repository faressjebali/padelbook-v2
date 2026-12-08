"""Accès aux données des réservations."""
import sqlite3


class ReservationRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(self, joueur_id: int, creneau_id: int, statut: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO reservations (joueur_id, creneau_id, statut) VALUES (?, ?, ?)",
            (joueur_id, creneau_id, statut),
        )
        return cur.lastrowid

    def trouver(self, reservation_id: int) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM reservations WHERE id = ?",
            (reservation_id,),
        ).fetchone()

    def annuler(self, reservation_id: int) -> bool:
        """UC5 : annuler une réservation."""
        cur = self.conn.execute(
            """
            UPDATE reservations
            SET statut = 'ANNULEE'
            WHERE id = ?
            AND statut != 'ANNULEE'
            """,
            (reservation_id,),
        )
        return cur.rowcount == 1

    def trouver_par_creneau(self, creneau_id: int) -> sqlite3.Row | None:
        """UC7 : retrouver la réservation active d'un créneau."""
        return self.conn.execute(
            """
            SELECT * FROM reservations
            WHERE creneau_id = ?
            AND statut != 'ANNULEE'
            """,
            (creneau_id,),
        ).fetchone()

    def changer_statut_si(self, reservation_id: int, ancien: str, nouveau: str) -> bool:
        """UC4 : passe la réservation de `ancien` à `nouveau` en une seule requête.

        Retourne False si le statut n'était plus `ancien` (par exemple deux paiements
        lancés en même temps : un seul passe).
        """
        cur = self.conn.execute(
            "UPDATE reservations SET statut = ? WHERE id = ? AND statut = ?",
            (nouveau, reservation_id, ancien),
        )
        return cur.rowcount == 1

