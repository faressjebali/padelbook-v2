"""Tests d'intégration UC4 – Payer la réservation en ligne (ticket #2).

Contrôleur -> service -> base SQLite. Le système de paiement externe est remplacé
par un bouchon (BouchonPaiement) grâce à `app.dependency_overrides`.
"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.controllers.paiement_controller import get_passerelle
from app.services.passerelle_paiement import PasserelleSimulee, ResultatPaiement, SystemePaiementIndisponible


class BouchonPaiement:
    """Système de paiement simulé : réponse choisie par le test, appels comptés."""

    def __init__(self, accepte=True, indisponible=False, delai=0.0):
        self.accepte, self.indisponible, self.delai = accepte, indisponible, delai
        self.appels = []
        self._verrou = threading.Lock()

    def debiter(self, montant, reference, jeton_paiement):
        with self._verrou:
            self.appels.append((montant, reference, jeton_paiement))
        time.sleep(self.delai)
        if self.indisponible:
            raise SystemePaiementIndisponible("délai dépassé")
        if self.accepte:
            return ResultatPaiement(accepte=True, transaction_id=f"tx_{len(self.appels)}")
        return ResultatPaiement(accepte=False, motif="Carte refusée")


@pytest.fixture
def bouchon(client):
    """bouchon(accepte=..., indisponible=..., delai=...) installe le bouchon dans l'API."""
    def _installer(**options):
        b = BouchonPaiement(**options)
        client.app.dependency_overrides[get_passerelle] = lambda: b
        return b
    yield _installer
    client.app.dependency_overrides.clear()


def reserver(client, joueur_id, creneau_id):
    reponse = client.post("/reservations", json={"joueur_id": joueur_id, "creneau_id": creneau_id})
    assert reponse.status_code == 201
    return reponse.json()["id"]


def payer(client, reservation_id, joueur_id, jeton="tok_test"):
    return client.post(f"/reservations/{reservation_id}/paiement",
                       json={"joueur_id": joueur_id, "jeton_paiement": jeton})


def statut_reservation(conn, reservation_id):
    return conn.execute("SELECT statut FROM reservations WHERE id = ?", (reservation_id,)).fetchone()["statut"]


def statut_creneau(conn, creneau_id):
    return conn.execute("SELECT statut FROM creneaux WHERE id = ?", (creneau_id,)).fetchone()["statut"]


def paiements(conn, reservation_id):
    return [dict(r) for r in conn.execute(
        "SELECT statut, montant, transaction_id, motif FROM paiements WHERE reservation_id = ? ORDER BY id",
        (reservation_id,))]


# --- Scénario nominal --------------------------------------------------------

def test_paiement_accepte_confirme_la_reservation(client, conn, bouchon, creneau_libre):
    b = bouchon(accepte=True)
    reservation_id = reserver(client, 1, creneau_libre)

    reponse = payer(client, reservation_id, 1)

    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "CONFIRMEE"
    assert reponse.json()["paiement"]["statut"] == "ACCEPTE"
    assert b.appels == [(40.0, f"reservation-{reservation_id}", "tok_test")]   # montant = prix du créneau
    assert statut_creneau(conn, creneau_libre) == "RESERVE"
    assert paiements(conn, reservation_id) == [
        {"statut": "ACCEPTE", "montant": 40.0, "transaction_id": "tx_1", "motif": None}]


# --- A1 : paiement refusé ----------------------------------------------------

def test_paiement_refuse_annule_la_reservation_et_libere_le_creneau(client, conn, bouchon, creneau_libre):
    bouchon(accepte=False)
    reservation_id = reserver(client, 1, creneau_libre)

    reponse = payer(client, reservation_id, 1)

    assert reponse.status_code == 402
    assert statut_reservation(conn, reservation_id) == "ANNULEE"
    assert statut_creneau(conn, creneau_libre) == "LIBRE"
    assert paiements(conn, reservation_id)[0]["statut"] == "REFUSE"


