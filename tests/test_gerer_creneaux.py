
"""Tests d'intégration UC6 : gestion des créneaux."""

def creer_gerant(client, conn, email="gerant_creneau@club.tn"):
    """Crée un compte gérant et retourne ses headers."""

    inscription = client.post(
        "/auth/inscription",
        json={
            "nom": "Gerant Test",
            "niveau": 4,
            "email": email,
            "mot_de_passe": "motdepasse123"
        }
    )

    assert inscription.status_code == 201

    joueur_id = inscription.json()["id"]

    conn.execute(
        "UPDATE comptes SET role = 'GERANT' WHERE joueur_id = ?",
        (joueur_id,)
    )

    connexion = client.post(
        "/auth/connexion",
        json={
            "email": email,
            "mot_de_passe": "motdepasse123"
        }
    )

    assert connexion.status_code == 200

    return {
        "Authorization": f"Bearer {connexion.json()['jeton']}"
    }


def creer_joueur(client, email="joueur_creneau@club.tn"):
    """Crée un joueur et retourne ses headers."""

    inscription = client.post(
        "/auth/inscription",
        json={
            "nom": "Joueur Test",
            "niveau": 4,
            "email": email,
            "mot_de_passe": "motdepasse123"
        }
    )

    assert inscription.status_code == 201

    connexion = client.post(
        "/auth/connexion",
        json={
            "email": email,
            "mot_de_passe": "motdepasse123"
        }
    )

    assert connexion.status_code == 200

    return {
        "Authorization": f"Bearer {connexion.json()['jeton']}"
    }


def creer_terrain(client, headers):
    """Crée un terrain pour les tests de créneaux."""

    response = client.post(
        "/terrains",
        json={"nom": "Terrain Test"},
        headers=headers
    )

    assert response.status_code == 201

    return response.json()["id"]


def creer_creneau(client, headers, terrain_id):
    """Crée un créneau de test."""

    return client.post(
        "/creneaux/gestion",
        json={
            "terrain_id": terrain_id,
            "date": "2030-05-15",
            "heure_debut": "10:00",
            "heure_fin": "11:30",
            "prix": 40.0
        },
        headers=headers
    )


def test_gerant_peut_creer_creneau(client, conn):
    """Le gérant peut créer un créneau avec un prix."""

    headers = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers)

    response = creer_creneau(client, headers, terrain_id)

    assert response.status_code == 201
    assert response.json()["terrain"] == "Terrain Test"
    assert response.json()["prix"] == 40.0
    assert response.json()["statut"] == "LIBRE"


def test_gerant_peut_modifier_creneau(client, conn):
    """Le gérant peut modifier les horaires et le prix."""

    headers = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers)

    creation = creer_creneau(client, headers, terrain_id)
    creneau_id = creation.json()["id"]

    response = client.put(
        f"/creneaux/{creneau_id}",
        json={
            "terrain_id": terrain_id,
            "date": "2030-05-16",
            "heure_debut": "14:00",
            "heure_fin": "15:30",
            "prix": 55.0
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["date"] == "2030-05-16"
    assert response.json()["heure_debut"] == "14:00"
    assert response.json()["prix"] == 55.0


def test_gerant_peut_supprimer_creneau_libre(client, conn):
    """Un créneau libre sans historique peut être supprimé."""

    headers = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers)

    creation = creer_creneau(client, headers, terrain_id)
    creneau_id = creation.json()["id"]

    response = client.delete(
        f"/creneaux/{creneau_id}",
        headers=headers
    )

    assert response.status_code == 204

    resultat = conn.execute(
        "SELECT * FROM creneaux WHERE id = ?",
        (creneau_id,)
    ).fetchone()

    assert resultat is None


def test_gerant_ne_peut_pas_supprimer_creneau_reserve(client, conn):
    """Un créneau réservé ne peut pas être supprimé."""

    headers = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers)

    creation = creer_creneau(client, headers, terrain_id)
    creneau_id = creation.json()["id"]

    # Simulation d'une réservation existante.
    conn.execute(
        "UPDATE creneaux SET statut = 'RESERVE' WHERE id = ?",
        (creneau_id,)
    )

    response = client.delete(
        f"/creneaux/{creneau_id}",
        headers=headers
    )

    assert response.status_code == 409

    resultat = conn.execute(
        "SELECT statut FROM creneaux WHERE id = ?",
        (creneau_id,)
    ).fetchone()

    assert resultat["statut"] == "RESERVE"


def test_joueur_ne_peut_pas_creer_creneau(client, conn):
    """Un joueur reçoit HTTP 403."""

    headers_gerant = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers_gerant)

    headers_joueur = creer_joueur(client)

    response = creer_creneau(client, headers_joueur, terrain_id)

    assert response.status_code == 403


def test_joueur_ne_peut_pas_supprimer_creneau(client, conn):
    """Un joueur ne peut pas supprimer un créneau."""

    headers_gerant = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers_gerant)

    creation = creer_creneau(client, headers_gerant, terrain_id)
    creneau_id = creation.json()["id"]

    headers_joueur = creer_joueur(client)

    response = client.delete(
        f"/creneaux/{creneau_id}",
        headers=headers_joueur
    )

    assert response.status_code == 403


def test_utilisateur_non_authentifie_ne_peut_pas_creer_creneau(
    client, conn
):
    """Un utilisateur sans authentification reçoit HTTP 401."""

    headers_gerant = creer_gerant(client, conn)
    terrain_id = creer_terrain(client, headers_gerant)

    response = creer_creneau(client, {}, terrain_id)

    assert response.status_code == 401
