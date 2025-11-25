import os
import aiohttp
import hmac
import hashlib
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Dict, Optional, Any
import logging

from .base import BaseMCPServer, ProductQuery, ProductInfo
from ..config import settings

logger = logging.getLogger(__name__)

class AmazonMCPServer(BaseMCPServer):
    """MCP Server implementation for Amazon Product Advertising API"""
    
    def __init__(self):
        super().__init__("amazon")
        self.access_key = settings.AMAZON_PAAPI_ACCESS_KEY
        self.secret_key = settings.AMAZON_PAAPI_SECRET_KEY
        self.associate_tag = settings.AMAZON_PAAPI_ASSOCIATE_TAG
        self.region = 'webservices.amazon.in'  # For Amazon India
        self.uri = "/onca/xml"
        self.endpoint = f"https://{self.region}{self.uri}"
        self.session = aiohttp.ClientSession()
        
    def _generate_timestamp(self):
        return datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    
    def _sign(self, key, msg):
        return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()
    
    def _get_signature_key(self, key, date_stamp, region_name, service_name):
        k_date = self._sign(("AWS4" + key).encode('utf-8'), date_stamp)
        k_region = self._sign(k_date, region_name)
        k_service = self._sign(k_region, service_name)
        k_signing = self._sign(k_service, 'aws4_request')
        return k_signing
    
    async def search_products(self, query: ProductQuery) -> List[ProductInfo]:
        """Search for products on Amazon"""
        if not all([self.access_key, self.secret_key, self.associate_tag]):
            logger.warning("Amazon PA-API credentials not configured")
            return []
            
        try:
            # Prepare search parameters
            params = {
                'Service': 'AWSECommerceService',
                'Operation': 'ItemSearch',
                'AWSAccessKeyId': self.access_key,
                'AssociateTag': self.associate_tag,
                'SearchIndex': 'All',
                'Keywords': query.query,
                'ResponseGroup': 'ItemAttributes,Offers,Images,Reviews',
                'Timestamp': self._generate_timestamp(),
                'Sort': 'relevancerank',
                'Availability': 'Available'
            }
            
            # Add price filters if specified
            if query.min_price is not None:
                params['MinimumPrice'] = str(int(query.min_price * 100))  # Convert to paise
            if query.max_price is not None:
                params['MaximumPrice'] = str(int(query.max_price * 100))  # Convert to paise
                
            # Add any additional filters
            if 'category' in query.filters:
                params['SearchIndex'] = query.filters['category']
            if 'brand' in query.filters:
                params['Brand'] = query.filters['brand']
                
            # Sort and sign the parameters
            params = dict(sorted(params.items()))
            
            # Create the string to sign
            query_string = '&'.join(
                f"{urllib.parse.quote_plus(k)}={urllib.parse.quote_plus(str(v))}" 
                for k, v in params.items()
            )
            
            # Generate the signature
            string_to_sign = f"GET\n{self.region}\n{self.uri}\n{query_string}"
            
            # Get the signing key
            signature_key = self._get_signature_key(
                self.secret_key,
                datetime.utcnow().strftime('%Y%m%d'),
                'us-east-1',  # Default region for signing
                'ProductAdvertisingAPI'
            )
            
            # Calculate the signature
            signature = hmac.new(
                signature_key,
                string_to_sign.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            # Add the signature to the parameters
            params['Signature'] = signature
            
            # Make the request
            async with self.session.get(self.endpoint, params=params) as response:
                response.raise_for_status()
                xml_data = await response.text()
                
            # Parse the XML response
            return self._parse_amazon_response(xml_data)
            
        except Exception as e:
            logger.error(f"Error searching Amazon products: {str(e)}", exc_info=True)
            return []
    
    def _parse_amazon_response(self, xml_data: str) -> List[ProductInfo]:
        """Parse Amazon's XML response into ProductInfo objects"""
        try:
            root = ET.fromstring(xml_data)
            namespaces = {'ns': 'http://webservices.amazon.com/AWSECommerceService/2013-08-01'}
            
            products = []
            
            # Find all items in the response
            for item in root.findall('.//ns:Item', namespaces):
                try:
                    # Extract basic information
                    title = item.find('.//ns:Title', namespaces)
                    price = item.find('.//ns:FormattedPrice', namespaces)
                    url = item.find('.//ns:DetailPageURL', namespaces)
                    image_url = item.find('.//ns:MediumImage/ns:URL', namespaces)
                    
                    # Extract rating information
                    rating = None
                    review_count = None
                    if item.find('.//ns:CustomerReviews/ns:IFrameURL', namespaces) is not None:
                        rating_elem = item.find('.//ns:CustomerReviews/ns:AverageRating', namespaces)
                        if rating_elem is not None:
                            try:
                                rating = float(rating_elem.text)
                            except (ValueError, TypeError):
                                pass
                        
                        review_count_elem = item.find('.//ns:CustomerReviews/ns:TotalReviews', namespaces)
                        if review_count_elem is not None:
                            try:
                                review_count = int(review_count_elem.text)
                            except (ValueError, TypeError):
                                pass
                    
                    # Create ProductInfo object
                    product = ProductInfo(
                        id=item.find('.//ns:ASIN', namespaces).text,
                        title=title.text if title is not None else "No title",
                        price=float(price.text.replace('₹', '').replace(',', '')) if price is not None else 0.0,
                        currency='INR',
                        url=url.text if url is not None else "",
                        image_url=image_url.text if image_url is not None else "",
                        description=item.find('.//ns:Feature', namespaces).text if item.find('.//ns:Feature', namespaces) is not None else "",
                        rating=rating,
                        review_count=review_count,
                        seller="Amazon",
                        specifications={
                            "brand": item.find('.//ns:Brand', namespaces).text if item.find('.//ns:Brand', namespaces) is not None else "",
                            "manufacturer": item.find('.//ns:Manufacturer', namespaces).text if item.find('.//ns:Manufacturer', namespaces) is not None else ""
                        },
                        platform="Amazon"
                    )
                    
                    products.append(product)
                    
                except Exception as e:
                    logger.error(f"Error parsing Amazon product: {str(e)}", exc_info=True)
                    continue
                    
            return products
            
        except Exception as e:
            logger.error(f"Error parsing Amazon API response: {str(e)}", exc_info=True)
            return []
    
    async def get_product_details(self, product_id: str) -> Optional[ProductInfo]:
        """Get detailed information about a specific product by ASIN"""
        if not all([self.access_key, self.secret_key, self.associate_tag]):
            logger.warning("Amazon PA-API credentials not configured")
            return None
            
        try:
            params = {
                'Service': 'AWSECommerceService',
                'Operation': 'ItemLookup',
                'AWSAccessKeyId': self.access_key,
                'AssociateTag': self.associate_tag,
                'ItemId': product_id,
                'IdType': 'ASIN',
                'ResponseGroup': 'ItemAttributes,Offers,Images,Reviews',
                'Timestamp': self._generate_timestamp()
            }
            
            # Sort and sign the parameters (same as in search_products)
            params = dict(sorted(params.items()))
            query_string = '&'.join(
                f"{urllib.parse.quote_plus(k)}={urllib.parse.quote_plus(str(v))}" 
                for k, v in params.items()
            )
            
            string_to_sign = f"GET\n{self.region}\n{self.uri}\n{query_string}"
            signature_key = self._get_signature_key(
                self.secret_key,
                datetime.utcnow().strftime('%Y%m%d'),
                'us-east-1',
                'ProductAdvertisingAPI'
            )
            
            signature = hmac.new(
                signature_key,
                string_to_sign.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            params['Signature'] = signature
            
            async with self.session.get(self.endpoint, params=params) as response:
                response.raise_for_status()
                xml_data = await response.text()
                
            # Parse the response
            products = self._parse_amazon_response(xml_data)
            return products[0] if products else None
            
        except Exception as e:
            logger.error(f"Error getting Amazon product details: {str(e)}", exc_info=True)
            return None
    
    async def get_product_reviews(self, product_id: str, limit: int = 10) -> List[Dict]:
        """Get reviews for a specific product"""
        # Amazon PA-API doesn't provide direct access to reviews in the free tier
        # This would require using the Product Advertising API with the Reviews response group
        # and parsing the iframe URL, which is against Amazon's terms of service
        return []
    
    async def close(self):
        """Close the HTTP session"""
        await self.session.close()

# Register the Amazon MCP server
from ..mcp_servers.base import MCPRegistry
MCPRegistry.register("amazon", AmazonMCPServer())
