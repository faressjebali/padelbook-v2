"""Tests unitaires de UC1 – S'inscrire / s'authentifier : AuthService isolé, repositories remplacés par des mocks.

Chaque test correspond à une étape ou un alternatif de docs/fiche-uc1.md.
"""
import sqlite3
from unittest.mock import MagicMock

import pytest

from app.exceptions import (
    EmailDejaUtiliseException, IdentifiantsIncorrectsException, InscriptionInvalideException,
    NiveauInvalideException, NonAuthentifieException,
)
from app.services.auth_service import AuthService, hacher

SEL = "00" * 16
JOUEUR = {"id": 1, "nom": "Sami", "niveau": 4}


@pytest.fixture
def service():
    service = AuthService(MagicMock())
    service.comptes = MagicMock()
    service.joueurs = MagicMock()
    service.comptes.trouver_par_email.return_value = None
    service.joueurs.creer.return_value = 1
    service.joueurs.trouver.return_value = JOUEUR
    return service


def compte(mot_de_passe="motdepasse"):
    return {"joueur_id": 1, "email": "sami@club.tn", "sel": SEL, "mot_de_passe": hacher(mot_de_passe, SEL)}


# --- S'inscrire -----------------------------------------------------------------

def test_nominal_inscription_cree_joueur_et_compte_avec_mot_de_passe_hache(service):
    joueur = service.inscrire("Sami", 4, "sami@club.tn", "motdepasse")

    service.joueurs.creer.assert_called_once_with("Sami", 4)
    joueur_id, email, mot_de_passe, sel = service.comptes.creer.call_args.args
    assert (joueur_id, email) == (1, "sami@club.tn")
    assert mot_de_passe != "motdepasse"                       # RG11 : jamais en clair
    assert mot_de_passe == hacher("motdepasse", sel)
    service.conn.commit.assert_called_once()
    assert joueur == JOUEUR and "mot_de_passe" not in joueur


def test_inscription_normalise_l_email(service):
    service.inscrire("Sami", 4, "  Sami@Club.TN ", "motdepasse")

    assert service.comptes.creer.call_args.args[1] == "sami@club.tn"


def test_deux_comptes_ont_des_sels_differents(service):
    service.inscrire("A", 4, "a@club.tn", "motdepasse")
    service.inscrire("B", 4, "b@club.tn", "motdepasse")

    (_, _, hache_a, sel_a), (_, _, hache_b, sel_b) = (c.args for c in service.comptes.creer.call_args_list)
    assert sel_a != sel_b and hache_a != hache_b


@pytest.mark.parametrize("email", ["sami", "sami@", "@club.tn", "sami@club", "sami@.tn", "sami@club."])
def test_A1_email_invalide(service, email):
    with pytest.raises(InscriptionInvalideException):
        service.inscrire("Sami", 4, email, "motdepasse")
    service.joueurs.creer.assert_not_called()


def test_A1_mot_de_passe_trop_court(service):
    with pytest.raises(InscriptionInvalideException):
        service.inscrire("Sami", 4, "sami@club.tn", "1234567")
    service.joueurs.creer.assert_not_called()


@pytest.mark.parametrize("niveau", [0, 8])
def test_A1_niveau_invalide(service, niveau):
    with pytest.raises(NiveauInvalideException):
        service.inscrire("Sami", niveau, "sami@club.tn", "motdepasse")
    service.joueurs.creer.assert_not_called()


def test_A2_email_deja_utilise(service):
    service.comptes.trouver_par_email.return_value = compte()

    with pytest.raises(EmailDejaUtiliseException):
        service.inscrire("Sami", 4, "sami@club.tn", "motdepasse")
    service.joueurs.creer.assert_not_called()


def test_A2_inscriptions_simultanees_la_contrainte_unique_tranche(service):
    service.comptes.creer.side_effect = sqlite3.IntegrityError("UNIQUE constraint failed: comptes.email")

    with pytest.raises(EmailDejaUtiliseException):
        service.inscrire("Sami", 4, "sami@club.tn", "motdepasse")
    service.conn.rollback.assert_called_once()
    service.conn.commit.assert_not_called()


# --- S'authentifier ---------------------------------------------------------------

def test_nominal_connexion_renvoie_un_jeton(service):
    service.comptes.trouver_par_email.return_value = compte("motdepasse")

    resultat = service.connecter("Sami@Club.tn", "motdepasse")

    service.comptes.trouver_par_email.assert_called_once_with("sami@club.tn")
    jeton = resultat["jeton"]
    assert len(jeton) >= 32
    service.comptes.creer_session.assert_called_once_with(jeton, 1)
    assert resultat["joueur"] == JOUEUR


def test_A3_mauvais_mot_de_passe(service):
    service.comptes.trouver_par_email.return_value = compte("motdepasse")

    with pytest.raises(IdentifiantsIncorrectsException) as erreur:
        service.connecter("sami@club.tn", "mauvais-mdp")
    service.comptes.creer_session.assert_not_called()
    assert str(erreur.value) == "Email ou mot de passe incorrect"


def test_A3_email_inconnu_meme_message(service):
    with pytest.raises(IdentifiantsIncorrectsException) as erreur:
        service.connecter("inconnu@club.tn", "motdepasse")
    service.comptes.creer_session.assert_not_called()
    assert str(erreur.value) == "Email ou mot de passe incorrect"      # RG12


def test_joueur_connecte_avec_jeton_valide(service):
    service.comptes.joueur_de_session.return_value = 1

    assert service.joueur_connecte("jeton") == JOUEUR


@pytest.mark.parametrize("jeton", [None, "", "inconnu"])
def test_A4_jeton_absent_ou_inconnu(service, jeton):
    service.comptes.joueur_de_session.return_value = None

    with pytest.raises(NonAuthentifieException):
        service.joueur_connecte(jeton)


def test_deconnexion_revoque_le_jeton(service):
    service.comptes.supprimer_session.return_value = True

    service.deconnecter("jeton")

    service.comptes.supprimer_session.assert_called_once_with("jeton")


def test_A4_deconnexion_avec_jeton_inconnu(service):
    service.comptes.supprimer_session.return_value = False

    with pytest.raises(NonAuthentifieException):
        service.deconnecter("inconnu")
