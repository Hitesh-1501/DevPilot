from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1 import github
from app.api.v1 import issues
from app.api.v1 import workflows
from app.api.v1 import application


api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(github.router)
api_router.include_router(issues.router)
api_router.include_router(workflows.router)
api_router.include_router(application.router)
