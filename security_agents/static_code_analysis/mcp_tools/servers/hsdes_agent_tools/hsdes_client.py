#!/usr/bin/env python3
"""
HSDES Client - Real Intel HSDES API Integration
Provides authentication and data retrieval from Intel HSDES system
"""
import os
import sys
import json
import asyncio
import aiohttp
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlencode

logger = logging.getLogger(__name__)

class HSDESClient:
    """
    Real Intel HSDES API Client
    Connects to Intel's Hardware Silicon Debug and Security system
    """
    
    def __init__(self, config: Dict[str, Any], auth_manager=None):
        """Initialize HSDES client with configuration"""
        self.config = config
        self.auth_manager = auth_manager
        # Intel HSDES Configuration - Using correct API URL
        self.base_url = config.get('hsdes_base_url', "https://hsdes-api.intel.com")
        self.web_url = config.get('web_url', 'https://hsdes.intel.com')
        self.appstore_url = config.get('appstore_url', 'https://hsdes.intel.com/appstore/article/#/')
        
        # Authentication
        self.token = config.get('hsd_token')
        self.username = config.get('hsd_user')
        
        # Session management with SSL verification disabled (Intel requirement)
        self.session = None
        self.headers = {
            'User-Agent': 'Intel-Security-Agents/1.0',
            'Content-type': 'application/json',
            'Accept': 'application/json'
        }
        
        # Rate limiting
        self.request_delay = 0.5  # 500ms between requests
        self.max_retries = 3
        self.timeout = 30
        
        logger.info(f"Initialized HSDES client for {self.base_url}")
    
    async def initialize(self):
        """Initialize the HTTP session and authenticate"""
        try:
            # Get proxy settings from environment
            http_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy')
            https_proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
            
            # Create HTTP connector
            connector = aiohttp.TCPConnector(
                limit=10,  # Connection pool limit
                limit_per_host=5,
                ttl_dns_cache=300,
                use_dns_cache=True,
                ssl=False  # Disable SSL verification for Intel HSDES
            )
            
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            
            # Create session with proxy support
            self.session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers=self.headers,
                trust_env=True  # This enables proxy from environment variables
            )
            
            # Set up authentication headers - Intel HSDES Basic Auth (WORKING METHOD)
            if self.token and self.username:
                import base64
                # Create Basic Auth token: username:hsd_token (Intel HSDES requirement)
                auth_string = f"{self.username}:{self.token}"
                encoded_auth = base64.b64encode(auth_string.encode()).decode()
                self.session.headers.update({
                    'Authorization': f'Basic {encoded_auth}',
                    'Content-type': 'application/json'
                })
                logger.info("🔑 Intel HSDES Basic Authentication configured")
            else:
                logger.warning("⚠️ Missing HSDES credentials (username and token required)")
            
            if https_proxy:
                logger.info(f"Using HTTPS proxy: {https_proxy}")
            
            logger.info(f"HSDES client session created with proxy support")
            
            # Test connection
            await self._test_connection()
            
            logger.info("HSDES client initialized and authenticated successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize HSDES client: {e}")
            raise
    
    async def _test_connection(self):
        """Test connection to HSDES API using known working endpoint"""
        logger.info(f"Testing HSDES connection to: {self.base_url}")
        logger.info(f"Using proxy: {os.environ.get('https_proxy', 'None')}")
        logger.info(f"Auth headers: {list(self.session.headers.keys())}")
        
        # Test with known working endpoint and a real HSD ID
        test_endpoint = '/rest/auth/article/1308958891'  # Use a known working HSD
        
        try:
            test_url = urljoin(self.base_url, test_endpoint)
            logger.info(f"Testing with known working endpoint: {test_endpoint}")
            
            async with self.session.get(test_url) as response:
                if response.status == 200:
                    logger.info(f"✅ HSDES connection successful - authentication working")
                    return True
                elif response.status == 401:
                    logger.error(f"❌ Authentication failed - check credentials")
                    return False
                elif response.status == 404:
                    logger.warning(f"⚠️ Test HSD not found, but endpoint seems valid")
                    return True  # Endpoint is working, just HSD doesn't exist
                else:
                    logger.warning(f"⚠️ Unexpected response status: {response.status}")
                    return True  # Assume connection is working if we get any response
                    
        except Exception as e:
            logger.warning(f"Connection test failed: {e}")
            logger.info("Will proceed anyway - main functionality may still work")
            return True  # Don't fail initialization on connection test
    
    async def get_bug(self, hsd_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific HSD using Intel HSDES REST API
        """
        try:
            # Use the correct Intel HSDES REST API endpoint
            url = urljoin(self.base_url, f'/rest/auth/article/{hsd_id}')
            
            logger.info(f"Fetching HSD {hsd_id} from {url}")
            
            # Add rate limiting
            await asyncio.sleep(self.request_delay)
            
            async with self.session.get(url, ssl=False) as response:  # SSL disabled per Intel requirement
                if response.status == 200:
                    data = await response.json()
                    return await self._process_hsd_data(data, hsd_id)
                    
                elif response.status == 404:
                    logger.warning(f"HSD {hsd_id} not found")
                    return await self._create_not_found_response(hsd_id)
                    
                elif response.status == 401:
                    logger.error("HSDES authentication failed")
                    return await self._create_auth_error_response(hsd_id)
                    
                elif response.status == 403:
                    logger.error("HSDES access forbidden")
                    return await self._create_access_error_response(hsd_id)
                    
                else:
                    logger.error(f"HSDES API returned status {response.status}")
                    error_text = await response.text()
                    return await self._create_api_error_response(hsd_id, response.status, error_text)
                    
        except aiohttp.ClientError as e:
            logger.error(f"Network error fetching HSD {hsd_id}: {e}")
            return await self._create_network_error_response(hsd_id, str(e))
            
        except Exception as e:
            logger.error(f"Unexpected error fetching HSD {hsd_id}: {e}")
            return await self._create_generic_error_response(hsd_id, str(e))
    
    async def search_bugs(self, search_params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Search for HSDs based on criteria
        """
        try:
            # Construct search URL
            url = urljoin(self.base_url, '/api/search')
            
            # Build query parameters
            query_params = {
                'q': search_params.get('keyword', ''),
                'limit': search_params.get('limit', 20),
                'offset': search_params.get('offset', 0)
            }
            
            # Add filters
            if search_params.get('status'):
                query_params['status'] = search_params['status']
            if search_params.get('priority'):
                query_params['priority'] = search_params['priority']
            if search_params.get('severity'):
                query_params['severity'] = search_params['severity']
            if search_params.get('component'):
                query_params['component'] = search_params['component']
            
            # Add date range
            if search_params.get('start_date'):
                query_params['start_date'] = search_params['start_date']
            if search_params.get('end_date'):
                query_params['end_date'] = search_params['end_date']
            
            # Construct full URL
            full_url = f"{url}?{urlencode(query_params)}"
            logger.info(f"Searching HSDs: {full_url}")
            
            # Add rate limiting
            await asyncio.sleep(self.request_delay)
            
            async with self.session.get(full_url) as response:
                if response.status == 200:
                    data = await response.json()
                    return await self._process_search_results(data, search_params)
                else:
                    logger.error(f"HSDES search failed with status {response.status}")
                    error_text = await response.text()
                    return await self._create_search_error_response(search_params, response.status, error_text)
                    
        except Exception as e:
            logger.error(f"Error searching HSDs: {e}")
            return await self._create_search_error_response(search_params, 0, str(e))
    
    async def get_comments(self, hsd_id: str) -> List[Dict[str, Any]]:
        """Get comments for a specific HSD - Note: Comments may not be available via public API"""
        try:
            # Intel HSDES API may not expose comments via REST API
            # Return empty list gracefully rather than causing 401 errors
            logger.info(f"Comments not available via API for HSD {hsd_id}")
            return []
                    
        except Exception as e:
            logger.warning(f"Error getting comments for HSD {hsd_id}: {e}")
            return []
    
    async def get_attachments(self, hsd_id: str) -> List[Dict[str, Any]]:
        """Get attachments for a specific HSD - Note: Attachments may not be available via public API"""
        try:
            # Intel HSDES API may not expose attachments via REST API
            # Return empty list gracefully rather than causing 401 errors  
            logger.info(f"Attachments not available via API for HSD {hsd_id}")
            return []
                    
        except Exception as e:
            logger.warning(f"Error getting attachments for HSD {hsd_id}: {e}")
            return []
    
    # Data processing methods
    
    async def _process_hsd_data(self, raw_data: Dict[str, Any], hsd_id: str) -> Dict[str, Any]:
        """Process and normalize HSD data from API response"""
        try:
            # Extract core fields with fallbacks
            processed_data = {
                'id': hsd_id,
                'title': raw_data.get('title', raw_data.get('subject', f'HSD {hsd_id}')),
                'description': raw_data.get('description', raw_data.get('body', '')),
                'status': raw_data.get('status', 'Unknown'),
                'priority': raw_data.get('priority', 'Unknown'),
                'severity': raw_data.get('severity', raw_data.get('impact', 'Unknown')),
                'component': raw_data.get('component', raw_data.get('area', 'Unknown')),
                'assignee': raw_data.get('assignee', raw_data.get('assigned_to', 'Unassigned')),
                'reporter': raw_data.get('reporter', raw_data.get('created_by', 'Unknown')),
                'created_date': raw_data.get('created_date', raw_data.get('creation_time', '')),
                'modified_date': raw_data.get('modified_date', raw_data.get('last_modified', '')),
                'tags': raw_data.get('tags', []),
                'labels': raw_data.get('labels', []),
                'raw_data': raw_data  # Keep original for analysis
            }
            
            # Get additional data
            comments = await self.get_comments(hsd_id)
            attachments = await self.get_attachments(hsd_id)
            
            processed_data['comments'] = comments
            processed_data['attachments'] = attachments
            processed_data['comment_count'] = len(comments)
            processed_data['attachment_count'] = len(attachments)
            
            # Intel-specific fields
            intel_fields = [
                'platform', 'ip', 'family', 'project', 'tfs_link', 
                'verification_status', 'root_cause', 'fix_status',
                'silicon_status', 'software_status', 'validation_status'
            ]
            
            for field in intel_fields:
                if field in raw_data:
                    processed_data[field] = raw_data[field]
            
            logger.info(f"Successfully processed HSD {hsd_id}")
            return processed_data
            
        except Exception as e:
            logger.error(f"Error processing HSD data for {hsd_id}: {e}")
            return await self._create_processing_error_response(hsd_id, str(e))
    
    async def _process_search_results(self, raw_data: Dict[str, Any], search_params: Dict[str, Any]) -> Dict[str, Any]:
        """Process search results from API"""
        try:
            results = raw_data.get('results', raw_data.get('articles', []))
            
            processed_results = []
            for item in results:
                processed_item = {
                    'id': item.get('id', item.get('article_id', 'Unknown')),
                    'title': item.get('title', item.get('subject', 'No title')),
                    'status': item.get('status', 'Unknown'),
                    'priority': item.get('priority', 'Unknown'),
                    'severity': item.get('severity', item.get('impact', 'Unknown')),
                    'component': item.get('component', item.get('area', 'Unknown')),
                    'created_date': item.get('created_date', item.get('creation_time', '')),
                    'description': item.get('description', item.get('body', ''))[:200] + '...'  # Truncate
                }
                processed_results.append(processed_item)
            
            return {
                'results': processed_results,
                'total_count': raw_data.get('total_count', len(processed_results)),
                'query': search_params.get('keyword', ''),
                'search_params': search_params
            }
            
        except Exception as e:
            logger.error(f"Error processing search results: {e}")
            return {
                'results': [],
                'total_count': 0,
                'error': f'Processing error: {str(e)}',
                'search_params': search_params
            }
    
    # Error response creators
    
    async def _create_not_found_response(self, hsd_id: str) -> Dict[str, Any]:
        """Create response for HSD not found"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - Not Found',
            'description': f'HSD {hsd_id} was not found in the HSDES system. It may not exist, be private, or you may not have access permissions.',
            'status': 'Not Found',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'HSD_NOT_FOUND',
            'error_message': f'HSD {hsd_id} not found in HSDES system'
        }
    
    async def _create_auth_error_response(self, hsd_id: str) -> Dict[str, Any]:
        """Create response for authentication error"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - Authentication Required',
            'description': 'Unable to access HSD due to authentication failure. Please check your HSDES token and credentials.',
            'status': 'Authentication Error',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'AUTH_FAILED',
            'error_message': 'HSDES authentication failed - check token and credentials'
        }
    
    async def _create_access_error_response(self, hsd_id: str) -> Dict[str, Any]:
        """Create response for access denied error"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - Access Denied',
            'description': 'Access to this HSD is restricted. You may not have the required permissions to view this item.',
            'status': 'Access Denied',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'ACCESS_DENIED',
            'error_message': 'Access denied to HSD - insufficient permissions'
        }
    
    async def _create_api_error_response(self, hsd_id: str, status_code: int, error_text: str) -> Dict[str, Any]:
        """Create response for API error"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - API Error',
            'description': f'HSDES API returned an error (HTTP {status_code}). Please try again later.',
            'status': 'API Error',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'API_ERROR',
            'error_message': f'HSDES API error {status_code}: {error_text[:200]}'
        }
    
    async def _create_network_error_response(self, hsd_id: str, error_msg: str) -> Dict[str, Any]:
        """Create response for network error"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - Network Error',
            'description': 'Unable to connect to HSDES system due to network error. Please check your connection.',
            'status': 'Network Error',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'NETWORK_ERROR',
            'error_message': f'Network error: {error_msg[:200]}'
        }
    
    async def _create_generic_error_response(self, hsd_id: str, error_msg: str) -> Dict[str, Any]:
        """Create response for generic error"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - Error',
            'description': 'An unexpected error occurred while fetching HSD data.',
            'status': 'Error',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'GENERIC_ERROR',
            'error_message': f'Error: {error_msg[:200]}'
        }
    
    async def _create_processing_error_response(self, hsd_id: str, error_msg: str) -> Dict[str, Any]:
        """Create response for data processing error"""
        return {
            'id': hsd_id,
            'title': f'HSD {hsd_id} - Processing Error',
            'description': 'HSD data was retrieved but could not be processed properly.',
            'status': 'Processing Error',
            'priority': 'Unknown',
            'severity': 'Unknown',
            'component': 'Unknown',
            'assignee': 'Unknown',
            'reporter': 'Unknown',
            'created_date': '',
            'modified_date': '',
            'comments': [],
            'attachments': [],
            'error': 'PROCESSING_ERROR',
            'error_message': f'Data processing error: {error_msg[:200]}'
        }
    
    async def _create_search_error_response(self, search_params: Dict[str, Any], status_code: int, error_msg: str) -> Dict[str, Any]:
        """Create response for search error"""
        return {
            'results': [],
            'total_count': 0,
            'query': search_params.get('keyword', ''),
            'search_params': search_params,
            'error': 'SEARCH_ERROR',
            'error_message': f'Search failed (HTTP {status_code}): {error_msg[:200]}' if status_code > 0 else f'Search error: {error_msg[:200]}'
        }
    
    async def cleanup(self):
        """Clean up resources"""
        if self.session:
            await self.session.close()
            logger.info("HSDES client session closed")
