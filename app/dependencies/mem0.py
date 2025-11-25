from fastapi import Depends
from app.services.mem0_service import mem0_service

async def get_mem0_service():
    """Dependency that provides the Mem0 service instance.
    
    Yields:
        Mem0Service: An instance of the Mem0 service.
        
    Note:
        Ensures the service is properly closed when the request is done.
    """
    try:
        yield mem0_service
    finally:
        await mem0_service.close()
