"""Route HTTP de l'UC3 - Réserver un créneau."""
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.database import connect
from app.exceptions import ConflitReservationException, CreneauIntrouvableException, CreneauPasseException
from app.services.reservation_service import ReservationService
from app.exceptions import (
    ReservationIntrouvableException,
    ReservationNonAutoriseeException,
    ReservationDejaAnnuleeException,
)

router = APIRouter()


class ReservationRequest(BaseModel):
    joueur_id: int
    creneau_id: int


def get_connection():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@router.post("/reservations", status_code=status.HTTP_201_CREATED)
def reserver(demande: ReservationRequest, conn=Depends(get_connection)):
    service = ReservationService(conn)
    try:
        return service.reserver(demande.joueur_id, demande.creneau_id)
    except CreneauIntrouvableException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except (ConflitReservationException, CreneauPasseException) as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


class AnnulationRequest(BaseModel):
    joueur_id: int

@router.post("/reservations/{reservation_id}/annuler",
             status_code=status.HTTP_200_OK)
def annuler_reservation(
    reservation_id: int,
    demande: AnnulationRequest,
    conn=Depends(get_connection)
):
    service = ReservationService(conn)

    try:
        return service.annuler(
            reservation_id,
            demande.joueur_id
        )

    except ReservationIntrouvableException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )

    except ReservationNonAutoriseeException as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )

    except (
        ReservationDejaAnnuleeException,
        ConflitReservationException
    ) as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )