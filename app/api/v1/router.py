"""Aggregates v1 routers. Mounted at /api/v1.

Route modules are included when their phases are implemented.
Register static paths before path parameters:
payments `/my` and `/reports/summary` before `/{id}`;
events `/upcoming` before `/{id}`.
"""

from fastapi import APIRouter
from app.api.v1.auth import router as auth_router
from app.api.v1.users import router as users_router
from app.api.v1.payments import router as payments_router
from app.api.v1.events import router as events_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(users_router)
router.include_router(payments_router)
router.include_router(events_router)
