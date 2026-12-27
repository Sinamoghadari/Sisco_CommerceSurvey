from fastapi import APIRouter
from api.v1.endpoints import contracts, lookups

api_router = APIRouter()

api_router.include_router(lookups.router, prefix="/lookups", tags=["Metadata / Lookups"])
api_router.include_router(contracts.router, prefix="/contracts", tags=["Contracts Management"])
