"""Tests d'intégration de la règle des 6 heures et de « quitter une partie » (ticket #15).

Contrôleur -> service -> base SQLite. Les créneaux sont placés à N heures de maintenant
avec la fixture `creer_partie(dans_heures=N)` de conftest.py.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from app.planificateur import annuler_parties_sans_decision
from app.repositories.creneau_repository import CreneauRepository
from app.repositories.partie_repository import PartieRepository
from app.repositories.reservation_repository import ReservationRepository


def rejoindre(client, partie_id, joueur_id):
    return client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id})


def quitter(client, partie_id, joueur_id):
    return client.delete(f"/parties/{partie_id}/joueurs/{joueur_id}")


def decider(client, partie_id, organisateur_id, choix):
    return client.post(f"/parties/{partie_id}/decision",
                       json={"organisateur_id": organisateur_id, "choix": choix})


def inscrire_directement(conn, partie_id, joueur_id):
    """Inscrit un joueur sans passer par l'API (utile quand le créneau est déjà à moins de 6 h)."""
    parties = PartieRepository(conn)
    assert parties.prendre_place_si_libre(partie_id)
    parties.ajouter_participant(partie_id, joueur_id)


def statut_creneau(conn, partie_id):
    creneau_id = PartieRepository(conn).trouver(partie_id)["creneau_id"]
    return CreneauRepository(conn).trouver(creneau_id)["statut"]


# --- Quitter une partie -------------------------------------------------------

def test_quitter_libere_la_place(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=48)
    joueur_id = creer_joueur("Sami", 4)
    rejoindre(client, partie_id, joueur_id)

    reponse = quitter(client, partie_id, joueur_id)

    assert reponse.status_code == 200
    assert reponse.json()["places_libres"] == 3
    assert joueur_id not in [j["id"] for j in reponse.json()["joueurs"]]


def test_quitter_une_partie_complete_la_rouvre(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=48)
    joueurs = [creer_joueur(nom, 4) for nom in ("A", "B", "C")]
    for joueur_id in joueurs:
        rejoindre(client, partie_id, joueur_id)

    reponse = quitter(client, partie_id, joueurs[0])

    assert reponse.json()["statut"] == "OUVERTE"
    assert reponse.json()["places_libres"] == 1
    assert rejoindre(client, partie_id, creer_joueur("D", 4)).status_code == 201   # la place est reprise


def test_l_organisateur_ne_peut_pas_quitter_renvoie_403(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=48)

    assert quitter(client, partie_id, organisateur_id).status_code == 403


def test_quitter_apres_h6_renvoie_409(client, conn, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=5)
    joueur_id = creer_joueur("Sami", 4)
    inscrire_directement(conn, partie_id, joueur_id)

    assert quitter(client, partie_id, joueur_id).status_code == 409


def test_quitter_sans_etre_inscrit_renvoie_404(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=48)

    assert quitter(client, partie_id, creer_joueur()).status_code == 404


def test_quitter_partie_inexistante_renvoie_404(client, creer_joueur):
    assert quitter(client, 999, creer_joueur()).status_code == 404


def test_quitter_deux_fois_en_meme_temps_ne_rend_qu_une_place(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=48)
    joueur_id = creer_joueur("Sami", 4)
    rejoindre(client, partie_id, joueur_id)

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = sorted(pool.map(lambda _: quitter(client, partie_id, joueur_id).status_code, range(5)))

    assert codes == [200, 404, 404, 404, 404]
    assert client.get(f"/parties/{partie_id}").json()["places_libres"] == 3


# --- Décision de l'organisateur à H-6 ---------------------------------------

def test_maintenir_apres_h6(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=5)

    reponse = decider(client, partie_id, organisateur_id, "MAINTENIR")

    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "MAINTENUE"


def test_annuler_apres_h6_libere_le_creneau(client, conn, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=5)

    reponse = decider(client, partie_id, organisateur_id, "ANNULER")

    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "ANNULEE"
    assert statut_creneau(conn, partie_id) == "LIBRE"


