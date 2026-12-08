"""UC4 – Accès aux données des paiements."""
import sqlite3


class PaiementRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def enregistrer(self, reservation_id: int, montant: float, statut: str,
                    transaction_id: str | None = None, motif: str | None = None) -> int:
        cur = self.conn.execute(
            "INSERT INTO paiements (reservation_id, montant, statut, transaction_id, motif) "
            "VALUES (?, ?, ?, ?, ?)",
            (reservation_id, montant, statut, transaction_id, motif),
        )
        return cur.lastrowid

    def trouver(self, paiement_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM paiements WHERE id = ?", (paiement_id,)).fetchone()

    def lister_par_reservation(self, reservation_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM paiements WHERE reservation_id = ? ORDER BY id", (reservation_id,)
        ).fetchall()
