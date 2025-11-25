from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, List, Optional
from pydantic import BaseModel

from app.services.mem0_service import mem0_service, UserPreference
from app.dependencies.mem0 import get_mem0_service
from app.services.mem0_service import Mem0Service

router = APIRouter(prefix="/preferences", tags=["preferences"])

class UpdatePreferencesRequest(BaseModel):
    """Request model for updating user preferences.
    
    Attributes:
        brands: List of preferred brands
        sizes: List of preferred sizes
        colors: List of preferred colors
        price_ranges: List of preferred price ranges
        preferred_categories: List of preferred product categories
        features: Dictionary of preferred features
    """
    brands: Optional[List[str]] = None
    sizes: Optional[List[str]] = None
    colors: Optional[List[str]] = None
    price_ranges: Optional[List[Dict[str, float]]] = None
    preferred_categories: Optional[List[str]] = None
    features: Optional[Dict[str, List[str]]] = None

@router.get("/{user_id}", response_model=UserPreference)
async def get_preferences(
    user_id: str,
    mem0: Mem0Service = Depends(get_mem0_service)
):
    """Get user preferences.
    
    Args:
        user_id: The ID of the user
        mem0: Injected Mem0 service
        
    Returns:
        UserPreference: The user's preferences
        
    Raises:
        HTTPException: If user preferences are not found
    """
    preferences = await mem0.get_user_preferences(user_id)
    if not preferences:
        raise HTTPException(status_code=404, detail="User preferences not found")
    return preferences

@router.put("/{user_id}", response_model=UserPreference)
async def update_preferences(
    user_id: str,
    updates: UpdatePreferencesRequest,
    mem0: Mem0Service = Depends(get_mem0_service)
):
    """Update user preferences.
    
    Args:
        user_id: The ID of the user
        updates: The updates to apply to the user's preferences
        mem0: Injected Mem0 service
        
    Returns:
        UserPreference: The updated user preferences
    """
    update_dict = {k: v for k, v in updates.dict().items() if v is not None}
    return await mem0.update_user_preferences(user_id, update_dict)

@router.get("/{user_id}/search-history")
async def get_search_history(
    user_id: str,
    limit: int = 10,
    mem0: Mem0Service = Depends(get_mem0_service)
):
    """Get user's search history.
    
    Args:
        user_id: The ID of the user
        limit: Maximum number of search history items to return
        mem0: Injected Mem0 service
        
    Returns:
        List[SearchHistoryItem]: The user's search history
    """
    return await mem0.get_search_history(user_id, limit)

@router.get("/{user_id}/order-history")
async def get_order_history(
    user_id: str,
    limit: int = 10,
    mem0: Mem0Service = Depends(get_mem0_service)
):
    """Get user's order history.
    
    Args:
        user_id: The ID of the user
        limit: Maximum number of order history items to return
        mem0: Injected Mem0 service
        
    Returns:
        List[OrderItem]: The user's order history
    """
    return await mem0.get_order_history(user_id, limit)
