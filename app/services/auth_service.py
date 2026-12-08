
"""Logique métier de l'UC1 et gestion des rôles UC6."""
import hashlib
import hmac
import secrets
import sqlite3

from app.exceptions import (
    ActionNonAutoriseeException,
    EmailDejaUtiliseException,
    IdentifiantsIncorrectsException,
    InscriptionInvalideException,
    NonAuthentifieException,
)
from app.repositories.compte_repository import CompteRepository
from app.repositories.joueur_repository import JoueurRepository
from app.services.joueur_service import JoueurService


LONGUEUR_MIN_MOT_DE_PASSE = 8
ITERATIONS_PBKDF2 = 200_000

ROLE_JOUEUR = "JOUEUR"
ROLE_GERANT = "GERANT"


def hacher(mot_de_passe: str, sel: str) -> str:
    """RG11 : PBKDF2-SHA256 avec un sel propre au compte."""
    return hashlib.pbkdf2_hmac(
        "sha256",
        mot_de_passe.encode(),
        bytes.fromhex(sel),
        ITERATIONS_PBKDF2
    ).hex()


class AuthService:

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.comptes = CompteRepository(conn)
        self.joueurs = JoueurRepository(conn)

    def inscrire(
        self,
        nom: str,
        niveau: int,
        email: str,
        mot_de_passe: str
    ) -> dict:
        """UC1 : inscription d'un nouveau joueur."""

        email = email.strip().lower()

        JoueurService.verifier_niveau(niveau)
        self.verifier_email(email)

        if len(mot_de_passe) < LONGUEUR_MIN_MOT_DE_PASSE:
            raise InscriptionInvalideException(
                f"Le mot de passe doit contenir au moins "
                f"{LONGUEUR_MIN_MOT_DE_PASSE} caractères"
            )

        if self.comptes.trouver_par_email(email) is not None:
            raise EmailDejaUtiliseException(
                f"L'email {email} est déjà utilisé"
            )

        sel = secrets.token_hex(16)

        try:
            self.conn.execute("BEGIN IMMEDIATE")

            joueur_id = self.joueurs.creer(nom, niveau)

            # Le compte reçoit automatiquement le rôle JOUEUR.
            self.comptes.creer(
                joueur_id,
                email,
                hacher(mot_de_passe, sel),
                sel
            )

            self.conn.commit()

        except sqlite3.IntegrityError:
            self.conn.rollback()
            raise EmailDejaUtiliseException(
                f"L'email {email} est déjà utilisé"
            )

        except Exception:
            self.conn.rollback()
            raise

        return dict(self.joueurs.trouver(joueur_id))

    def connecter(self, email: str, mot_de_passe: str) -> dict:
        """UC1 : authentification et création d'une session."""

        compte = self.comptes.trouver_par_email(
            email.strip().lower()
        )

        if compte is None:
            hacher(mot_de_passe, secrets.token_hex(16))
            raise IdentifiantsIncorrectsException()

        if not hmac.compare_digest(
            hacher(mot_de_passe, compte["sel"]),
            compte["mot_de_passe"]
        ):
            raise IdentifiantsIncorrectsException()

        jeton = secrets.token_urlsafe(32)

        self.comptes.creer_session(
            jeton,
            compte["joueur_id"]
        )

        return {
            "jeton": jeton,
            "joueur": dict(
                self.joueurs.trouver(compte["joueur_id"])
            )
        }

    def joueur_connecte(self, jeton: str | None) -> dict:
        """Identifie le joueur correspondant au jeton."""

        joueur_id = (
            self.comptes.joueur_de_session(jeton)
            if jeton else None
        )

        if joueur_id is None:
            raise NonAuthentifieException()

        joueur = self.joueurs.trouver(joueur_id)

        if joueur is None:
            raise NonAuthentifieException()

        return dict(joueur)

    def role_connecte(self, jeton: str | None) -> str:
        """
        UC6 : récupère le rôle de l'utilisateur connecté.
        Le rôle est lu depuis la base de données.
        """

        if not jeton:
            raise NonAuthentifieException()

        role = self.comptes.role_de_session(jeton)

        if role is None:
            raise NonAuthentifieException()

        return role

    def verifier_gerant(self, jeton: str | None) -> None:
        """
        UC6 : vérifie que l'utilisateur connecté est GERANT.
        Un joueur authentifié reçoit une interdiction d'accès.
        """

        role = self.role_connecte(jeton)

        if role != ROLE_GERANT:
            raise ActionNonAutoriseeException(
                "Cette fonctionnalité est réservée au gérant"
            )

    def deconnecter(self, jeton: str | None) -> None:
        """RG13 : révoque le jeton de session."""

        if not jeton or not self.comptes.supprimer_session(jeton):
            raise NonAuthentifieException()

    @staticmethod
    def verifier_email(email: str) -> None:
        """Vérifie le format de l'adresse email."""

        nom, arobase, domaine = email.partition("@")

        if (
            not nom
            or not arobase
            or "." not in domaine
            or domaine.startswith(".")
            or domaine.endswith(".")
        ):
            raise InscriptionInvalideException(
                f"Email {email!r} invalide"
            )
