"""Route HTTP de l'UC2 - Consulter les disponibilités."""
from datetime import date

from fastapi import APIRouter, Depends

from app.controllers.reservation_controller import get_connection
from app.services.creneau_service import CreneauService

router = APIRouter()


@router.get("/creneaux")
def consulter_disponibilites(date: date, conn=Depends(get_connection)):
    """Créneaux libres d'une date : GET /creneaux?date=AAAA-MM-JJ (422 si la date est invalide)."""
    return CreneauService(conn).consulter_disponibilites(date)
