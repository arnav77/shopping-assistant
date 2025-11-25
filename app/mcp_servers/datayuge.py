import os
import httpx
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from .base import BaseMCPServer, ProductQuery, ProductInfo
from ..config import settings

logger = logging.getLogger(__name__)

class DataYugeMCPServer(BaseMCPServer):
    """MCP Server implementation for DataYuge Price Comparison API"""
    
    def __init__(self):
        super().__init__("datayuge")
        self.api_key = settings.DATAYUGE_API_KEY
        self.base_url = settings.DATAYUGE_API_URL
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def search_products(self, query: ProductQuery) -> List[ProductInfo]:
        """Search for products using DataYuge API"""
        if not self.api_key:
            logger.error("DataYuge API key not configured")
            return []
        
        try:
            params = {
                "api_key": self.api_key,
                "q": query.query,
                "page": 1,
                "per_page": min(query.max_results, 50),  # Max 50 results per page
            }
            
            # Add price filters if specified
            if query.min_price is not None:
                params["min_price"] = query.min_price
            if query.max_price is not None:
                params["max_price"] = query.max_price
            
            # Add any additional filters
            params.update(query.filters)
            
            response = await self.client.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()
            
            return self._parse_products(data.get("data", []))
            
        except httpx.HTTPStatusError as e:
            logger.error(f"DataYuge API error: {e.response.status_code} - {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"Error searching DataYuge products: {str(e)}", exc_info=True)
            return []
    
    async def get_product_details(self, product_id: str) -> Optional[ProductInfo]:
        """Get detailed information about a specific product"""
        # DataYuge doesn't have a direct product details endpoint in their free tier
        # So we'll do a search with the product ID as the query
        results = await self.search_products(ProductQuery(query=product_id, max_results=1))
        return results[0] if results else None
    
    async def get_product_reviews(self, product_id: str, limit: int = 10) -> List[Dict]:
        """Get reviews for a specific product"""
        # DataYuge doesn't provide reviews in their free tier
        return []
    
    def _parse_products(self, products_data: List[Dict]) -> List[ProductInfo]:
        """Parse DataYuge API response into ProductInfo objects"""
        parsed_products = []
        
        for item in products_data:
            try:
                # Extract price information
                price = float(item.get("price", {}).get("value", 0))
                currency = item.get("price", {}).get("currency", "INR")
                
                # Extract rating if available
                rating = None
                if "rating" in item and item["rating"]:
                    try:
                        rating = float(item["rating"])
                    except (ValueError, TypeError):
                        pass
                
                # Create ProductInfo object
                product = ProductInfo(
                    id=item.get("id", ""),
                    title=item.get("title", ""),
                    price=price,
                    currency=currency,
                    url=item.get("url", ""),
                    image_url=item.get("image", ""),
                    description=item.get("description", ""),
                    rating=rating,
                    review_count=item.get("reviews_count"),
                    seller=item.get("seller", {}).get("name"),
                    specifications=item.get("specs", {}),
                    platform=item.get("site", "").capitalize() or "Unknown"
                )
                
                parsed_products.append(product)
                
            except Exception as e:
                logger.error(f"Error parsing product data: {e}", exc_info=True)
                continue
        
        return parsed_products
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()

# Register the DataYuge MCP server
from ..mcp_servers.base import MCPRegistry
MCPRegistry.register("datayuge", DataYugeMCPServer())
