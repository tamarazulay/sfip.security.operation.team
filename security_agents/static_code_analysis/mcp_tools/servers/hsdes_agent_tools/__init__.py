#!/usr/bin/env python3
"""
HSDES Agent Tools Package
Intel HSDES integration tools for MCP servers

This package provides comprehensive tools for integrating with Intel's
Hardware Silicon Debug and Security (HSDES) system.
"""

from .hsdes_client import HSDESClient
from .auth_manager import AuthenticationManager
from .bug_extractor import BugDataExtractor
from .metadata_enricher import MetadataEnricher
from .reporting_engine import ReportingEngine, ReportType, ReportFormat
from .error_handler import ErrorHandler, ErrorSeverity, ErrorCategory

__version__ = "1.0.0"
__author__ = "Intel Security Agents Team"
__description__ = "Intel HSDES integration tools for AI agents"

__all__ = [
    "HSDESClient",
    "AuthenticationManager", 
    "BugDataExtractor",
    "MetadataEnricher",
    "ReportingEngine",
    "ReportType",
    "ReportFormat",
    "ErrorHandler",
    "ErrorSeverity",
    "ErrorCategory"
]

# Package-level configuration
DEFAULT_CONFIG = {
    "hsdes_base_url": "https://hsdes-api.intel.com",
    "hsdes_web_url": "https://hsdes.intel.com",
    "hsdes_appstore_url": "https://hsdes.intel.com/appstore/article/#/",
    "timeout": 30,
    "max_retries": 3,
    "rate_limit_delay": 0.5
}

def get_version():
    """Get package version"""
    return __version__

def get_default_config():
    """Get default configuration"""
    return DEFAULT_CONFIG.copy()
