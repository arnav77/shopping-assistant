"""
MCP (Model-Controller-Presenter) servers for different shopping platforms.
"""

# Import all MCP servers to ensure they're registered
from .base import MCPRegistry, BaseMCPServer, ProductQuery, ProductInfo

# Import specific MCP server implementations
# These imports will trigger the registration of the MCP servers
from .datayuge import DataYugeMCPServer  # noqa: F401

# This ensures that the MCP servers are registered when the package is imported
__all__ = [
    'MCPRegistry',
    'BaseMCPServer',
    'ProductQuery',
    'ProductInfo',
    'DataYugeMCPServer'
]
