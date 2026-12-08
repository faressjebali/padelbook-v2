
"""Logique métier de l'UC6 : gestion des terrains."""

import sqlite3

from app.exceptions import (
    TerrainIntrouvableException,
    TerrainDejaExistantException,
    TerrainInvalideException,
)
from app.repositories.terrain_repository import TerrainRepository


class TerrainService:

    LONGUEUR_MAX_NOM = 80

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.terrains = TerrainRepository(conn)

    @classmethod
    def verifier_nom(cls, nom: str) -> str:
        """Vérifie et normalise le nom du terrain."""

        if not isinstance(nom, str):
            raise TerrainInvalideException(
                "Le nom du terrain doit être une chaîne de caractères"
            )

        nom = nom.strip()

        if not nom:
            raise TerrainInvalideException(
                "Le nom du terrain est obligatoire"
            )

        if len(nom) > cls.LONGUEUR_MAX_NOM:
            raise TerrainInvalideException(
                f"Le nom ne doit pas dépasser {cls.LONGUEUR_MAX_NOM} caractères"
            )

        return nom

    def verifier_nom_unique(
        self,
        nom: str,
        terrain_id: int | None = None
    ) -> None:
        """Vérifie l'unicité du nom sans tenir compte de la casse."""

        terrains_existants = self.terrains.lister()

        for terrain in terrains_existants:
            if terrain_id is not None and terrain["id"] == terrain_id:
                continue

            if terrain["nom"].casefold() == nom.casefold():
                raise TerrainDejaExistantException(
                    f"Le terrain {nom!r} existe déjà"
                )

    def creer(self, nom: str) -> dict:
        """UC6 : créer un terrain."""

        nom = self.verifier_nom(nom)

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            self.verifier_nom_unique(nom)

            terrain_id = self.terrains.creer(nom)

            self.conn.commit()

        except sqlite3.IntegrityError:
            self.conn.rollback()
            raise TerrainDejaExistantException(
                f"Le terrain {nom!r} existe déjà"
            )

        except Exception:
            self.conn.rollback()
            raise

        return dict(self.terrains.trouver(terrain_id))

    def modifier(self, terrain_id: int, nouveau_nom: str) -> dict:
        """UC6 : modifier un terrain."""

        nouveau_nom = self.verifier_nom(nouveau_nom)

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            terrain = self.terrains.trouver(terrain_id)

            if terrain is None:
                raise TerrainIntrouvableException(terrain_id)

            self.verifier_nom_unique(
                nouveau_nom,
                terrain_id=terrain_id
            )

            self.terrains.modifier(terrain_id, nouveau_nom)

            self.conn.commit()

        except sqlite3.IntegrityError:
            self.conn.rollback()
            raise TerrainDejaExistantException(
                f"Le terrain {nouveau_nom!r} existe déjà"
            )

        except Exception:
            self.conn.rollback()
            raise

        return dict(self.terrains.trouver(terrain_id))

    def lister(self) -> list[dict]:
        """UC6 : consulter la liste des terrains."""

        return [
            dict(terrain)
            for terrain in self.terrains.lister()
        ]
