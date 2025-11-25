from typing import List, Dict, Any, Optional
from ..mcp_servers.base import ProductQuery, ProductInfo
from ..mcp_servers.base import MCPRegistry
from ..config import settings
import logging

logger = logging.getLogger(__name__)

class ProductService:
    """Service for handling product-related operations"""
    
    def __init__(self):
        self.mcp_registry = MCPRegistry()
        
    async def search_products(
        self, 
        query: str, 
        max_results: int = 10,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ProductInfo]:
        """
        Search for products across all registered MCP servers
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            min_price: Minimum price filter
            max_price: Maximum price filter
            filters: Additional filters to apply
            
        Returns:
            List of ProductInfo objects
        """
        if filters is None:
            filters = {}
            
        # Create product query
        product_query = ProductQuery(
            query=query,
            max_results=max_results,
            min_price=min_price,
            max_price=max_price,
            filters=filters
        )
        
        # Get all registered MCP servers
        mcp_servers = self.mcp_registry.get_all_servers()
        
        # Search products from all MCP servers in parallel
        all_products = []
        
        # For now, we'll just use the DataYuge MCP server
        if 'datayuge' in mcp_servers:
            try:
                datayuge_products = await mcp_servers['datayuge'].search_products(product_query)
                all_products.extend(datayuge_products)
            except Exception as e:
                logger.error(f"Error searching DataYuge products: {str(e)}", exc_info=True)
        
        # Sort products by price (ascending)
        all_products.sort(key=lambda x: x.price)
        
        # Limit results
        return all_products[:max_results]
    
    async def get_product_details(self, product_id: str, platform: str = 'datayuge') -> Optional[ProductInfo]:
        """
        Get detailed information about a specific product
        
        Args:
            product_id: ID of the product
            platform: Platform to get the product from (default: datayuge)
            
        Returns:
            ProductInfo object if found, None otherwise
        """
        mcp_servers = self.mcp_registry.get_all_servers()
        
        if platform in mcp_servers:
            try:
                return await mcp_servers[platform].get_product_details(product_id)
            except Exception as e:
                logger.error(f"Error getting product details from {platform}: {str(e)}", exc_info=True)
                
        return None
    
    async def compare_products(
        self, 
        product_ids: List[str], 
        platform: str = 'datayuge'
    ) -> Dict[str, Any]:
        """
        Compare multiple products
        
        Args:
            product_ids: List of product IDs to compare
            platform: Platform to get the products from (default: datayuge)
            
        Returns:
            Dictionary containing comparison data
        """
        mcp_servers = self.mcp_registry.get_all_servers()
        
        if platform not in mcp_servers:
            return {"error": f"Platform {platform} not found"}
        
        # Get all product details
        products = []
        for product_id in product_ids:
            product = await mcp_servers[platform].get_product_details(product_id)
            if product:
                products.append(product)
        
        # Prepare comparison data
        comparison_data = {
            "type": "comparison",
            "products": products,
            "platform": platform,
            "timestamp": "2023-11-17T10:00:00Z"  # This should be dynamic in production
        }
        
        return comparison_data
