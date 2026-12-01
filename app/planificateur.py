"""Tâche de fond de la règle des 6 heures (RG8) – Khalil Chikhaoui.

Sans décision de l'organisateur 2 heures avant le créneau, une partie incomplète
est annulée automatiquement. Cette tâche vérifie les parties toutes les minutes
tant que l'API tourne (intervalle réglable par PADELBOOK_INTERVALLE_ANNULATION, en secondes).
"""
import asyncio
import contextlib
import logging
import os
from datetime import datetime

from app.database import connect
from app.services.partie_service import PartieService

logger = logging.getLogger(__name__)


def annuler_parties_sans_decision(maintenant: datetime | None = None) -> list[int]:
    """Un passage : annule les parties encore OUVERTE à H-2 ou moins, avec sa propre connexion."""
    conn = connect()
    try:
        return PartieService(conn).annuler_parties_sans_decision(maintenant or datetime.now())
    finally:
        conn.close()


async def boucle_annulation_auto(intervalle: float) -> None:
    while True:
        try:
            annulees = await asyncio.to_thread(annuler_parties_sans_decision)
            if annulees:
                logger.info("Parties annulées automatiquement à H-2 : %s", annulees)
        except Exception:
            logger.exception("Échec de l'annulation automatique à H-2")
        await asyncio.sleep(intervalle)


@contextlib.asynccontextmanager
async def lifespan(app):
    """Démarre la boucle au lancement de l'API et l'arrête proprement à l'arrêt."""
    intervalle = float(os.environ.get("PADELBOOK_INTERVALLE_ANNULATION", "60"))
    tache = asyncio.create_task(boucle_annulation_auto(intervalle))
    try:
        yield
    finally:
        tache.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await tache
