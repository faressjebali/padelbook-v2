"""Tests d'integration UC5 - Annuler une reservation."""

from app.database import connect


def reserver(client, joueur_id, creneau_id):
    return client.post(
        "/reservations",
        json={
            "joueur_id": joueur_id,
            "creneau_id": creneau_id,
        },
    )


def annuler(client, reservation_id, joueur_id):
    return client.post(
        f"/reservations/{reservation_id}/annuler",
        json={"joueur_id": joueur_id},
    )


def statut_creneau(creneau_id):
    conn = connect()
    try:
        return conn.execute(
            "SELECT statut FROM creneaux WHERE id = ?",
            (creneau_id,),
        ).fetchone()["statut"]
    finally:
        conn.close()


def statut_reservation(reservation_id):
    conn = connect()
    try:
        return conn.execute(
            "SELECT statut FROM reservations WHERE id = ?",
            (reservation_id,),
        ).fetchone()["statut"]
    finally:
        conn.close()


def test_annulation_par_proprietaire(client, creneau_libre):
    reservation = reserver(client, 1, creneau_libre)
    assert reservation.status_code == 201

    reservation_id = reservation.json()["id"]
    reponse = annuler(client, reservation_id, 1)

    assert reponse.status_code == 200


def test_reservation_devient_annulee(client, creneau_libre):
    reservation_id = reserver(
        client, 1, creneau_libre
    ).json()["id"]

    reponse = annuler(client, reservation_id, 1)

    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "ANNULEE"
    assert statut_reservation(reservation_id) == "ANNULEE"


def test_creneau_redevient_libre(client, creneau_libre):
    reservation_id = reserver(
        client, 1, creneau_libre
    ).json()["id"]

    assert statut_creneau(creneau_libre) == "RESERVE"
    assert annuler(client, reservation_id, 1).status_code == 200
    assert statut_creneau(creneau_libre) == "LIBRE"


def test_annulation_autre_joueur_403(client, creneau_libre):
    reservation_id = reserver(
        client, 1, creneau_libre
    ).json()["id"]

    reponse = annuler(client, reservation_id, 2)

    assert reponse.status_code == 403
    assert statut_creneau(creneau_libre) == "RESERVE"
    assert statut_reservation(reservation_id) == "EN_ATTENTE_PAIEMENT"


def test_reservation_inexistante_404(client):
    assert annuler(client, 999, 1).status_code == 404


def test_double_annulation_409(client, creneau_libre):
    reservation_id = reserver(
        client, 1, creneau_libre
    ).json()["id"]

    assert annuler(client, reservation_id, 1).status_code == 200
    assert annuler(client, reservation_id, 1).status_code == 409
    assert statut_creneau(creneau_libre) == "LIBRE"


def test_reserver_apres_annulation(client, creneau_libre):
    ancienne_id = reserver(
        client, 1, creneau_libre
    ).json()["id"]

    assert annuler(client, ancienne_id, 1).status_code == 200

    nouvelle = reserver(client, 2, creneau_libre)

    assert nouvelle.status_code == 201
    assert nouvelle.json()["id"] != ancienne_id
    assert statut_reservation(ancienne_id) == "ANNULEE"
    assert statut_creneau(creneau_libre) == "RESERVE"


def test_double_annulation_ne_libere_pas_nouvelle_reservation(
    client, creneau_libre
):
    ancienne_id = reserver(
        client, 1, creneau_libre
    ).json()["id"]

    assert annuler(client, ancienne_id, 1).status_code == 200

    nouvelle = reserver(client, 2, creneau_libre)
    assert nouvelle.status_code == 201

    assert annuler(client, ancienne_id, 1).status_code == 409
    assert statut_creneau(creneau_libre) == "RESERVE"
    assert statut_reservation(
        nouvelle.json()["id"]
    ) == "EN_ATTENTE_PAIEMENT"