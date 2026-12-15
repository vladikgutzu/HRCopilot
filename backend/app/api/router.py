from fastapi import APIRouter

from app.api.routes import (
    ai,
    auth,
    demo,
    foundation,
    governance,
    health,
    leave,
    offboarding,
    recruitment,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(foundation.router)
api_router.include_router(leave.router)
api_router.include_router(recruitment.router)
api_router.include_router(offboarding.router)
api_router.include_router(ai.router)
api_router.include_router(governance.router)
api_router.include_router(demo.router)
