"""Routes HTTP du paiement : UC4 – payer sa réservation (Khalil Chikhaoui)
et #16 – payer sa part d'une partie (Mohamed Mehdi Frikha)."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.controllers.reservation_controller import get_connection
from app.exceptions import (
    NonInscritException, PaiementIndisponibleException, PaiementRefuseException,
    PartDejaPayeeException, PartieIntrouvableException, PartieNonPayableException,
    PartRefuseeException, ReservationIntrouvableException, ReservationNonAutoriseeException,
    ReservationNonPayableException,
)
from app.services.paiement_service import PaiementService
from app.services.partage_paiement_service import PartagePaiementService
from app.services.passerelle_paiement import PasserellePaiement, PasserelleSimulee

router = APIRouter()

CODES_HTTP = {
    ReservationIntrouvableException: status.HTTP_404_NOT_FOUND,
    ReservationNonAutoriseeException: status.HTTP_403_FORBIDDEN,
    ReservationNonPayableException: status.HTTP_409_CONFLICT,
    PaiementRefuseException: status.HTTP_402_PAYMENT_REQUIRED,
    PaiementIndisponibleException: status.HTTP_503_SERVICE_UNAVAILABLE,
    # #16 – Partage du paiement en 4
    PartieIntrouvableException: status.HTTP_404_NOT_FOUND,
    NonInscritException: status.HTTP_404_NOT_FOUND,
    PartieNonPayableException: status.HTTP_409_CONFLICT,
    PartDejaPayeeException: status.HTTP_409_CONFLICT,
    PartRefuseeException: status.HTTP_402_PAYMENT_REQUIRED,
}


class PaiementRequest(BaseModel):
    joueur_id: int
    jeton_paiement: str = Field(min_length=1, description="Moyen de paiement tokenisé (jamais un numéro de carte)")


def get_passerelle() -> PasserellePaiement:
    """Système de paiement utilisé par l'API ; remplacé par un bouchon dans les tests."""
    return PasserelleSimulee()


@router.post("/reservations/{reservation_id}/paiement", status_code=status.HTTP_200_OK)
def payer(reservation_id: int, demande: PaiementRequest,
          conn=Depends(get_connection), passerelle: PasserellePaiement = Depends(get_passerelle)):
    try:
        return PaiementService(conn, passerelle).payer(reservation_id, demande.joueur_id, demande.jeton_paiement)
    except tuple(CODES_HTTP) as e:
        raise HTTPException(status_code=CODES_HTTP[type(e)], detail=str(e))


# --- #16 – Partage du paiement en 4 (Mohamed Mehdi Frikha) ------------------

@router.post("/parties/{partie_id}/paiement", status_code=status.HTTP_200_OK)
def payer_part(partie_id: int, demande: PaiementRequest,
               conn=Depends(get_connection), passerelle: PasserellePaiement = Depends(get_passerelle)):
    """Le joueur paie sa part d'une partie COMPLETE ou MAINTENUE."""
    try:
        return PartagePaiementService(conn, passerelle).payer_part(
            partie_id, demande.joueur_id, demande.jeton_paiement)
    except tuple(CODES_HTTP) as e:
        raise HTTPException(status_code=CODES_HTTP[type(e)], detail=str(e))


@router.get("/parties/{partie_id}/paiement")
def etat_paiement(partie_id: int, conn=Depends(get_connection)):
    """Part de chaque joueur, ce qui est payé et le reste à payer."""
    try:
        return PartagePaiementService(conn, get_passerelle()).etat(partie_id)
    except tuple(CODES_HTTP) as e:
        raise HTTPException(status_code=CODES_HTTP[type(e)], detail=str(e))
