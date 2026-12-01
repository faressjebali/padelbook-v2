"""Tests d'intégration de UC9 – Gérer son niveau de jeu (contrôleur -> service -> base)."""
import pytest


def inscrire(client, nom="Sami", niveau=4):
    return client.post("/joueurs", json={"nom": nom, "niveau": niveau})


def changer_niveau(client, joueur_id, niveau):
    return client.put(f"/joueurs/{joueur_id}/niveau", json={"niveau": niveau})


def test_inscrire_un_joueur_renvoie_201(client):
    reponse = inscrire(client, "Sami", 4)

    assert reponse.status_code == 201
    assert reponse.json()["nom"] == "Sami"
    assert reponse.json()["niveau"] == 4
    assert "id" in reponse.json()


@pytest.mark.parametrize("niveau", [0, 8])
def test_niveau_hors_limites_renvoie_422(client, niveau):
    assert inscrire(client, niveau=niveau).status_code == 422


def test_changer_niveau_renvoie_200(client):
    joueur_id = inscrire(client, niveau=3).json()["id"]

    reponse = changer_niveau(client, joueur_id, 5)

    assert reponse.status_code == 200
    assert reponse.json()["niveau"] == 5


def test_changer_niveau_hors_limites_renvoie_422_et_ne_modifie_rien(client, conn):
    joueur_id = inscrire(client, niveau=3).json()["id"]

    assert changer_niveau(client, joueur_id, 9).status_code == 422
    assert conn.execute("SELECT niveau FROM joueurs WHERE id = ?", (joueur_id,)).fetchone()["niveau"] == 3


def test_changer_niveau_joueur_inexistant_renvoie_404(client):
    assert changer_niveau(client, 999, 5).status_code == 404


def test_le_nouveau_niveau_compte_pour_rejoindre_une_partie(client, creer_partie):
    """Lien UC9 -> UC8 : un joueur trop faible peut rejoindre après avoir changé de niveau."""
    partie_id, _ = creer_partie(niveau_min=3, niveau_max=5)
    joueur_id = inscrire(client, niveau=1).json()["id"]
    assert client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id}).status_code == 403

    changer_niveau(client, joueur_id, 4)

    assert client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id}).status_code == 201
