"""Tests d'intégration de « Lister et filtrer les parties ouvertes » (#13) :
GET /parties?niveau= (contrôleur -> service -> repository -> base)."""
from app.repositories.partie_repository import PartieRepository


def lister(client, niveau=None):
    params = {} if niveau is None else {"niveau": niveau}
    reponse = client.get("/parties", params=params)
    assert reponse.status_code == 200
    return reponse.json()


def test_liste_une_partie_ouverte_avec_ses_infos(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=48, niveau_min=3, niveau_max=5)

    parties = lister(client)

    assert len(parties) == 1
    p = parties[0]
    assert p["id"] == partie_id
    assert p["organisateur_id"] == organisateur_id
    assert p["terrain"] == "Terrain 1"
    assert p["date"] and p["heure_debut"]
    assert p["places_libres"] == 3
    assert (p["niveau_min"], p["niveau_max"]) == (3, 5)
    assert p["statut"] == "OUVERTE"


def test_aucune_partie_renvoie_une_liste_vide(client):
    assert lister(client) == []


def test_exclut_les_parties_a_moins_de_6_heures(client, creer_partie):
    creer_partie(dans_heures=5)
    loin, _ = creer_partie(dans_heures=30)

    assert [p["id"] for p in lister(client)] == [loin]


def test_exclut_les_parties_qui_ne_sont_plus_ouvertes(client, conn, creer_partie):
    complete, _ = creer_partie()
    annulee, _ = creer_partie()
    ouverte, _ = creer_partie()
    PartieRepository(conn).changer_statut(complete, "COMPLETE")
    PartieRepository(conn).changer_statut(annulee, "ANNULEE")

    assert [p["id"] for p in lister(client)] == [ouverte]


def test_filtre_sur_le_niveau(client, creer_partie):
    debutants, _ = creer_partie(niveau_min=1, niveau_max=3)
    intermediaires, _ = creer_partie(niveau_min=3, niveau_max=5)
    confirmes, _ = creer_partie(niveau_min=5, niveau_max=7)

    assert [p["id"] for p in lister(client, niveau=4)] == [intermediaires]
    assert sorted(p["id"] for p in lister(client, niveau=3)) == sorted([debutants, intermediaires])
    assert sorted(p["id"] for p in lister(client, niveau=5)) == sorted([intermediaires, confirmes])


def test_niveau_aux_bornes_de_la_fourchette(client, creer_partie):
    partie_id, _ = creer_partie(niveau_min=3, niveau_max=5)

    assert [p["id"] for p in lister(client, niveau=3)] == [partie_id]
    assert [p["id"] for p in lister(client, niveau=5)] == [partie_id]
    assert lister(client, niveau=2) == []
    assert lister(client, niveau=6) == []


def test_tri_par_date_de_creneau(client, creer_partie):
    dans_3_jours, _ = creer_partie(dans_heures=72)
    demain, _ = creer_partie(dans_heures=24)
    dans_2_jours, _ = creer_partie(dans_heures=48)

    assert [p["id"] for p in lister(client)] == [demain, dans_2_jours, dans_3_jours]


def test_places_libres_a_jour_apres_un_joueur_qui_rejoint(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(niveau_min=3, niveau_max=5)
    client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": creer_joueur("Sami", 4)})

    assert lister(client)[0]["places_libres"] == 2