def test_annuler_passe_la_reservation_de_l_organisateur_annulee(client, conn, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=5)
    creneau_id = PartieRepository(conn).trouver(partie_id)["creneau_id"]
    ReservationRepository(conn).creer(organisateur_id, creneau_id, "EN_ATTENTE_PAIEMENT")

    decider(client, partie_id, organisateur_id, "ANNULER")

    # trouver_par_creneau ne renvoie que les réservations actives depuis l'UC5 : on lit directement la table
    statut = conn.execute("SELECT statut FROM reservations WHERE creneau_id = ?", (creneau_id,)).fetchone()["statut"]
    assert statut == "ANNULEE"


def test_un_creneau_libere_par_l_annulation_peut_etre_reserve_a_nouveau(client, conn, creer_partie, creer_joueur):
    partie_id, organisateur_id = creer_partie(dans_heures=5)
    creneau_id = PartieRepository(conn).trouver(partie_id)["creneau_id"]
    ReservationRepository(conn).creer(organisateur_id, creneau_id, "EN_ATTENTE_PAIEMENT")
    decider(client, partie_id, organisateur_id, "ANNULER")

    reponse = client.post("/reservations", json={"joueur_id": creer_joueur(), "creneau_id": creneau_id})

    assert reponse.status_code == 201


def test_seul_l_organisateur_decide_renvoie_403(client, creer_partie, creer_joueur):
    partie_id, _ = creer_partie(dans_heures=5)

    assert decider(client, partie_id, creer_joueur(), "ANNULER").status_code == 403


def test_decider_avant_h6_renvoie_409(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=48)

    assert decider(client, partie_id, organisateur_id, "MAINTENIR").status_code == 409


def test_decider_apres_h2_renvoie_409(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=1)

    assert decider(client, partie_id, organisateur_id, "MAINTENIR").status_code == 409


def test_decider_une_partie_complete_renvoie_409(client, conn, creer_partie, creer_joueur):
    partie_id, organisateur_id = creer_partie(dans_heures=5)
    for nom in ("A", "B", "C"):
        inscrire_directement(conn, partie_id, creer_joueur(nom, 4))

    assert decider(client, partie_id, organisateur_id, "ANNULER").status_code == 409


def test_decider_deux_fois_renvoie_409(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=5)
    decider(client, partie_id, organisateur_id, "MAINTENIR")

    assert decider(client, partie_id, organisateur_id, "ANNULER").status_code == 409


def test_choix_invalide_renvoie_422(client, creer_partie):
    partie_id, organisateur_id = creer_partie(dans_heures=5)

    assert decider(client, partie_id, organisateur_id, "REPORTER").status_code == 422


def test_decider_partie_inexistante_renvoie_404(client, creer_joueur):
    assert decider(client, 999, creer_joueur(), "MAINTENIR").status_code == 404


# --- Annulation automatique à H-2 -------------------------------------------

def test_annulation_automatique_a_h2(client, conn, creer_partie):
    a_annuler, _ = creer_partie(dans_heures=1)        # H-2 dépassé, pas de décision
    trop_tot, _ = creer_partie(dans_heures=5)         # entre H-6 et H-2 : l'organisateur peut encore décider
    maintenue, organisateur_id = creer_partie(dans_heures=5)
    decider(client, maintenue, organisateur_id, "MAINTENIR")

    annulees = annuler_parties_sans_decision()

    assert annulees == [a_annuler]
    assert client.get(f"/parties/{a_annuler}").json()["statut"] == "ANNULEE"
    assert statut_creneau(conn, a_annuler) == "LIBRE"
    assert client.get(f"/parties/{trop_tot}").json()["statut"] == "OUVERTE"
    assert client.get(f"/parties/{maintenue}").json()["statut"] == "MAINTENUE"


def test_annulation_automatique_quand_l_heure_h2_arrive(client, creer_partie):
    partie_id, _ = creer_partie(dans_heures=5)

    assert annuler_parties_sans_decision(datetime.now()) == []
    assert annuler_parties_sans_decision(datetime.now() + timedelta(hours=3, minutes=1)) == [partie_id]


def test_une_partie_annulee_disparait_de_la_liste(client, creer_partie):
    partie_id, _ = creer_partie(dans_heures=1)
    annuler_parties_sans_decision()

    assert partie_id not in [p["id"] for p in client.get("/parties").json()]
