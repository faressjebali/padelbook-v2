
"""Point d'entrée de l'application PadelBook."""

from fastapi import FastAPI

from app.controllers.auth_controller import router as auth_router
from app.controllers.creneau_controller import router as creneau_router
from app.controllers.paiement_controller import router as paiement_router
from app.controllers.partie_controller import router as partie_router
from app.controllers.reservation_controller import router as reservation_router
from app.controllers.terrain_controller import router as terrain_router

from app.database import init_db
from app.planificateur import lifespan


def create_app() -> FastAPI:
    init_db()

    app = FastAPI(
        title="PadelBook",
        lifespan=lifespan
    )

    # UC1 : Authentification
    app.include_router(auth_router)

    # UC2 : Consultation des disponibilités
    app.include_router(creneau_router)

    # UC3 et UC5 : Réservation et annulation
    app.include_router(reservation_router)

    # UC4 : Paiement en ligne
    app.include_router(paiement_router)

    # UC7 et autres : Gestion des parties
    app.include_router(partie_router)

    # UC6 : Gestion des terrains et créneaux
    app.include_router(terrain_router)

    return app


app = create_app()
