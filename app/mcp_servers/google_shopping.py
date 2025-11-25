import os
import aiohttp
import json
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta

from .base import BaseMCPServer, ProductQuery, ProductInfo
from ..config import settings

logger = logging.getLogger(__name__)

class GoogleShoppingMCPServer(BaseMCPServer):
    """MCP Server implementation for Google Shopping API"""
    
    def __init__(self):
        super().__init__("google_shopping")
        self.api_key = settings.GOOGLE_SHOPPING_API_KEY
        self.cx = settings.GOOGLE_CUSTOM_SEARCH_ENGINE_ID
        self.base_url = "https://www.googleapis.com/customsearch/v1"
        self.session = aiohttp.ClientSession()
        
    async def search_products(self, query: ProductQuery) -> List[ProductInfo]:
        """Search for products using Google Shopping API"""
        if not all([self.api_key, self.cx]):
            logger.warning("Google Shopping API credentials not configured")
            return []
            
        try:
            params = {
                'key': self.api_key,
                'cx': self.cx,
                'q': query.query,
                'num': min(query.max_results, 10),  # Max 10 results per request
            }
            
            # Add price filters if specified
            price_filters = []
            if query.min_price is not None:
                price_filters.append(f"pbs_priced_1:range=0-{query.max_price}")
            if query.max_price is not None:
                price_filters.append(f"pbs_priced_1:range={query.min_price}-{query.max_price}")
                
            if price_filters:
                params['hq'] = ' '.join(price_filters)
                
            # Add any additional filters
            if 'brand' in query.filters:
                params['hq'] = f"brand:{query.filters['brand']}"
                
            # Add shopping specific parameters
            params.update({
                'tbm': 'shop',  # Shopping results
                'tbs': 'p_ord:p',  # Sort by price (low to high)
            })
            
            async with self.session.get(self.base_url, params=params) as response:
                response.raise_for_status()
                data = await response.json()
                
            return self._parse_google_shopping_response(data)
            
        except Exception as e:
            logger.error(f"Error searching Google Shopping products: {str(e)}", exc_info=True)
            return []
    
    def _parse_google_shopping_response(self, data: Dict) -> List[ProductInfo]:
        """Parse Google Shopping API response into ProductInfo objects"""
        products = []
        
        for item in data.get('items', []):
            try:
                # Extract price information
                price = 0.0
                currency = 'INR'
                price_str = item.get('pagemap', {}).get('offer', [{}])[0].get('price')
                if price_str:
                    try:
                        # Extract numeric value from price string (e.g., "₹12,345" -> 12345)
                        price = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                        if '₹' in price_str or 'INR' in price_str:
                            currency = 'INR'
                        elif '$' in price_str or 'USD' in price_str:
                            currency = 'USD'
                    except (ValueError, TypeError):
                        pass
                
                # Extract image URL
                image_url = ""
                if 'pagemap' in item and 'cse_image' in item['pagemap'] and item['pagemap']['cse_image']:
                    image_url = item['pagemap']['cse_image'][0].get('src', '')
                
                # Extract product info
                product = ProductInfo(
                    id=item.get('cacheId', item.get('link', '')),
                    title=item.get('title', 'No title'),
                    price=price,
                    currency=currency,
                    url=item.get('link', ''),
                    image_url=image_url,
                    description=item.get('snippet', ''),
                    platform="Google Shopping",
                    specifications={
                        "seller": item.get('pagemap', {}).get('product', [{}])[0].get('brand', ''),
                        "availability": item.get('pagemap', {}).get('offer', [{}])[0].get('availability', '')
                    }
                )
                
                products.append(product)
                
            except Exception as e:
                logger.error(f"Error parsing Google Shopping product: {str(e)}", exc_info=True)
                continue
                
        return products
    
    async def get_product_details(self, product_id: str) -> Optional[ProductInfo]:
        """Get detailed information about a specific product"""
        # Google Shopping API doesn't have a direct product details endpoint
        # So we'll do a search with the product ID as the query
        results = await self.search_products(ProductQuery(query=product_id, max_results=1))
        return results[0] if results else None
    
    async def get_product_reviews(self, product_id: str, limit: int = 10) -> List[Dict]:
        """Get reviews for a specific product"""
        # Google Shopping API doesn't provide direct access to reviews
        return []
    
    async def close(self):
        """Close the HTTP session"""
        await self.session.close()

# Register the Google Shopping MCP server
from ..mcp_servers.base import MCPRegistry
MCPRegistry.register("google_shopping", GoogleShoppingMCPServer())
