import os
import json
from typing import Dict, List, Optional, Any
import httpx
import logging
from datetime import datetime
from pydantic import BaseModel, Field

from app.config import settings

logger = logging.getLogger(__name__)

class UserPreference(BaseModel):
    user_id: str
    brands: List[str] = Field(default_factory=list)
    sizes: List[str] = Field(default_factory=list)
    colors: List[str] = Field(default_factory=list)
    price_ranges: List[Dict[str, float]] = Field(default_factory=list)
    preferred_categories: List[str] = Field(default_factory=list)
    features: Dict[str, List[str]] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class SearchHistoryItem(BaseModel):
    query: str
    filters: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    results_count: int = 0

class OrderItem(BaseModel):
    product_id: str
    name: str
    price: float
    quantity: int
    ordered_at: datetime
    platform: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

class Mem0Service:
    def __init__(self, api_key: Optional[str] = None, base_url: str = "https://api.mem0.xyz/v1"):
        self.api_key = api_key or settings.MEM0_API_KEY
        self.base_url = base_url
        self.client = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
        )
    
    async def close(self):
        await self.client.aclose()

    async def get_user_preferences(self, user_id: str) -> Optional[UserPreference]:
        """Get user preferences from Mem0"""
        try:
            response = await self.client.get(f"/preferences/{user_id}")
            response.raise_for_status()
            return UserPreference(**response.json())
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            logger.error(f"Error getting user preferences: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error getting user preferences: {str(e)}")
            raise

    async def update_user_preferences(self, user_id: str, updates: Dict[str, Any]) -> UserPreference:
        """Update user preferences in Mem0"""
        try:
            current = await self.get_user_preferences(user_id) or UserPreference(user_id=user_id)
            
            update_data = current.dict()
            for key, value in updates.items():
                if key in update_data:
                    if isinstance(update_data[key], list) and isinstance(value, list):
                        update_data[key] = list(set(update_data[key] + value))
                    elif isinstance(update_data[key], dict) and isinstance(value, dict):
                        update_data[key].update(value)
                    else:
                        update_data[key] = value
            
            update_data['updated_at'] = datetime.utcnow().isoformat()
            
            response = await self.client.put(
                f"/preferences/{user_id}",
                json=update_data
            )
            response.raise_for_status()
            return UserPreference(**response.json())
        except Exception as e:
            logger.error(f"Error updating user preferences: {str(e)}")
            raise

    async def add_search_history(self, user_id: str, query: str, filters: Dict[str, Any], results_count: int = 0) -> SearchHistoryItem:
        """Add a search to user's history"""
        try:
            item = SearchHistoryItem(
                query=query,
                filters=filters,
                results_count=results_count
            )
            response = await self.client.post(
                f"/users/{user_id}/searches",
                json=item.dict()
            )
            response.raise_for_status()
            return SearchHistoryItem(**response.json())
        except Exception as e:
            logger.error(f"Error adding search history: {str(e)}")
            raise

    async def get_search_history(self, user_id: str, limit: int = 10) -> List[SearchHistoryItem]:
        """Get user's search history"""
        try:
            response = await self.client.get(
                f"/users/{user_id}/searches",
                params={"limit": limit}
            )
            response.raise_for_status()
            return [SearchHistoryItem(**item) for item in response.json()]
        except Exception as e:
            logger.error(f"Error getting search history: {str(e)}")
            raise

    async def add_order(self, user_id: str, order_items: List[Dict[str, Any]]) -> List[OrderItem]:
        """Add order to user's history"""
        try:
            items = [OrderItem(**item) for item in order_items]
            response = await self.client.post(
                f"/users/{user_id}/orders",
                json=[item.dict() for item in items]
            )
            response.raise_for_status()
            return [OrderItem(**item) for item in response.json()]
        except Exception as e:
            logger.error(f"Error adding order: {str(e)}")
            raise

    async def get_order_history(self, user_id: str, limit: int = 10) -> List[OrderItem]:
        """Get user's order history"""
        try:
            response = await self.client.get(
                f"/users/{user_id}/orders",
                params={"limit": limit}
            )
            response.raise_for_status()
            return [OrderItem(**item) for item in response.json()]
        except Exception as e:
            logger.error(f"Error getting order history: {str(e)}")
            raise

    async def get_recommendations(self, user_id: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Get personalized recommendations based on user's preferences and history"""
        try:
            params = {"user_id": user_id}
            if context:
                params.update(context)
            
            response = await self.client.get(
                "/recommendations",
                params=params
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error getting recommendations: {str(e)}")
            raise

# Singleton instance
mem0_service = Mem0Service()
