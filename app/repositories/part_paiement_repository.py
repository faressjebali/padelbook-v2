"""#16 – Partage du paiement en 4 : accès aux données des parts payées par chaque joueur."""
import sqlite3


class PartPaiementRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def commencer(self, partie_id: int, joueur_id: int, montant: float) -> int:
        """Enregistre une part EN_COURS avant l'appel au système de paiement.

        Lève sqlite3.IntegrityError si le joueur a déjà une part EN_COURS ou ACCEPTE
        pour cette partie (index idx_part_active) : c'est le verrou contre le double débit.
        """
        cur = self.conn.execute(
            "INSERT INTO parts_paiement (partie_id, joueur_id, montant, statut) VALUES (?, ?, ?, 'EN_COURS')",
            (partie_id, joueur_id, montant),
        )
        return cur.lastrowid

    def accepter(self, part_id: int, transaction_id: str | None) -> None:
        self.conn.execute(
            "UPDATE parts_paiement SET statut = 'ACCEPTE', transaction_id = ? WHERE id = ? AND statut = 'EN_COURS'",
            (transaction_id, part_id),
        )

    def refuser(self, part_id: int, motif: str | None) -> None:
        """La tentative reste tracée ; elle ne bloque plus l'index : le joueur peut réessayer."""
        self.conn.execute(
            "UPDATE parts_paiement SET statut = 'REFUSE', motif = ? WHERE id = ? AND statut = 'EN_COURS'",
            (motif, part_id),
        )

    def supprimer(self, part_id: int) -> None:
        """Système de paiement injoignable : rien n'a été débité, la tentative est effacée."""
        self.conn.execute("DELETE FROM parts_paiement WHERE id = ? AND statut = 'EN_COURS'", (part_id,))

    def actives(self, partie_id: int) -> list[sqlite3.Row]:
        """Parts ACCEPTE ou EN_COURS de la partie (au plus une par joueur)."""
        return self.conn.execute(
            "SELECT * FROM parts_paiement WHERE partie_id = ? AND statut IN ('EN_COURS', 'ACCEPTE') ORDER BY id",
            (partie_id,),
        ).fetchall()

    def nb_joueurs_sans_part_acceptee(self, partie_id: int) -> int:
        """Participants de la partie qui n'ont pas encore de part ACCEPTE."""
        return self.conn.execute(
            "SELECT COUNT(*) FROM participations p WHERE p.partie_id = ? AND NOT EXISTS ("
            "  SELECT 1 FROM parts_paiement pp WHERE pp.partie_id = p.partie_id"
            "  AND pp.joueur_id = p.joueur_id AND pp.statut = 'ACCEPTE')",
            (partie_id,),
        ).fetchone()[0]
