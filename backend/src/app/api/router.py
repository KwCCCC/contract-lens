from fastapi import APIRouter

from app.api.endpoints import config as config_endpoint

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(config_endpoint.router)
