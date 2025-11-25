from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from pydantic import BaseModel

class ProductQuery(BaseModel):
    """Base model for product search queries"""
    query: str
    max_results: int = 10
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    filters: Dict[str, Any] = {}

class ProductInfo(BaseModel):
    """Base model for product information"""
    id: str
    title: str
    price: float
    currency: str = "INR"
    url: str
    image_url: Optional[str] = None
    description: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    seller: Optional[str] = None
    specifications: Dict[str, Any] = {}
    platform: str

class BaseMCPServer(ABC):
    """Base class for all MCP (Model-Controller-Presenter) servers"""
    
    def __init__(self, platform_name: str):
        self.platform_name = platform_name
    
    @abstractmethod
    async def search_products(self, query: ProductQuery) -> List[ProductInfo]:
        """Search for products based on the query"""
        pass
    
    @abstractmethod
    async def get_product_details(self, product_id: str) -> Optional[ProductInfo]:
        """Get detailed information about a specific product"""
        pass
    
    @abstractmethod
    async def get_product_reviews(self, product_id: str, limit: int = 10) -> List[Dict]:
        """Get reviews for a specific product"""
        pass
    
    async def get_platform_name(self) -> str:
        """Get the name of the platform this server handles"""
        return self.platform_name

class MCPRegistry:
    """Registry for all MCP servers"""
    _instance = None
    _servers: Dict[str, BaseMCPServer] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MCPRegistry, cls).__new__(cls)
        return cls._instance
    
    @classmethod
    def register(cls, platform_name: str, server: BaseMCPServer):
        """Register a new MCP server"""
        cls._servers[platform_name.lower()] = server
    
    @classmethod
    def get_server(cls, platform_name: str) -> Optional[BaseMCPServer]:
        """Get an MCP server by platform name"""
        return cls._servers.get(platform_name.lower())
    
    @classmethod
    def get_all_servers(cls) -> Dict[str, BaseMCPServer]:
        """Get all registered MCP servers"""
        return cls._servers.copy()
