"""UC4 – Route HTTP du paiement en ligne (Khalil Chikhaoui)."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.controllers.reservation_controller import get_connection
from app.exceptions import (
    PaiementIndisponibleException, PaiementRefuseException, ReservationIntrouvableException,
    ReservationNonAutoriseeException, ReservationNonPayableException,
)
from app.services.paiement_service import PaiementService
from app.services.passerelle_paiement import PasserellePaiement, PasserelleSimulee

router = APIRouter()

CODES_HTTP = {
    ReservationIntrouvableException: status.HTTP_404_NOT_FOUND,
    ReservationNonAutoriseeException: status.HTTP_403_FORBIDDEN,
    ReservationNonPayableException: status.HTTP_409_CONFLICT,
    PaiementRefuseException: status.HTTP_402_PAYMENT_REQUIRED,
    PaiementIndisponibleException: status.HTTP_503_SERVICE_UNAVAILABLE,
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
