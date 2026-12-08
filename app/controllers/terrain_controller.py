
"""Contrôleur HTTP de l'UC6 : gestion des terrains et créneaux."""

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel

from app.controllers.auth_controller import jeton_bearer
from app.controllers.reservation_controller import get_connection

from app.exceptions import (
    ActionNonAutoriseeException,
    NonAuthentifieException,
    TerrainIntrouvableException,
    TerrainDejaExistantException,
    TerrainInvalideException,
    CreneauIntrouvableException,
    CreneauInvalideException,
    CreneauReserveException,
    CreneauNonSupprimableException,
)

from app.services.auth_service import AuthService
from app.services.terrain_service import TerrainService
from app.services.creneau_service import CreneauService


router = APIRouter(tags=["UC6 - Gestion des terrains et créneaux"])


# ---------------------------------------------------------
# Modèles des requêtes
# ---------------------------------------------------------

class TerrainRequest(BaseModel):
    nom: str


class CreneauRequest(BaseModel):
    terrain_id: int
    date: str
    heure_debut: str
    heure_fin: str
    prix: float


# ---------------------------------------------------------
# Traduction des exceptions métier en réponses HTTP
# ---------------------------------------------------------

CODES_HTTP = {
    NonAuthentifieException: status.HTTP_401_UNAUTHORIZED,
    ActionNonAutoriseeException: status.HTTP_403_FORBIDDEN,

    TerrainIntrouvableException: status.HTTP_404_NOT_FOUND,
    CreneauIntrouvableException: status.HTTP_404_NOT_FOUND,

    TerrainDejaExistantException: status.HTTP_409_CONFLICT,
    CreneauReserveException: status.HTTP_409_CONFLICT,
    CreneauNonSupprimableException: status.HTTP_409_CONFLICT,

    TerrainInvalideException: status.HTTP_422_UNPROCESSABLE_ENTITY,
    CreneauInvalideException: status.HTTP_422_UNPROCESSABLE_ENTITY,
}


def executer_gerant(action, jeton, conn):
    """Vérifie le rôle GERANT puis exécute l'action."""

    try:
        AuthService(conn).verifier_gerant(jeton)
        return action()

    except tuple(CODES_HTTP) as erreur:
        code = CODES_HTTP[type(erreur)]

        entetes = (
            {"WWW-Authenticate": "Bearer"}
            if code == status.HTTP_401_UNAUTHORIZED
            else None
        )

        raise HTTPException(
            status_code=code,
            detail=str(erreur),
            headers=entetes
        )


# ---------------------------------------------------------
# UC6 : Gestion des terrains
# ---------------------------------------------------------

@router.post("/terrains", status_code=status.HTTP_201_CREATED)
def creer_terrain(
    demande: TerrainRequest,
    jeton: str | None = Depends(jeton_bearer),
    conn=Depends(get_connection)
):
    """Le gérant crée un terrain."""

    return executer_gerant(
        lambda: TerrainService(conn).creer(demande.nom),
        jeton,
        conn
    )


@router.put("/terrains/{terrain_id}")
def modifier_terrain(
    terrain_id: int,
    demande: TerrainRequest,
    jeton: str | None = Depends(jeton_bearer),
    conn=Depends(get_connection)
):
    """Le gérant modifie un terrain."""

    return executer_gerant(
        lambda: TerrainService(conn).modifier(
            terrain_id,
            demande.nom
        ),
        jeton,
        conn
    )


@router.get("/terrains")
def lister_terrains(
    jeton: str | None = Depends(jeton_bearer),
    conn=Depends(get_connection)
):
    """Le gérant consulte les terrains."""

    return executer_gerant(
        lambda: TerrainService(conn).lister(),
        jeton,
        conn
    )


# ---------------------------------------------------------
# UC6 : Gestion des créneaux
# ---------------------------------------------------------

@router.post("/creneaux/gestion", status_code=status.HTTP_201_CREATED)
def creer_creneau(
    demande: CreneauRequest,
    jeton: str | None = Depends(jeton_bearer),
    conn=Depends(get_connection)
):
    """Le gérant crée un créneau avec son prix."""

    return executer_gerant(
        lambda: CreneauService(conn).creer(
            demande.terrain_id,
            demande.date,
            demande.heure_debut,
            demande.heure_fin,
            demande.prix
        ),
        jeton,
        conn
    )


@router.put("/creneaux/{creneau_id}")
def modifier_creneau(
    creneau_id: int,
    demande: CreneauRequest,
    jeton: str | None = Depends(jeton_bearer),
    conn=Depends(get_connection)
):
    """Le gérant modifie un créneau."""

    return executer_gerant(
        lambda: CreneauService(conn).modifier(
            creneau_id,
            demande.terrain_id,
            demande.date,
            demande.heure_debut,
            demande.heure_fin,
            demande.prix
        ),
        jeton,
        conn
    )


@router.delete(
    "/creneaux/{creneau_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def supprimer_creneau(
    creneau_id: int,
    jeton: str | None = Depends(jeton_bearer),
    conn=Depends(get_connection)
):
    """Le gérant supprime un créneau libre."""

    def action():
        CreneauService(conn).supprimer(creneau_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return executer_gerant(action, jeton, conn)
