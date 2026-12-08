"""Routes HTTP de l'UC1 – S'inscrire / s'authentifier (voir docs/fiche-uc1.md)."""
from fastapi import APIRouter, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel

from app.controllers.reservation_controller import get_connection
from app.exceptions import (
    EmailDejaUtiliseException, IdentifiantsIncorrectsException, InscriptionInvalideException,
    NiveauInvalideException, NonAuthentifieException,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth")

CODES_HTTP = {
    InscriptionInvalideException: status.HTTP_422_UNPROCESSABLE_ENTITY,
    NiveauInvalideException: status.HTTP_422_UNPROCESSABLE_ENTITY,
    EmailDejaUtiliseException: status.HTTP_409_CONFLICT,
    IdentifiantsIncorrectsException: status.HTTP_401_UNAUTHORIZED,
    NonAuthentifieException: status.HTTP_401_UNAUTHORIZED,
}


def executer(action):
    """Lance l'action du service et traduit les erreurs métier en réponses HTTP."""
    try:
        return action()
    except tuple(CODES_HTTP) as e:
        code = CODES_HTTP[type(e)]
        entetes = {"WWW-Authenticate": "Bearer"} if code == status.HTTP_401_UNAUTHORIZED else None
        raise HTTPException(status_code=code, detail=str(e), headers=entetes)


def jeton_bearer(authorization: str | None = Header(default=None)) -> str | None:
    """Extrait le jeton de l'en-tête « Authorization: Bearer <jeton> »."""
    if authorization is None:
        return None
    schema, _, jeton = authorization.partition(" ")
    if schema.lower() != "bearer" or not jeton.strip():
        return None
    return jeton.strip()


class InscriptionRequest(BaseModel):
    nom: str
    niveau: int
    email: str
    mot_de_passe: str


class ConnexionRequest(BaseModel):
    email: str
    mot_de_passe: str


@router.post("/inscription", status_code=status.HTTP_201_CREATED)
def inscrire(demande: InscriptionRequest, conn=Depends(get_connection)):
    return executer(lambda: AuthService(conn).inscrire(
        demande.nom, demande.niveau, demande.email, demande.mot_de_passe))


@router.post("/connexion")
def connecter(demande: ConnexionRequest, conn=Depends(get_connection)):
    return executer(lambda: AuthService(conn).connecter(demande.email, demande.mot_de_passe))


@router.get("/moi")
def moi(jeton: str | None = Depends(jeton_bearer), conn=Depends(get_connection)):
    return executer(lambda: AuthService(conn).joueur_connecte(jeton))


@router.post("/deconnexion", status_code=status.HTTP_204_NO_CONTENT)
def deconnecter(jeton: str | None = Depends(jeton_bearer), conn=Depends(get_connection)):
    executer(lambda: AuthService(conn).deconnecter(jeton))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
