"""Point d'entrée de l'application PadelBook."""
from fastapi import FastAPI

from app.controllers.auth_controller import router as auth_router
from app.controllers.creneau_controller import router as creneau_router
from app.controllers.paiement_controller import router as paiement_router
from app.controllers.partie_controller import router as partie_router
from app.controllers.reservation_controller import router as reservation_router
from app.database import init_db
from app.planificateur import lifespan


def create_app() -> FastAPI:
    init_db()
    app = FastAPI(title="PadelBook", lifespan=lifespan)   # lifespan : annulation auto à H-2
    app.include_router(auth_router)
    app.include_router(creneau_router)
    app.include_router(reservation_router)
    app.include_router(paiement_router)
    app.include_router(partie_router)
    return app


app = create_app()