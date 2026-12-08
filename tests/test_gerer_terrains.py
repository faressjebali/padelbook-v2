
"""Tests d'intégration UC6 : gestion des terrains."""

def creer_utilisateur(client, conn, email, role="JOUEUR"):
    """Inscrit un utilisateur et prépare son rôle pour les tests."""

    inscription = client.post(
        "/auth/inscription",
        json={
            "nom": "Test User",
            "niveau": 4,
            "email": email,
            "mot_de_passe": "motdepasse123"
        }
    )

    assert inscription.status_code == 201

    joueur_id = inscription.json()["id"]

    # Attribution administrative du rôle pour les tests.
    conn.execute(
        "UPDATE comptes SET role = ? WHERE joueur_id = ?",
        (role, joueur_id)
    )

    connexion = client.post(
        "/auth/connexion",
        json={
            "email": email,
            "mot_de_passe": "motdepasse123"
        }
    )

    assert connexion.status_code == 200

    jeton = connexion.json()["jeton"]

    return {"Authorization": f"Bearer {jeton}"}


def test_gerant_peut_creer_terrain(client, conn):
    """Un gérant peut créer un terrain."""

    headers = creer_utilisateur(
        client, conn, "gerant1@club.tn", "GERANT"
    )

    response = client.post(
        "/terrains",
        json={"nom": "Terrain Premium"},
        headers=headers
    )

    assert response.status_code == 201
    assert response.json()["nom"] == "Terrain Premium"
    assert response.json()["id"] > 0


def test_joueur_ne_peut_pas_creer_terrain(client, conn):
    """Un joueur authentifié reçoit HTTP 403."""

    headers = creer_utilisateur(
        client, conn, "joueur1@club.tn"
    )

    response = client.post(
        "/terrains",
        json={"nom": "Terrain Interdit"},
        headers=headers
    )

    assert response.status_code == 403


def test_utilisateur_non_authentifie_ne_peut_pas_creer_terrain(client):
    """Un utilisateur sans jeton reçoit HTTP 401."""

    response = client.post(
        "/terrains",
        json={"nom": "Terrain Test"}
    )

    assert response.status_code == 401


def test_gerant_peut_modifier_terrain(client, conn):
    """Un gérant peut modifier le nom d'un terrain."""

    headers = creer_utilisateur(
        client, conn, "gerant2@club.tn", "GERANT"
    )

    creation = client.post(
        "/terrains",
        json={"nom": "Ancien Terrain"},
        headers=headers
    )

    terrain_id = creation.json()["id"]

    modification = client.put(
        f"/terrains/{terrain_id}",
        json={"nom": "Nouveau Terrain"},
        headers=headers
    )

    assert modification.status_code == 200
    assert modification.json()["nom"] == "Nouveau Terrain"


def test_gerant_peut_lister_terrains(client, conn):
    """Un gérant peut consulter les terrains."""

    headers = creer_utilisateur(
        client, conn, "gerant3@club.tn", "GERANT"
    )

    client.post(
        "/terrains",
        json={"nom": "Terrain A"},
        headers=headers
    )

    client.post(
        "/terrains",
        json={"nom": "Terrain B"},
        headers=headers
    )

    response = client.get("/terrains", headers=headers)

    assert response.status_code == 200

    noms = [terrain["nom"] for terrain in response.json()]

    assert "Terrain A" in noms
    assert "Terrain B" in noms


def test_deux_terrains_ne_peuvent_pas_avoir_le_meme_nom(client, conn):
    """Les doublons sont interdits, même avec une casse différente."""

    headers = creer_utilisateur(
        client, conn, "gerant4@club.tn", "GERANT"
    )

    premiere_creation = client.post(
        "/terrains",
        json={"nom": "Terrain Central"},
        headers=headers
    )

    deuxieme_creation = client.post(
        "/terrains",
        json={"nom": "terrain central"},
        headers=headers
    )

    assert premiere_creation.status_code == 201
    assert deuxieme_creation.status_code == 409


def test_joueur_ne_peut_pas_modifier_terrain(client, conn):
    """Un joueur ne peut pas modifier un terrain."""

    gerant_headers = creer_utilisateur(
        client, conn, "gerant5@club.tn", "GERANT"
    )

    joueur_headers = creer_utilisateur(
        client, conn, "joueur2@club.tn"
    )

    creation = client.post(
        "/terrains",
        json={"nom": "Terrain Original"},
        headers=gerant_headers
    )

    terrain_id = creation.json()["id"]

    response = client.put(
        f"/terrains/{terrain_id}",
        json={"nom": "Terrain Modifie"},
        headers=joueur_headers
    )

    assert response.status_code == 403
