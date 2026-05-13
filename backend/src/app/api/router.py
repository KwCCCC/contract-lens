from fastapi import APIRouter

from app.api.endpoints import admin as admin_endpoint
from app.api.endpoints import chatbot as chatbot_endpoint
from app.api.endpoints import config as config_endpoint
from app.api.endpoints import jobs as jobs_endpoint
from app.api.endpoints import packages as packages_endpoint
from app.api.endpoints import reports as reports_endpoint
from app.api.endpoints import samples as samples_endpoint
from app.sse import handler as sse_handler

api_v1 = APIRouter(prefix="/api/v1")
api_v1.include_router(config_endpoint.router)
api_v1.include_router(admin_endpoint.router)
api_v1.include_router(samples_endpoint.router)
api_v1.include_router(jobs_endpoint.router)
api_v1.include_router(reports_endpoint.router)
api_v1.include_router(sse_handler.router)
api_v1.include_router(chatbot_endpoint.router)
api_v1.include_router(packages_endpoint.router)