def test_apres_un_refus_le_creneau_peut_etre_reserve_a_nouveau(client, bouchon, creneau_libre):
    bouchon(accepte=False)
    payer(client, reserver(client, 1, creneau_libre), 1)

    bouchon(accepte=True)
    nouvelle = reserver(client, 2, creneau_libre)

    assert payer(client, nouvelle, 2).json()["statut"] == "CONFIRMEE"


# --- A2 : système de paiement indisponible ----------------------------------

def test_systeme_indisponible_renvoie_503_et_laisse_reessayer(client, conn, bouchon, creneau_libre):
    bouchon(indisponible=True)
    reservation_id = reserver(client, 1, creneau_libre)

    assert payer(client, reservation_id, 1).status_code == 503
    assert statut_reservation(conn, reservation_id) == "EN_ATTENTE_PAIEMENT"
    assert paiements(conn, reservation_id) == []

    bouchon(accepte=True)
    assert payer(client, reservation_id, 1).json()["statut"] == "CONFIRMEE"


# --- Erreurs -----------------------------------------------------------------

def test_reservation_inexistante_renvoie_404(client, bouchon):
    b = bouchon()

    assert payer(client, 999, 1).status_code == 404
    assert b.appels == []


def test_un_autre_joueur_ne_peut_pas_payer_renvoie_403(client, bouchon, creneau_libre):
    b = bouchon()
    reservation_id = reserver(client, 1, creneau_libre)

    assert payer(client, reservation_id, 2).status_code == 403
    assert b.appels == []


def test_payer_deux_fois_renvoie_409(client, conn, bouchon, creneau_libre):
    b = bouchon(accepte=True)
    reservation_id = reserver(client, 1, creneau_libre)
    payer(client, reservation_id, 1)

    assert payer(client, reservation_id, 1).status_code == 409
    assert len(b.appels) == 1
    assert len(paiements(conn, reservation_id)) == 1


def test_payer_une_reservation_annulee_renvoie_409(client, bouchon, creneau_libre):
    b = bouchon()
    reservation_id = reserver(client, 1, creneau_libre)
    client.post(f"/reservations/{reservation_id}/annuler", json={"joueur_id": 1})   # UC5

    assert payer(client, reservation_id, 1).status_code == 409
    assert b.appels == []


def test_jeton_vide_renvoie_422(client, bouchon, creneau_libre):
    bouchon()
    reservation_id = reserver(client, 1, creneau_libre)

    assert payer(client, reservation_id, 1, jeton="").status_code == 422


# --- Concurrence : double clic sur « Payer » ---------------------------------

def test_deux_paiements_simultanes_ne_debitent_qu_une_fois(client, conn, bouchon, creneau_libre):
    b = bouchon(accepte=True, delai=0.2)      # l'appel externe dure : les requêtes se chevauchent
    reservation_id = reserver(client, 1, creneau_libre)

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = sorted(pool.map(lambda _: payer(client, reservation_id, 1).status_code, range(5)))

    assert codes == [200, 409, 409, 409, 409]
    assert len(b.appels) == 1
    assert statut_reservation(conn, reservation_id) == "CONFIRMEE"
    assert len(paiements(conn, reservation_id)) == 1


# --- Passerelle simulée utilisée par défaut par l'API -----------------------

@pytest.mark.parametrize("jeton, accepte", [("tok_visa", True), ("tok_refuse", False)])
def test_passerelle_simulee(jeton, accepte):
    assert PasserelleSimulee().debiter(40.0, "reservation-1", jeton).accepte is accepte


def test_passerelle_simulee_indisponible():
    with pytest.raises(SystemePaiementIndisponible):
        PasserelleSimulee().debiter(40.0, "reservation-1", "tok_indisponible")


def test_l_api_utilise_la_passerelle_simulee_par_defaut(client, conn, creneau_libre):
    reservation_id = reserver(client, 1, creneau_libre)

    assert payer(client, reservation_id, 1, jeton="tok_refuse").status_code == 402
    assert statut_creneau(conn, creneau_libre) == "LIBRE"
