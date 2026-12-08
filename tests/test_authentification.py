"""Tests d'intégration de UC1 – S'inscrire / s'authentifier (contrôleur -> service -> base)."""
from concurrent.futures import ThreadPoolExecutor

import pytest


def inscrire(client, email="sami@club.tn", mot_de_passe="motdepasse", nom="Sami", niveau=4):
    return client.post("/auth/inscription",
                       json={"nom": nom, "niveau": niveau, "email": email, "mot_de_passe": mot_de_passe})


def connecter(client, email="sami@club.tn", mot_de_passe="motdepasse"):
    return client.post("/auth/connexion", json={"email": email, "mot_de_passe": mot_de_passe})


def entete(jeton):
    return {"Authorization": f"Bearer {jeton}"}


def test_inscription_renvoie_201_sans_mot_de_passe(client, conn):
    reponse = inscrire(client)

    assert reponse.status_code == 201
    joueur = reponse.json()
    assert joueur["nom"] == "Sami" and joueur["niveau"] == 4
    assert "mot_de_passe" not in joueur
    stocke = conn.execute("SELECT mot_de_passe FROM comptes WHERE joueur_id = ?", (joueur["id"],)).fetchone()
    assert stocke["mot_de_passe"] != "motdepasse"                     # RG11 : stocké haché


@pytest.mark.parametrize("donnees", [
    {"email": "pas-un-email"},
    {"mot_de_passe": "court"},
    {"niveau": 8},
])
def test_donnees_invalides_renvoient_422(client, donnees):
    assert inscrire(client, **donnees).status_code == 422


def test_email_deja_utilise_renvoie_409(client):
    inscrire(client)

    assert inscrire(client, email="SAMI@club.tn", nom="Autre").status_code == 409


def test_inscriptions_simultanees_meme_email_un_seul_compte(client, conn):
    """RG10 : 5 inscriptions en même temps avec le même email -> un seul compte."""
    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = list(pool.map(lambda i: inscrire(client, nom=f"Joueur {i}").status_code, range(5)))

    assert codes.count(201) == 1
    assert codes.count(409) == 4
    assert conn.execute("SELECT COUNT(*) FROM comptes").fetchone()[0] == 1


def test_connexion_renvoie_un_jeton(client):
    joueur_id = inscrire(client).json()["id"]

    reponse = connecter(client)

    assert reponse.status_code == 200
    assert reponse.json()["jeton"]
    assert reponse.json()["joueur"]["id"] == joueur_id


@pytest.mark.parametrize("email, mot_de_passe", [
    ("sami@club.tn", "mauvais-mdp"),
    ("inconnu@club.tn", "motdepasse"),
])
def test_identifiants_incorrects_renvoient_401_meme_message(client, email, mot_de_passe):
    inscrire(client)

    reponse = connecter(client, email, mot_de_passe)

    assert reponse.status_code == 401
    assert reponse.json()["detail"] == "Email ou mot de passe incorrect"


def test_moi_avec_jeton_valide(client):
    inscrire(client)
    jeton = connecter(client).json()["jeton"]

    reponse = client.get("/auth/moi", headers=entete(jeton))

    assert reponse.status_code == 200
    assert reponse.json()["nom"] == "Sami"


@pytest.mark.parametrize("entetes", [{}, {"Authorization": "Bearer inconnu"}, {"Authorization": "Basic abc"}])
def test_moi_sans_jeton_valide_renvoie_401(client, entetes):
    reponse = client.get("/auth/moi", headers=entetes)

    assert reponse.status_code == 401
    assert reponse.headers["WWW-Authenticate"] == "Bearer"


def test_apres_deconnexion_le_jeton_ne_marche_plus(client):
    inscrire(client)
    jeton = connecter(client).json()["jeton"]

    assert client.post("/auth/deconnexion", headers=entete(jeton)).status_code == 204
    assert client.get("/auth/moi", headers=entete(jeton)).status_code == 401
    assert client.post("/auth/deconnexion", headers=entete(jeton)).status_code == 401


def test_le_compte_est_un_joueur_comme_les_autres(client, creer_partie):
    """Lien UC1 -> UC8 : le joueur inscrit par UC1 peut rejoindre une partie de son niveau."""
    partie_id, _ = creer_partie(niveau_min=3, niveau_max=5)
    joueur_id = inscrire(client, niveau=4).json()["id"]

    assert client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id}).status_code == 201
