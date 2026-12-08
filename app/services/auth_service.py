"""Logique métier de l'UC1 – S'inscrire / s'authentifier (voir docs/fiche-uc1.md)."""
import hashlib
import hmac
import secrets
import sqlite3

from app.exceptions import (
    EmailDejaUtiliseException, IdentifiantsIncorrectsException, InscriptionInvalideException,
    NonAuthentifieException,
)
from app.repositories.compte_repository import CompteRepository
from app.repositories.joueur_repository import JoueurRepository
from app.services.joueur_service import JoueurService

LONGUEUR_MIN_MOT_DE_PASSE = 8
ITERATIONS_PBKDF2 = 200_000


def hacher(mot_de_passe: str, sel: str) -> str:
    """RG11 : PBKDF2-SHA256 avec un sel propre au compte."""
    return hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode(), bytes.fromhex(sel), ITERATIONS_PBKDF2).hex()


class AuthService:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.comptes = CompteRepository(conn)
        self.joueurs = JoueurRepository(conn)

    def inscrire(self, nom: str, niveau: int, email: str, mot_de_passe: str) -> dict:
        """Inscription, étapes 1 à 5 ; alternatifs A1 (données invalides) et A2 (email déjà utilisé)."""
        email = email.strip().lower()
        JoueurService.verifier_niveau(niveau)                                # A1 (règle de l'UC9)
        self.verifier_email(email)                                           # A1
        if len(mot_de_passe) < LONGUEUR_MIN_MOT_DE_PASSE:                    # A1
            raise InscriptionInvalideException(
                f"Le mot de passe doit contenir au moins {LONGUEUR_MIN_MOT_DE_PASSE} caractères")
        if self.comptes.trouver_par_email(email) is not None:                # A2
            raise EmailDejaUtiliseException(f"L'email {email} est déjà utilisé")

        sel = secrets.token_hex(16)
        try:
            self.conn.execute("BEGIN IMMEDIATE")
            joueur_id = self.joueurs.creer(nom, niveau)
            self.comptes.creer(joueur_id, email, hacher(mot_de_passe, sel), sel)
            self.conn.commit()
        except sqlite3.IntegrityError:
            # Deux inscriptions simultanées avec le même email : la contrainte UNIQUE tranche (RG10).
            self.conn.rollback()
            raise EmailDejaUtiliseException(f"L'email {email} est déjà utilisé")
        except Exception:
            self.conn.rollback()
            raise
        return dict(self.joueurs.trouver(joueur_id))

    def connecter(self, email: str, mot_de_passe: str) -> dict:
        """Authentification, étapes 1 à 3 ; alternatif A3 (identifiants incorrects, RG12)."""
        compte = self.comptes.trouver_par_email(email.strip().lower())
        if compte is None:
            hacher(mot_de_passe, secrets.token_hex(16))   # même temps de réponse qu'un mauvais mot de passe
            raise IdentifiantsIncorrectsException()
        if not hmac.compare_digest(hacher(mot_de_passe, compte["sel"]), compte["mot_de_passe"]):
            raise IdentifiantsIncorrectsException()

        jeton = secrets.token_urlsafe(32)                                    # RG13
        self.comptes.creer_session(jeton, compte["joueur_id"])
        return {"jeton": jeton, "joueur": dict(self.joueurs.trouver(compte["joueur_id"]))}

    def joueur_connecte(self, jeton: str | None) -> dict:
        """Étape 4 : le joueur correspondant au jeton ; A4 si jeton absent, inconnu ou révoqué."""
        joueur_id = self.comptes.joueur_de_session(jeton) if jeton else None
        if joueur_id is None:
            raise NonAuthentifieException()
        return dict(self.joueurs.trouver(joueur_id))

    def deconnecter(self, jeton: str | None) -> None:
        """RG13 : la déconnexion révoque le jeton ; A4 s'il n'était pas valide."""
        if not jeton or not self.comptes.supprimer_session(jeton):
            raise NonAuthentifieException()

    @staticmethod
    def verifier_email(email: str) -> None:
        nom, arobase, domaine = email.partition("@")
        if not nom or not arobase or "." not in domaine or domaine.startswith(".") or domaine.endswith("."):
            raise InscriptionInvalideException(f"Email {email!r} invalide")
