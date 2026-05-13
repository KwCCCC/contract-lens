from fastapi import APIRouter

from app.api.endpoints import admin as admin_endpoint
from app.api.endpoints import config as config_endpoint
from app.api.endpoints import jobs as jobs_endpoint
from app.api.endpoints import reports as reports_endpoint
from app.api.endpoints import samples as samples_endpoint

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(config_endpoint.router)
api_v1.include_router(admin_endpoint.router)
api_v1.include_router(samples_endpoint.router)
api_v1.include_router(jobs_endpoint.router)
api_v1.include_router(reports_endpoint.router)
