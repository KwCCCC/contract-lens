from fastapi import APIRouter

from app.api.endpoints import admin as admin_endpoint
from app.api.endpoints import config as config_endpoint

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(config_endpoint.router)
api_v1.include_router(admin_endpoint.router)
