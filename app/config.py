from pydantic import BaseSettings, HttpUrl, validator
from typing import Optional, List, Dict, Any
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = "Shopping Assistant"
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    
    # API Settings
    API_V1_STR: str = "/api/v1"
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # LLM Settings
    AZURE_OPENAI_API_KEY: Optional[str] = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_ENDPOINT: Optional[str] = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_DEPLOYMENT: Optional[str] = os.getenv("AZURE_OPENAI_DEPLOYMENT")
    
    # FAISS Settings
    FAISS_INDEX_PATH: str = os.getenv("FAISS_INDEX_PATH", "data/faiss_index")
    
    # Shopping APIs
    # Amazon Product Advertising API
    AMAZON_PAAPI_ACCESS_KEY: Optional[str] = os.getenv("AMAZON_PAAPI_ACCESS_KEY")
    AMAZON_PAAPI_SECRET_KEY: Optional[str] = os.getenv("AMAZON_PAAPI_SECRET_KEY")
    AMAZON_PAAPI_ASSOCIATE_TAG: Optional[str] = os.getenv("AMAZON_PAAPI_ASSOCIATE_TAG")
    
    # Google Shopping API
    GOOGLE_SHOPPING_API_KEY: Optional[str] = os.getenv("GOOGLE_SHOPPING_API_KEY")
    GOOGLE_CUSTOM_SEARCH_ENGINE_ID: Optional[str] = os.getenv("GOOGLE_CUSTOM_SEARCH_ENGINE_ID")
    
    FLIPKART_AFFILIATE_ID: Optional[str] = os.getenv("FLIPKART_AFFILIATE_ID")
    FLIPKART_AFFILIATE_TOKEN: Optional[str] = os.getenv("FLIPKART_AFFILIATE_TOKEN")
    
    # DataYuge API Settings
    DATAYUGE_API_KEY: Optional[str] = os.getenv("DATAYUGE_API_KEY")
    DATAYUGE_API_URL: str = os.getenv("DATAYUGE_API_URL", "https://api.datayuge.com/sdk/price/v1/compare")
    
    # Other API keys
    
    class Config:
        case_sensitive = True
        env_file = ".env"

# Create settings instance
settings = Settings()
