"""Accès aux données des parties ouvertes (UC7, UC8) et de leurs participants.

Les méthodes communes sont fournies par le socle. Les méthodes qui portent le
cœur d'une User Story sont à implémenter par son responsable (voir docs/fiche-parties-ouvertes.md).
"""
import sqlite3


class PartieRepository:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    # --- Socle commun --------------------------------------------------------

    def creer(self, creneau_id: int, organisateur_id: int, niveau_min: int, niveau_max: int) -> int:
        """Crée une partie OUVERTE avec 3 places libres (l'organisateur occupe la 4e)."""
        cur = self.conn.execute(
            "INSERT INTO parties (creneau_id, organisateur_id, niveau_min, niveau_max) VALUES (?, ?, ?, ?)",
            (creneau_id, organisateur_id, niveau_min, niveau_max),
        )
        return cur.lastrowid

    def trouver(self, partie_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM parties WHERE id = ?", (partie_id,)).fetchone()

    def trouver_par_creneau(self, creneau_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM parties WHERE creneau_id = ?", (creneau_id,)).fetchone()

    def ajouter_participant(self, partie_id: int, joueur_id: int) -> None:
        self.conn.execute(
            "INSERT INTO participations (partie_id, joueur_id) VALUES (?, ?)", (partie_id, joueur_id)
        )

    def est_inscrit(self, partie_id: int, joueur_id: int) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM participations WHERE partie_id = ? AND joueur_id = ?", (partie_id, joueur_id)
        ).fetchone()
        return row is not None

    def participants(self, partie_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT j.* FROM participations p JOIN joueurs j ON j.id = p.joueur_id "
            "WHERE p.partie_id = ? ORDER BY p.id",
            (partie_id,),
        ).fetchall()

    def changer_statut(self, partie_id: int, statut: str) -> None:
        self.conn.execute("UPDATE parties SET statut = ? WHERE id = ?", (statut, partie_id))

    def paiement_commence(self, partie_id: int) -> bool:
        """#16 : au moins une part de la partie est payée ou en cours de paiement."""
        row = self.conn.execute(
            "SELECT 1 FROM parts_paiement WHERE partie_id = ? AND statut IN ('EN_COURS', 'ACCEPTE') LIMIT 1",
            (partie_id,),
        ).fetchone()
        return row is not None

    # --- User Stories ---------------------------------------------------------

    def prendre_place_si_libre(self, partie_id: int) -> bool:
        """US UC8 – Fares Jebali. Prend une place de façon atomique (RG7).

        Retourne True si une place a été prise, False si la partie n'était plus ouverte.
        Une seule requête : lecture, test et décrément ne peuvent pas être séparés par
        un autre joueur. La partie passe COMPLETE quand la dernière place est prise.
        """
        cur = self.conn.execute(
            "UPDATE parties SET places_libres = places_libres - 1, "
            "statut = CASE WHEN places_libres = 1 THEN 'COMPLETE' ELSE statut END "
            "WHERE id = ? AND statut = 'OUVERTE' AND places_libres > 0",
            (partie_id,),
        )
        return cur.rowcount == 1

    def liberer_place(self, partie_id: int, joueur_id: int) -> bool:
        """US Quitter une partie – Khalil Chikhaoui. Retire le joueur et rend sa place.

        Retourne True si la place a été rendue, False si la partie n'était plus OUVERTE
        ni COMPLETE ou si le joueur n'y était pas inscrit. À appeler dans une transaction :
        si la 2e requête échoue, l'appelant annule tout (rollback).
        Une partie COMPLETE redevient OUVERTE puisqu'une place se libère.
        """
        cur = self.conn.execute(
            "UPDATE parties SET places_libres = places_libres + 1, "
            "statut = CASE WHEN statut = 'COMPLETE' THEN 'OUVERTE' ELSE statut END "
            "WHERE id = ? AND statut IN ('OUVERTE', 'COMPLETE') AND places_libres < 3",
            (partie_id,),
        )
        if cur.rowcount != 1:
            return False
        cur = self.conn.execute(
            "DELETE FROM participations WHERE partie_id = ? AND joueur_id = ?", (partie_id, joueur_id))
        return cur.rowcount == 1

    def maintenir_si_ouverte(self, partie_id: int) -> bool:
        """US Règle des 6 heures – Khalil Chikhaoui. OUVERTE -> MAINTENUE en une seule requête."""
        cur = self.conn.execute(
            "UPDATE parties SET statut = 'MAINTENUE' WHERE id = ? AND statut = 'OUVERTE'", (partie_id,))
        return cur.rowcount == 1

    def annuler_si_ouverte(self, partie_id: int) -> bool:
        """US Règle des 6 heures – Khalil Chikhaoui. OUVERTE -> ANNULEE et libère le créneau.

        À appeler dans une transaction. La réservation de l'organisateur passe ANNULEE
        (même convention que l'UC5) et le créneau redevient LIBRE pour une nouvelle réservation.
        """
        cur = self.conn.execute(
            "UPDATE parties SET statut = 'ANNULEE' WHERE id = ? AND statut = 'OUVERTE'", (partie_id,))
        if cur.rowcount != 1:
            return False
        self.conn.execute(
            "UPDATE reservations SET statut = 'ANNULEE' "
            "WHERE creneau_id = (SELECT creneau_id FROM parties WHERE id = ?)", (partie_id,))
        self.conn.execute(
            "UPDATE creneaux SET statut = 'LIBRE' "
            "WHERE id = (SELECT creneau_id FROM parties WHERE id = ?)", (partie_id,))
        return True

    def lister_ouvertes_avec_creneau(self) -> list[sqlite3.Row]:
        """US Règle des 6 heures – Khalil Chikhaoui. Toutes les parties OUVERTE, avec date et heure du créneau."""
        return self.conn.execute(
            "SELECT p.id, c.date, c.heure_debut FROM parties p JOIN creneaux c ON c.id = p.creneau_id "
            "WHERE p.statut = 'OUVERTE' ORDER BY p.id"
        ).fetchall()

    def lister_ouvertes(self, niveau: int | None = None) -> list[sqlite3.Row]:
        """US Lister et filtrer – Rayen Guedri. Parties OUVERTE, avec les infos du créneau.

        Si `niveau` est donné, seules les parties dont la fourchette le contient (RG5).
        Tri par date puis heure de début du créneau.
        """
        requete = (
            "SELECT p.id, p.creneau_id, p.organisateur_id, p.niveau_min, p.niveau_max, "
            "p.places_libres, p.statut, c.terrain, c.date, c.heure_debut, c.heure_fin "
            "FROM parties p JOIN creneaux c ON c.id = p.creneau_id "
            "WHERE p.statut = 'OUVERTE'"
        )
        parametres: list = []
        if niveau is not None:
            requete += " AND p.niveau_min <= ? AND p.niveau_max >= ?"
            parametres += [niveau, niveau]
        requete += " ORDER BY c.date, c.heure_debut, p.id"
        return self.conn.execute(requete, parametres).fetchall()
