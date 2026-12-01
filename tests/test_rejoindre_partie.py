"""Tests d'intégration de UC8 – Rejoindre une partie (contrôleur -> service -> base)."""
from concurrent.futures import ThreadPoolExecutor


def rejoindre(client, partie_id, joueur_id):
    return client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id})


def test_rejoindre_une_partie_ouverte(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(niveau_min=3, niveau_max=5)

    reponse = rejoindre(client, partie_id, creer_joueur("Sami", 4))

    assert reponse.status_code == 201
    assert reponse.json()["places_libres"] == 2
    assert len(reponse.json()["joueurs"]) == 2


def test_la_4e_place_rend_la_partie_complete(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie()

    for nom in ("A", "B", "C"):
        reponse = rejoindre(client, partie_id, creer_joueur(nom, 4))

    assert reponse.json()["statut"] == "COMPLETE"
    assert reponse.json()["places_libres"] == 0
    assert rejoindre(client, partie_id, creer_joueur("D", 4)).status_code == 409


def test_partie_inexistante_renvoie_404(client, creer_joueur):
    assert rejoindre(client, 999, creer_joueur()).status_code == 404


def test_moins_de_6_heures_avant_renvoie_409(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=5)

    assert rejoindre(client, partie_id, creer_joueur()).status_code == 409


def test_niveau_incompatible_renvoie_403(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(niveau_min=3, niveau_max=5)

    assert rejoindre(client, partie_id, creer_joueur("Débutant", 1)).status_code == 403


def test_deja_inscrit_renvoie_409(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie()
    joueur_id = creer_joueur()
    rejoindre(client, partie_id, joueur_id)

    assert rejoindre(client, partie_id, joueur_id).status_code == 409


def test_derniere_place_disputee_un_seul_gagnant(client, creer_partie, creer_joueur):
    """Risque technique de UC8 (RG7) : 5 joueurs demandent la dernière place en même temps."""
    partie_id, _ = creer_partie()
    rejoindre(client, partie_id, creer_joueur("A", 4))
    rejoindre(client, partie_id, creer_joueur("B", 4))          # il reste 1 place
    candidats = [creer_joueur(f"Candidat {i}", 4) for i in range(5)]

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = list(pool.map(lambda j: rejoindre(client, partie_id, j).status_code, candidats))

    assert codes.count(201) == 1
    assert codes.count(409) == 4
    partie = client.get(f"/parties/{partie_id}").json()
    assert partie["statut"] == "COMPLETE"
    assert len(partie["joueurs"]) == 4
