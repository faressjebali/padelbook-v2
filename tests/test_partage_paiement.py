"""Tests d'intégration #16 – Partage du paiement en 4 (contrôleur -> service -> base SQLite).

La partie est construite uniquement par l'API (UC9 -> UC3 -> UC7 -> UC8), puis chaque
joueur paie sa part. Le système de paiement externe est remplacé par le bouchon de l'UC4.
"""
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.controllers.paiement_controller import get_passerelle
from tests.test_payer_reservation import BouchonPaiement


@pytest.fixture
def bouchon(client):
    """bouchon(accepte=..., indisponible=..., delai=...) installe le bouchon dans l'API."""
    def _installer(**options):
        b = BouchonPaiement(**options)
        client.app.dependency_overrides[get_passerelle] = lambda: b
        return b
    yield _installer
    client.app.dependency_overrides.clear()


# --- Appels HTTP ---------------------------------------------------------------

def inscrire(client, nom, niveau=4):
    return client.post("/joueurs", json={"nom": nom, "niveau": niveau}).json()["id"]


def rejoindre(client, partie_id, joueur_id):
    return client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id})


def payer_part(client, partie_id, joueur_id, jeton="tok_test"):
    return client.post(f"/parties/{partie_id}/paiement", json={"joueur_id": joueur_id, "jeton_paiement": jeton})


def etat(client, partie_id):
    return client.get(f"/parties/{partie_id}/paiement").json()


@pytest.fixture
def partie(client, creer_creneau):
    """partie(nb_joueurs=4) -> (partie_id, reservation_id, [organisateur, joueurs...]) par l'API.

    Avec 4 joueurs la partie est COMPLETE ; avec moins elle reste OUVERTE.
    Le créneau coûte 40 € (fixture creer_creneau) : une part = 10 €.
    """
    def _creer(nb_joueurs=4):
        creneau = creer_creneau(48)
        organisateur = inscrire(client, "Organisateur")
        reservation = client.post("/reservations", json={"joueur_id": organisateur, "creneau_id": creneau})
        partie_id = client.post("/parties", json={"organisateur_id": organisateur, "creneau_id": creneau,
                                                  "niveau_min": 3, "niveau_max": 5}).json()["id"]
        joueurs = [organisateur]
        for i in range(nb_joueurs - 1):
            joueur = inscrire(client, f"Joueur {i + 1}")
            assert rejoindre(client, partie_id, joueur).status_code == 201
            joueurs.append(joueur)
        return partie_id, reservation.json()["id"], joueurs
    return _creer


def statut_reservation(conn, reservation_id):
    return conn.execute("SELECT statut FROM reservations WHERE id = ?", (reservation_id,)).fetchone()["statut"]


# --- Scénario nominal ----------------------------------------------------------

def test_chaque_joueur_paie_sa_part_et_la_reservation_est_confirmee(client, conn, bouchon, partie):
    b = bouchon(accepte=True)
    partie_id, reservation_id, joueurs = partie()

    for joueur in joueurs[:3]:
        assert payer_part(client, partie_id, joueur).status_code == 200
    assert statut_reservation(conn, reservation_id) == "EN_ATTENTE_PAIEMENT"   # il manque une part

    reponse = payer_part(client, partie_id, joueurs[3])

    assert reponse.status_code == 200
    assert reponse.json()["reservation"]["statut"] == "CONFIRMEE"
    assert reponse.json()["reste_a_payer"] == 0
    assert [p["statut"] for p in reponse.json()["parts"]] == ["ACCEPTE"] * 4
    assert [montant for montant, _, _ in b.appels] == [10.0] * 4               # 40 € / 4
    assert b.appels[0][1] == f"partie-{partie_id}-joueur-{joueurs[0]}"


def test_l_etat_indique_la_part_de_chacun_avant_paiement(client, bouchon, partie):
    bouchon()
    partie_id, _, joueurs = partie()

    e = etat(client, partie_id)

    assert e["payable"] is True
    assert e["prix"] == 40.0
    assert e["reste_a_payer"] == 40.0
    assert [(p["joueur_id"], p["places"], p["montant"], p["statut"]) for p in e["parts"]] == [
        (j, 1, 10.0, "A_PAYER") for j in joueurs]


def test_partie_maintenue_l_organisateur_paie_les_places_vides(client, conn, bouchon, partie):
    """RG8 : à H-6, l'organisateur a choisi de maintenir une partie à 2 joueurs."""
    b = bouchon(accepte=True)
    partie_id, reservation_id, (organisateur, joueur) = partie(nb_joueurs=2)
    conn.execute("UPDATE parties SET statut = 'MAINTENUE' WHERE id = ?", (partie_id,))   # décision RG8

    assert payer_part(client, partie_id, joueur).status_code == 200
    reponse = payer_part(client, partie_id, organisateur)

    assert [montant for montant, _, _ in b.appels] == [10.0, 30.0]           # sa place + 2 places vides
    assert reponse.json()["parts"][0]["places"] == 3
    assert statut_reservation(conn, reservation_id) == "CONFIRMEE"


# --- La partie doit être COMPLETE (ou MAINTENUE) ---------------------------------

def test_partie_encore_ouverte_renvoie_409(client, bouchon, partie):
    b = bouchon()
    partie_id, _, joueurs = partie(nb_joueurs=3)

    assert payer_part(client, partie_id, joueurs[0]).status_code == 409
    assert b.appels == []
    assert etat(client, partie_id)["payable"] is False


def test_partie_inexistante_renvoie_404(client, bouchon):
    b = bouchon()

    assert payer_part(client, 999, 1).status_code == 404
    assert client.get("/parties/999/paiement").status_code == 404
    assert b.appels == []


