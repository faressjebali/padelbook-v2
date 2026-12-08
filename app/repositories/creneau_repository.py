
"""Accès aux données des créneaux (UC2, UC3, UC4, UC5 et UC6)."""

import sqlite3


class CreneauRepository:

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def creer(
        self,
        terrain: str,
        date: str,
        heure_debut: str,
        heure_fin: str,
        prix: float
    ) -> int:
        """Crée un créneau et retourne son identifiant."""

        cur = self.conn.execute(
            """
            INSERT INTO creneaux
                (terrain, date, heure_debut, heure_fin, prix)
            VALUES (?, ?, ?, ?, ?)
            """,
            (terrain, date, heure_debut, heure_fin, prix),
        )

        return cur.lastrowid

    def trouver(self, creneau_id: int) -> sqlite3.Row | None:
        """Recherche un créneau par son identifiant."""

        return self.conn.execute(
            "SELECT * FROM creneaux WHERE id = ?",
            (creneau_id,)
        ).fetchone()

    def lister_libres(self, date: str) -> list[sqlite3.Row]:
        """UC2 : retourne les créneaux libres d'une date."""

        return self.conn.execute(
            """
            SELECT id, terrain, date, heure_debut,
                   heure_fin, prix
            FROM creneaux
            WHERE date = ? AND statut = 'LIBRE'
            ORDER BY heure_debut, terrain, id
            """,
            (date,),
        ).fetchall()

    def bloquer_si_libre(self, creneau_id: int) -> bool:
        """UC3 : réserve atomiquement un créneau libre."""

        cur = self.conn.execute(
            """
            UPDATE creneaux
            SET statut = 'RESERVE'
            WHERE id = ? AND statut = 'LIBRE'
            """,
            (creneau_id,),
        )

        return cur.rowcount == 1

    def liberer(self, creneau_id: int) -> bool:
        """UC4/UC5 : libère un créneau réservé."""

        cur = self.conn.execute(
            """
            UPDATE creneaux
            SET statut = 'LIBRE'
            WHERE id = ? AND statut = 'RESERVE'
            """,
            (creneau_id,),
        )

        return cur.rowcount == 1

    # ---------------------------------------------------------
    # UC6 : Gestion des créneaux par le gérant
    # ---------------------------------------------------------

    def modifier(
        self,
        creneau_id: int,
        terrain: str,
        date: str,
        heure_debut: str,
        heure_fin: str,
        prix: float
    ) -> bool:
        """Modifie les informations d'un créneau."""

        cur = self.conn.execute(
            """
            UPDATE creneaux
            SET terrain = ?,
                date = ?,
                heure_debut = ?,
                heure_fin = ?,
                prix = ?
            WHERE id = ?
            """,
            (
                terrain,
                date,
                heure_debut,
                heure_fin,
                prix,
                creneau_id
            ),
        )

        return cur.rowcount == 1

    def supprimer_si_libre(self, creneau_id: int) -> bool:
        """
        UC6 : supprime uniquement un créneau libre
        qui ne possède aucune réservation ni partie associée.

        Les références historiques sont conservées.
        """

        cur = self.conn.execute(
            """
            DELETE FROM creneaux
            WHERE id = ?
              AND statut = 'LIBRE'
              AND NOT EXISTS (
                  SELECT 1
                  FROM reservations
                  WHERE reservations.creneau_id = creneaux.id
              )
              AND NOT EXISTS (
                  SELECT 1
                  FROM parties
                  WHERE parties.creneau_id = creneaux.id
              )
            """,
            (creneau_id,),
        )

        return cur.rowcount == 1
