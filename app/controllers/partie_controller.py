"""Routes HTTP des parties ouvertes (UC7, UC8) et des joueurs (UC9).

Les routes sont fournies par le socle : chaque User Story s'implémente dans les
services et repositories. Une route dont la User Story n'est pas encore codée renvoie 501.
"""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.controllers.reservation_controller import get_connection
from app.exceptions import (
    ActionNonAutoriseeException, ChoixInvalideException, CompositionFigeeException,
    CreneauIntrouvableException, ReservationDejaPayeeException,
    DecisionImpossibleException, DejaInscritException, InscriptionsFermeesException,
    JoueurIntrouvableException, NiveauIncompatibleException, NiveauInvalideException,
    NonInscritException, PartieCompleteException, PartieDejaOuverteException,
    PartieIntrouvableException, ReservationNonAutoriseeException,
)
from app.services.joueur_service import JoueurService
from app.services.partie_service import PartieService

router = APIRouter()

# Erreur métier -> code HTTP (voir les alternatifs de docs/fiche-parties-ouvertes.md)
CODES_HTTP = {
    CreneauIntrouvableException: status.HTTP_404_NOT_FOUND,
    JoueurIntrouvableException: status.HTTP_404_NOT_FOUND,
    PartieIntrouvableException: status.HTTP_404_NOT_FOUND,
    NonInscritException: status.HTTP_404_NOT_FOUND,
    ReservationNonAutoriseeException: status.HTTP_403_FORBIDDEN,
    NiveauIncompatibleException: status.HTTP_403_FORBIDDEN,
    ActionNonAutoriseeException: status.HTTP_403_FORBIDDEN,
    PartieDejaOuverteException: status.HTTP_409_CONFLICT,
    InscriptionsFermeesException: status.HTTP_409_CONFLICT,
    DejaInscritException: status.HTTP_409_CONFLICT,
    PartieCompleteException: status.HTTP_409_CONFLICT,
    DecisionImpossibleException: status.HTTP_409_CONFLICT,
    CompositionFigeeException: status.HTTP_409_CONFLICT,
    ReservationDejaPayeeException: status.HTTP_409_CONFLICT,
    NiveauInvalideException: status.HTTP_422_UNPROCESSABLE_ENTITY,
    ChoixInvalideException: status.HTTP_422_UNPROCESSABLE_ENTITY,
}


def executer(action):
    """Lance l'action du service et traduit les erreurs métier en réponses HTTP."""
    try:
        return action()
    except NotImplementedError as e:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(e))
    except tuple(CODES_HTTP) as e:
        raise HTTPException(status_code=CODES_HTTP[type(e)], detail=str(e))


class JoueurRequest(BaseModel):
    nom: str
    niveau: int


class NiveauRequest(BaseModel):
    niveau: int


class OuvrirPartieRequest(BaseModel):
    organisateur_id: int
    creneau_id: int
    niveau_min: int
    niveau_max: int


class RejoindreRequest(BaseModel):
    joueur_id: int


class DecisionRequest(BaseModel):
    organisateur_id: int
    choix: Literal["MAINTENIR", "ANNULER"]


# --- UC9 – Gérer son niveau de jeu (Idriss Rebah) ---------------------------

@router.post("/joueurs", status_code=status.HTTP_201_CREATED)
def inscrire_joueur(demande: JoueurRequest, conn=Depends(get_connection)):
    return executer(lambda: JoueurService(conn).inscrire(demande.nom, demande.niveau))


@router.put("/joueurs/{joueur_id}/niveau")
def changer_niveau(joueur_id: int, demande: NiveauRequest, conn=Depends(get_connection)):
    return executer(lambda: JoueurService(conn).changer_niveau(joueur_id, demande.niveau))


# --- UC7 – Ouvrir une partie (Ala Bouzidi) ----------------------------------

@router.post("/parties", status_code=status.HTTP_201_CREATED)
def ouvrir_partie(demande: OuvrirPartieRequest, conn=Depends(get_connection)):
    return executer(lambda: PartieService(conn).ouvrir_partie(
        demande.organisateur_id, demande.creneau_id, demande.niveau_min, demande.niveau_max, datetime.now()))


# --- Lister et filtrer les parties (Rayen Guedri) ---------------------------

@router.get("/parties")
def lister_parties(niveau: int | None = None, conn=Depends(get_connection)):
    return executer(lambda: PartieService(conn).lister_ouvertes(niveau, datetime.now()))


@router.get("/parties/{partie_id}")
def voir_partie(partie_id: int, conn=Depends(get_connection)):
    def action():
        service = PartieService(conn)
        if service.parties.trouver(partie_id) is None:
            raise PartieIntrouvableException(partie_id)
        return service.details(partie_id)
    return executer(action)


# --- UC8 – Rejoindre une partie (Fares Jebali) ------------------------------

@router.post("/parties/{partie_id}/joueurs", status_code=status.HTTP_201_CREATED)
def rejoindre_partie(partie_id: int, demande: RejoindreRequest, conn=Depends(get_connection)):
    return executer(lambda: PartieService(conn).rejoindre(partie_id, demande.joueur_id, datetime.now()))


# --- Quitter une partie + règle des 6 heures (Khalil Chikhaoui) -------------

@router.delete("/parties/{partie_id}/joueurs/{joueur_id}")
def quitter_partie(partie_id: int, joueur_id: int, conn=Depends(get_connection)):
    return executer(lambda: PartieService(conn).quitter(partie_id, joueur_id, datetime.now()))


@router.post("/parties/{partie_id}/decision")
def decider(partie_id: int, demande: DecisionRequest, conn=Depends(get_connection)):
    return executer(lambda: PartieService(conn).decider(
        partie_id, demande.organisateur_id, demande.choix, datetime.now()))
