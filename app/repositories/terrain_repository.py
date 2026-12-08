
"""Accès aux données des terrains (UC6)."""
import sqlite3


class TerrainRepository:

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(self, nom: str) -> int:
        """Crée un nouveau terrain et retourne son identifiant."""
        cur = self.conn.execute(
            """
            INSERT INTO terrains (nom)
            VALUES (?)
            """,
            (nom,)
        )
        return cur.lastrowid

    def trouver(self, terrain_id: int) -> sqlite3.Row | None:
        """Recherche un terrain par son identifiant."""
        return self.conn.execute(
            "SELECT * FROM terrains WHERE id = ?",
            (terrain_id,)
        ).fetchone()

    def trouver_par_nom(self, nom: str) -> sqlite3.Row | None:
        """Recherche un terrain par son nom."""
        return self.conn.execute(
            "SELECT * FROM terrains WHERE nom = ?",
            (nom,)
        ).fetchone()

    def lister(self) -> list[sqlite3.Row]:
        """Retourne tous les terrains."""
        return self.conn.execute(
            "SELECT * FROM terrains ORDER BY nom"
        ).fetchall()

    def modifier(self, terrain_id: int, nouveau_nom: str) -> bool:
        """
        Modifie le nom d'un terrain.

        Les anciens créneaux associés sont également mis à jour
        pour conserver la cohérence avec le nom du terrain.
        """

        terrain = self.trouver(terrain_id)

        if terrain is None:
            return False

        ancien_nom = terrain["nom"]

        self.conn.execute(
            """
            UPDATE terrains
            SET nom = ?
            WHERE id = ?
            """,
            (nouveau_nom, terrain_id)
        )

        self.conn.execute(
            """
            UPDATE creneaux
            SET terrain = ?
            WHERE terrain = ?
            """,
            (nouveau_nom, ancien_nom)
        )

        return True
