"""Tests d'intégration des parties ouvertes : les User Stories enchaînées par l'API (#17).

Les tests de chaque User Story préparent leurs données directement en base (fixture
`creer_partie`). Ici, au contraire, joueurs, réservation et partie sont créés par les
routes HTTP, dans l'ordre du parcours réel, pour vérifier que les US fonctionnent ensemble :

    UC9 niveau -> UC3 réservation -> UC7 ouverture -> lister -> UC8 x 3 -> partie COMPLETE

Seul le créneau est créé en base : la gestion des terrains (UC6) n'a pas encore de route.
"""


# --- Appels HTTP du parcours --------------------------------------------------

def inscrire(client, nom, niveau):
    """UC9 – le joueur déclare son niveau. Renvoie son id."""
    reponse = client.post("/joueurs", json={"nom": nom, "niveau": niveau})
    assert reponse.status_code == 201, reponse.text
    return reponse.json()["id"]


def reserver(client, joueur_id, creneau_id):
    return client.post("/reservations", json={"joueur_id": joueur_id, "creneau_id": creneau_id})


def ouvrir(client, organisateur_id, creneau_id, niveau_min, niveau_max):
    return client.post("/parties", json={"organisateur_id": organisateur_id, "creneau_id": creneau_id,
                                         "niveau_min": niveau_min, "niveau_max": niveau_max})


def rejoindre(client, partie_id, joueur_id):
    return client.post(f"/parties/{partie_id}/joueurs", json={"joueur_id": joueur_id})


def ids_listes(client, niveau=None):
    """Identifiants des parties renvoyées par GET /parties (filtrées par niveau si donné)."""
    params = {} if niveau is None else {"niveau": niveau}
    return [partie["id"] for partie in client.get("/parties", params=params).json()]


def ouvrir_par_le_parcours(client, creneau_id, niveau_min=3, niveau_max=5):
    """UC9 + UC3 + UC7 par l'API. Renvoie (partie_id, organisateur_id)."""
    organisateur = inscrire(client, "Organisateur", niveau_min)
    assert reserver(client, organisateur, creneau_id).status_code == 201
    reponse = ouvrir(client, organisateur, creneau_id, niveau_min, niveau_max)
    assert reponse.status_code == 201, reponse.text
    return reponse.json()["id"], organisateur


# --- Parcours complet (critère d'acceptation de #17) -------------------------

def test_parcours_complet_jusqu_a_la_partie_complete(client, creer_creneau):
    creneau = creer_creneau(48)

    # UC9 – quatre joueurs déclarent leur niveau
    ala = inscrire(client, "Ala", 4)
    sami = inscrire(client, "Sami", 3)
    rayen = inscrire(client, "Rayen", 5)
    idriss = inscrire(client, "Idriss", 4)

    # UC3 – Ala réserve le créneau
    reservation = reserver(client, ala, creneau)
    assert reservation.status_code == 201
    assert reservation.json()["statut"] == "EN_ATTENTE_PAIEMENT"

    # UC7 – Ala ouvre les 3 places restantes aux niveaux 3 à 5
    ouverture = ouvrir(client, ala, creneau, niveau_min=3, niveau_max=5)
    assert ouverture.status_code == 201
    partie = ouverture.json()
    assert partie["statut"] == "OUVERTE"
    assert partie["places_libres"] == 3
    assert [j["id"] for j in partie["joueurs"]] == [ala]
    partie_id = partie["id"]

    # Lister et filtrer – la partie est proposée aux joueurs de niveau compatible
    assert partie_id in ids_listes(client, niveau=4)

    # UC8 – trois joueurs rejoignent : une place de moins à chaque fois
    for joueur, places_restantes in ((sami, 2), (rayen, 1), (idriss, 0)):
        reponse = rejoindre(client, partie_id, joueur)
        assert reponse.status_code == 201, reponse.text
        assert reponse.json()["places_libres"] == places_restantes

    # La 4e place prise : la partie est COMPLETE avec ses 4 joueurs, dans l'ordre d'arrivée
    finale = client.get(f"/parties/{partie_id}").json()
    assert finale["statut"] == "COMPLETE"
    assert finale["places_libres"] == 0
    assert [j["id"] for j in finale["joueurs"]] == [ala, sami, rayen, idriss]

    # Une partie complète n'est plus listée, et un 5e joueur est refusé (UC8-A5)
    assert partie_id not in ids_listes(client)
    assert rejoindre(client, partie_id, inscrire(client, "Cinquième", 4)).status_code == 409


# --- Autres enchaînements entre User Stories ---------------------------------

def test_changer_son_niveau_permet_de_rejoindre(client, creer_creneau):
    """UC9 -> UC8 : refusé à cause de son niveau (A3), le joueur le met à jour et peut rejoindre."""
    partie_id, _ = ouvrir_par_le_parcours(client, creer_creneau(48), niveau_min=3, niveau_max=5)
    joueur = inscrire(client, "Débutant", 1)

    assert partie_id not in ids_listes(client, niveau=1)
    assert rejoindre(client, partie_id, joueur).status_code == 403

    assert client.put(f"/joueurs/{joueur}/niveau", json={"niveau": 3}).status_code == 200

    assert partie_id in ids_listes(client, niveau=3)
    assert rejoindre(client, partie_id, joueur).status_code == 201


def test_quitter_une_partie_complete_rouvre_une_place(client, creer_creneau):
    """UC8 -> quitter -> UC8 : la partie COMPLETE redevient OUVERTE, réapparaît dans la liste, puis se complète."""
    partie_id, _ = ouvrir_par_le_parcours(client, creer_creneau(48))
    joueurs = [inscrire(client, nom, 4) for nom in ("A", "B", "C")]
    for joueur in joueurs:
        rejoindre(client, partie_id, joueur)
    assert partie_id not in ids_listes(client)

    depart = client.delete(f"/parties/{partie_id}/joueurs/{joueurs[1]}")
    assert depart.status_code == 200
    assert depart.json()["statut"] == "OUVERTE"
    assert depart.json()["places_libres"] == 1
    assert partie_id in ids_listes(client, niveau=4)

    remplacant = inscrire(client, "Remplaçant", 4)
    reponse = rejoindre(client, partie_id, remplacant)
    assert reponse.json()["statut"] == "COMPLETE"
    assert remplacant in [j["id"] for j in reponse.json()["joueurs"]]
    assert joueurs[1] not in [j["id"] for j in reponse.json()["joueurs"]]
