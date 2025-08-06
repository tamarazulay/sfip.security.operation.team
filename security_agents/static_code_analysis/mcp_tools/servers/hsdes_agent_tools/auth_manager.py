#!/usr/bin/env python3
"""
Authentication Manager for Intel HSDES API
Handles various authentication methods and token management
"""
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class AuthenticationManager:
    """
    Manages authentication for Intel HSDES API
    Supports API tokens, basic auth, and session management
    """
    
    def __init__(self, auth_config: Dict[str, Any]):
        """
        Initialize authentication manager
        
        Args:
            auth_config: Authentication configuration
                - auth_method: 'api_key', 'basic', 'session'
                - api_key: API token
                - username: Username
                - password: Password (if using basic auth)
        """
        self.config = auth_config
        self.auth_method = auth_config.get('auth_method', 'api_key')
        self.api_key = auth_config.get('api_key')
        self.username = auth_config.get('username')
        self.password = auth_config.get('password')
        
        # Session management
        self.session_token = None
        self.session_expires = None
        self.token_refresh_threshold = timedelta(minutes=30)
        
        # Validation
        self._validate_config()
        
        logger.info(f"Authentication manager initialized with method: {self.auth_method}")
    
    def _validate_config(self):
        """Validate authentication configuration"""
        if self.auth_method == 'api_key':
            if not self.api_key:
                raise ValueError("API key is required for api_key authentication method")
        
        elif self.auth_method == 'basic':
            if not self.username or not self.password:
                raise ValueError("Username and password are required for basic authentication method")
        
        elif self.auth_method == 'session':
            if not self.username:
                raise ValueError("Username is required for session authentication method")
        
        else:
            raise ValueError(f"Unsupported authentication method: {self.auth_method}")
    
    def get_auth_headers(self) -> Dict[str, str]:
        """
        Get authentication headers for HTTP requests
        
        Returns:
            Dictionary of headers for authentication
        """
        headers = {}
        
        if self.auth_method == 'api_key':
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
                headers['X-HSDES-Token'] = self.api_key
        
        elif self.auth_method == 'basic':
            if self.username and self.password:
                import base64
                credentials = f"{self.username}:{self.password}"
                encoded_credentials = base64.b64encode(credentials.encode()).decode()
                headers['Authorization'] = f'Basic {encoded_credentials}'
        
        elif self.auth_method == 'session':
            if self.session_token:
                headers['Authorization'] = f'Session {self.session_token}'
            elif self.username:
                headers['X-HSDES-User'] = self.username
        
        # Add user information if available
        if self.username:
            headers['X-HSDES-User'] = self.username
        
        return headers
    
    def get_auth_params(self) -> Dict[str, str]:
        """
        Get authentication parameters for URL queries
        
        Returns:
            Dictionary of URL parameters for authentication
        """
        params = {}
        
        if self.auth_method == 'api_key' and self.api_key:
            params['token'] = self.api_key
        
        if self.username:
            params['user'] = self.username
        
        return params
    
    async def authenticate_session(self, http_session) -> bool:
        """
        Perform session-based authentication
        
        Args:
            http_session: aiohttp session for making requests
            
        Returns:
            True if authentication successful, False otherwise
        """
        if self.auth_method != 'session':
            return True  # No session auth needed
        
        try:
            # Check if session is still valid
            if self._is_session_valid():
                return True
            
            # Perform session authentication
            auth_url = 'https://hsdes-api.intel.com/api/auth/login'
            auth_data = {
                'username': self.username
            }
            
            if self.password:
                auth_data['password'] = self.password
            
            async with http_session.post(auth_url, json=auth_data) as response:
                if response.status == 200:
                    data = await response.json()
                    self.session_token = data.get('token')
                    expires_in = data.get('expires_in', 3600)  # Default 1 hour
                    self.session_expires = datetime.now() + timedelta(seconds=expires_in)
                    
                    logger.info("Session authentication successful")
                    return True
                else:
                    logger.error(f"Session authentication failed: {response.status}")
                    return False
        
        except Exception as e:
            logger.error(f"Session authentication error: {e}")
            return False
    
    def _is_session_valid(self) -> bool:
        """Check if current session is still valid"""
        if not self.session_token or not self.session_expires:
            return False
        
        # Check if token expires soon
        time_until_expiry = self.session_expires - datetime.now()
        return time_until_expiry > self.token_refresh_threshold
    
    async def refresh_session(self, http_session) -> bool:
        """
        Refresh session token if needed
        
        Args:
            http_session: aiohttp session for making requests
            
        Returns:
            True if refresh successful or not needed, False otherwise
        """
        if self.auth_method != 'session':
            return True
        
        if self._is_session_valid():
            return True
        
        logger.info("Refreshing session token")
        return await self.authenticate_session(http_session)
    
    def is_authenticated(self) -> bool:
        """
        Check if authentication is properly configured
        
        Returns:
            True if authentication is set up, False otherwise
        """
        if self.auth_method == 'api_key':
            return bool(self.api_key)
        
        elif self.auth_method == 'basic':
            return bool(self.username and self.password)
        
        elif self.auth_method == 'session':
            return bool(self.session_token or self.username)
        
        return False
    
    def get_auth_info(self) -> Dict[str, Any]:
        """
        Get authentication information for debugging
        
        Returns:
            Dictionary with authentication status information
        """
        info = {
            'auth_method': self.auth_method,
            'username': self.username,
            'has_api_key': bool(self.api_key),
            'has_password': bool(self.password),
            'has_session_token': bool(self.session_token),
            'is_authenticated': self.is_authenticated()
        }
        
        if self.session_expires:
            info['session_expires'] = self.session_expires.isoformat()
            info['session_valid'] = self._is_session_valid()
        
        return info
    
    def update_credentials(self, **kwargs):
        """
        Update authentication credentials
        
        Args:
            **kwargs: New credential values (api_key, username, password, etc.)
        """
        if 'api_key' in kwargs:
            self.api_key = kwargs['api_key']
        
        if 'username' in kwargs:
            self.username = kwargs['username']
        
        if 'password' in kwargs:
            self.password = kwargs['password']
        
        if 'auth_method' in kwargs:
            self.auth_method = kwargs['auth_method']
            self._validate_config()
        
        logger.info("Authentication credentials updated")
    
    def clear_session(self):
        """Clear session authentication data"""
        self.session_token = None
        self.session_expires = None
        logger.info("Session authentication data cleared")