def test_joueur_non_inscrit_renvoie_404(client, bouchon, partie):
    b = bouchon()
    partie_id, _, _ = partie()

    assert payer_part(client, partie_id, inscrire(client, "Intrus")).status_code == 404
    assert b.appels == []


def test_jeton_vide_renvoie_422(client, bouchon, partie):
    bouchon()
    partie_id, _, joueurs = partie()

    assert payer_part(client, partie_id, joueurs[0], jeton="").status_code == 422


# --- Refus, indisponibilité, double paiement -----------------------------------

def test_payer_sa_part_deux_fois_renvoie_409(client, bouchon, partie):
    b = bouchon(accepte=True)
    partie_id, _, joueurs = partie()
    payer_part(client, partie_id, joueurs[1])

    assert payer_part(client, partie_id, joueurs[1]).status_code == 409
    assert len(b.appels) == 1


def test_part_refusee_renvoie_402_et_le_joueur_peut_reessayer(client, conn, bouchon, partie):
    bouchon(accepte=False)
    partie_id, reservation_id, joueurs = partie()

    assert payer_part(client, partie_id, joueurs[1]).status_code == 402
    # Contrairement à l'UC4, un refus n'annule rien : la partie et la réservation restent.
    assert statut_reservation(conn, reservation_id) == "EN_ATTENTE_PAIEMENT"
    assert etat(client, partie_id)["statut_partie"] == "COMPLETE"
    refus = conn.execute("SELECT statut, motif FROM parts_paiement WHERE partie_id = ?", (partie_id,)).fetchall()
    assert [tuple(r) for r in refus] == [("REFUSE", "Carte refusée")]

    bouchon(accepte=True)
    assert payer_part(client, partie_id, joueurs[1]).status_code == 200


def test_systeme_indisponible_renvoie_503_et_le_joueur_peut_reessayer(client, conn, bouchon, partie):
    bouchon(indisponible=True)
    partie_id, _, joueurs = partie()

    assert payer_part(client, partie_id, joueurs[1]).status_code == 503
    assert conn.execute("SELECT COUNT(*) FROM parts_paiement").fetchone()[0] == 0

    bouchon(accepte=True)
    assert payer_part(client, partie_id, joueurs[1]).status_code == 200


# --- Cohérence avec UC4, UC7 et « quitter » -------------------------------------

def test_payer_toute_la_reservation_uc4_est_refuse_sur_une_partie(client, bouchon, partie):
    b = bouchon()
    partie_id, reservation_id, joueurs = partie(nb_joueurs=1)               # partie OUVERTE

    reponse = client.post(f"/reservations/{reservation_id}/paiement",
                          json={"joueur_id": joueurs[0], "jeton_paiement": "tok_test"})

    assert reponse.status_code == 409
    assert f"/parties/{partie_id}/paiement" in reponse.json()["detail"]
    assert b.appels == []


def test_ouvrir_une_partie_sur_une_reservation_deja_payee_renvoie_409(client, bouchon, creer_creneau):
    bouchon(accepte=True)
    organisateur = inscrire(client, "Organisateur")
    creneau = creer_creneau(48)
    reservation_id = client.post("/reservations", json={"joueur_id": organisateur, "creneau_id": creneau}).json()["id"]
    client.post(f"/reservations/{reservation_id}/paiement",
                json={"joueur_id": organisateur, "jeton_paiement": "tok_test"})       # UC4 : payé en entier

    reponse = client.post("/parties", json={"organisateur_id": organisateur, "creneau_id": creneau,
                                            "niveau_min": 3, "niveau_max": 5})

    assert reponse.status_code == 409


def test_apres_une_part_payee_personne_ne_peut_quitter(client, bouchon, partie):
    """Pas de remboursement (RG3) : une fois le paiement commencé, la partie reste COMPLETE."""
    bouchon(accepte=True)
    partie_id, _, joueurs = partie()
    payer_part(client, partie_id, joueurs[1])

    assert client.delete(f"/parties/{partie_id}/joueurs/{joueurs[1]}").status_code == 409   # a payé
    assert client.delete(f"/parties/{partie_id}/joueurs/{joueurs[2]}").status_code == 409   # n'a pas payé
    assert etat(client, partie_id)["statut_partie"] == "COMPLETE"


def test_quitter_reste_possible_tant_que_personne_n_a_paye(client, bouchon, partie):
    bouchon()
    partie_id, _, joueurs = partie()

    assert client.delete(f"/parties/{partie_id}/joueurs/{joueurs[2]}").status_code == 200


# --- Concurrence ---------------------------------------------------------------

def test_double_clic_sur_payer_ma_part_ne_debite_qu_une_fois(client, bouchon, partie):
    b = bouchon(accepte=True, delai=0.2)          # l'appel externe dure : les requêtes se chevauchent
    partie_id, _, joueurs = partie()

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = sorted(pool.map(lambda _: payer_part(client, partie_id, joueurs[1]).status_code, range(5)))

    assert codes == [200, 409, 409, 409, 409]
    assert len(b.appels) == 1


def test_les_4_joueurs_paient_en_meme_temps(client, conn, bouchon, partie):
    """Les 4 dernières parts arrivent ensemble : la réservation est confirmée une fois, rien n'est perdu."""
    b = bouchon(accepte=True, delai=0.2)
    partie_id, reservation_id, joueurs = partie()

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(lambda j: payer_part(client, partie_id, j).status_code, joueurs))

    assert codes == [200] * 4
    assert len(b.appels) == 4
    assert statut_reservation(conn, reservation_id) == "CONFIRMEE"
    assert etat(client, partie_id)["reste_a_payer"] == 0
