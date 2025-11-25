from fastapi import APIRouter, HTTPException, Request, Depends, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
import json
import logging
import re
from datetime import datetime

from ....mcp_servers.base import ProductQuery, ProductInfo
from ....services.product_service import ProductService

logger = logging.getLogger(__name__)

# Initialize services
product_service = ProductService()

router = APIRouter()

class ChatMessage(BaseModel):
    """Represents a message in the chat"""
    role: str  # 'user' or 'assistant'
    content: str
    metadata: Optional[Dict] = None

class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str
    conversation_id: Optional[str] = None
    preferences: Optional[Dict] = None

class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    response: str
    conversation_id: str
    suggestions: List[str] = []
    metadata: Optional[Dict] = None

# In-memory storage for conversation history (replace with a database in production)
conversations: Dict[str, List[ChatMessage]] = {}

# User preferences storage
user_preferences: Dict[str, Dict] = {}

# Product search cache
product_cache: Dict[str, List[Dict]] = {}

def extract_product_query(message: str) -> Dict[str, Any]:
    """Extract product search parameters from user message"""
    # Simple keyword extraction (can be enhanced with NLP)
    query = message.strip()
    
    # Extract price range if mentioned
    price_pattern = r'(?:Rs\.?|₹|INR)?\s*(\d+(?:,\d+)*(?:\.\d+)?)(?:\s*-\s*(?:Rs\.?|₹|INR)?\s*(\d+(?:,\d+)*(?:\.\d+)?))?'
    price_match = re.search(price_pattern, message)
    
    min_price = None
    max_price = None
    
    if price_match:
        if price_match.group(1):
            min_price = float(price_match.group(1).replace(',', ''))
        if price_match.group(2):
            max_price = float(price_match.group(2).replace(',', ''))
        # Remove price from query
        query = re.sub(price_pattern, '', query).strip()
    
    # Extract other filters (brand, etc.)
    filters = {}
    brand_match = re.search(r'\b(brand|make|model)\s+(\w+)', query, re.IGNORECASE)
    if brand_match:
        filters['brand'] = brand_match.group(2)
        query = query.replace(brand_match.group(0), '').strip()
    
    return {
        'query': query,
        'min_price': min_price,
        'max_price': max_price,
        'filters': filters
    }

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Main chat endpoint that handles the conversation with the shopping assistant.
    """
    # Initialize conversation if new
    if not request.conversation_id or request.conversation_id not in conversations:
        conversation_id = str(len(conversations) + 1)
        conversations[conversation_id] = [
            ChatMessage(
                role="assistant",
                content="Hi! I'm your shopping assistant. What product would you like to compare today?"
            )
        ]
        # Initialize user preferences
        user_preferences[conversation_id] = {
            'price_range': None,
            'preferred_brands': [],
            'preferred_platforms': ['datayuge'],
            'last_search': None
        }
    else:
        conversation_id = request.conversation_id
    
    # Add user message to conversation
    user_message = ChatMessage(role="user", content=request.message)
    conversations[conversation_id].append(user_message)
    
    # Process the message
    response_text = ""
    metadata = {}
    suggestions = []
    
    try:
        # Extract product search parameters
        search_params = extract_product_query(request.message)
        
        # If we have a valid search query, search for products
        if search_params['query']:
            # Search for products using the product service
            products = await product_service.search_products(
                query=search_params['query'],
                max_results=5,
                min_price=search_params['min_price'],
                max_price=search_params['max_price'],
                filters=search_params['filters']
            )
            
            if products:
                # Cache the results
                product_cache[conversation_id] = [p.dict() for p in products]
                
                # Generate response
                response_text = f"I found {len(products)} products for '{search_params['query']}':\n\n"
                
                # Add product list to metadata for rich display
                metadata['products'] = [p.dict() for p in products]
                
                # Add product details to response
                for i, product in enumerate(products[:3], 1):
                    response_text += f"{i}. {product.title} - ₹{product.price:,.2f} ({product.platform})\n"
                
                # Add suggestions
                suggestions = [
                    "Show more details",
                    "Compare prices",
                    "Filter by price range"
                ]
                
                # Update user preferences
                user_preferences[conversation_id]['last_search'] = {
                    'query': search_params['query'],
                    'timestamp': datetime.utcnow().isoformat()
                }
            else:
                response_text = "I couldn't find any products matching your search. Could you try with different keywords?"
                suggestions = ["Try a different search term", "Expand search to all categories"]
        else:
            response_text = "I'm not sure what you're looking for. Could you please provide more details about the product?"
            suggestions = ["Search for a product", "Help me find deals", "Show me popular products"]
    
    except Exception as e:
        logger.error(f"Error processing chat message: {str(e)}", exc_info=True)
        response_text = "I encountered an error while processing your request. Please try again later."
        suggestions = ["Try again", "Contact support"]
    
    # Add assistant response to conversation
    assistant_message = ChatMessage(
        role="assistant",
        content=response_text,
        metadata=metadata if metadata else None
    )
    conversations[conversation_id].append(assistant_message)
    
    # Prepare response
    return ChatResponse(
        response=response_text,
        conversation_id=conversation_id,
        suggestions=suggestions,
        metadata=metadata if metadata else None
    )

@router.get("/chat/history/{conversation_id}", response_model=List[ChatMessage])
async def get_chat_history(conversation_id: str):
    """Get the chat history for a specific conversation"""
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversations[conversation_id]

# WebSocket endpoint for real-time chat
@router.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            # Parse the incoming message
            message = json.loads(data)
            
            # Process the message (simplified for now)
            response = {
                "message": f"You said: {message.get('text', '')}",
                "conversation_id": message.get("conversation_id", "new")
            }
            
            await websocket.send_json(response)
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await websocket.close()
