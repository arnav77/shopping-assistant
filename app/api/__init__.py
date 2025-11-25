from fastapi import APIRouter
from .endpoints import chat

# Create the API router
api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
