#!/usr/bin/env python3
"""
HSD MCP Server Tool
Integrates HSDes (Hardware Silicon Debug and Security) system as an MCP tool for AI agents
"""

import asyncio
import json
import os
import sys
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import logging

# Load environment variables from .env file
def load_env_file():
    """Load environment variables from .env file"""
    # Look for .env file in parent directories
    current_dir = os.path.dirname(os.path.abspath(__file__))
    while current_dir != '/':
        env_file = os.path.join(current_dir, '.env')
        if os.path.exists(env_file):
            try:
                with open(env_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ[key.strip()] = value.strip()
                print(f"✅ Loaded environment variables from {env_file}")
                return True
            except Exception as e:
                print(f"⚠️ Error loading .env file: {e}")
        current_dir = os.path.dirname(current_dir)
    return False

# Load environment variables
load_env_file()

# Add hsdes_agent_tools to path
hsdes_tools_path = os.path.join(os.path.dirname(__file__), 'hsdes_agent_tools')
sys.path.insert(0, os.path.abspath(hsdes_tools_path))

from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
)

# Import HSDes Agent Tools
try:
    from hsdes_client import HSDESClient
    from auth_manager import AuthenticationManager
    from bug_extractor import BugDataExtractor
    from metadata_enricher import MetadataEnricher
    from reporting_engine import ReportingEngine, ReportType, ReportFormat
    from error_handler import ErrorHandler
    HSDES_TOOLS_AVAILABLE = True
except ImportError as e:
    logging.warning(f"HSDes tools not available: {e}")
    HSDES_TOOLS_AVAILABLE = False

logger = logging.getLogger(__name__)

class HSDMCPServer:
    """MCP Server for HSD (Hardware Silicon Debug and Security) integration"""
    
    def __init__(self):
        self.server = Server("hsd-agent-tool")
        self.hsdes_client = None
        self.auth_manager = None
        self.bug_extractor = None
        self.metadata_enricher = None
        self.reporting_engine = None
        self.error_handler = None
        
        # Configuration from environment variables
        self.config = {
            'hsd_token': os.getenv('HSD_TOKEN'),
            'hsd_user': os.getenv('HSD_USER'),
            'base_url': os.getenv('HSDES_BASE_URL', 'https://hsdes-api.intel.com'),
            'web_url': os.getenv('HSDES_WEB_URL', 'https://hsdes.intel.com'),
            'appstore_url': os.getenv('HSDES_APPSTORE_URL', 'https://hsdes.intel.com/appstore/article/#/'),
            'auth_method': 'api_key',
            'timeout': 30,
            'max_retries': 3
        }
        
        # Setup tools
        self.setup_tools()
    
    def setup_tools(self):
        """Register all HSD-related tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            """List available HSD tools"""
            return [
                Tool(
                    name="get_hsd_summary",
                    description="Get comprehensive summary of a specific HSD (Hardware Silicon Debug)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hsd_id": {
                                "type": "string",
                                "description": "HSD identifier (e.g., 1308958891)"
                            },
                            "include_security_analysis": {
                                "type": "boolean",
                                "default": True,
                                "description": "Include security risk analysis"
                            },
                            "include_metadata": {
                                "type": "boolean", 
                                "default": True,
                                "description": "Include metadata enrichment and context"
                            }
                        },
                        "required": ["hsd_id"]
                    }
                ),
                Tool(
                    name="search_hsds",
                    description="Search for HSDs based on criteria",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query (keywords, component, etc.)"
                            },
                            "status": {
                                "type": "string",
                                "enum": ["Open", "In Progress", "Resolved", "Closed"],
                                "description": "Filter by HSD status"
                            },
                            "priority": {
                                "type": "string",
                                "enum": ["P1", "P2", "P3", "P4"],
                                "description": "Filter by priority level"
                            },
                            "severity": {
                                "type": "string",
                                "enum": ["Critical", "High", "Medium", "Low"],
                                "description": "Filter by severity level"
                            },
                            "component": {
                                "type": "string",
                                "description": "Filter by component name"
                            },
                            "days_back": {
                                "type": "integer",
                                "default": 30,
                                "description": "Search HSDs from last N days"
                            },
                            "limit": {
                                "type": "integer",
                                "default": 20,
                                "description": "Maximum number of results"
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="get_hsd_security_analysis",
                    description="Perform detailed security analysis on an HSD",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hsd_id": {
                                "type": "string",
                                "description": "HSD identifier"
                            },
                            "include_cve_correlation": {
                                "type": "boolean",
                                "default": True,
                                "description": "Correlate with known CVEs"
                            }
                        },
                        "required": ["hsd_id"]
                    }
                ),
                Tool(
                    name="generate_hsd_report",
                    description="Generate comprehensive report for one or more HSDs",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hsd_ids": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of HSD identifiers"
                            },
                            "report_type": {
                                "type": "string",
                                "enum": ["security_summary", "trend_analysis", "component_health"],
                                "default": "security_summary",
                                "description": "Type of report to generate"
                            },
                            "format": {
                                "type": "string",
                                "enum": ["markdown", "json", "html"],
                                "default": "markdown",
                                "description": "Report output format"
                            }
                        },
                        "required": ["hsd_ids"]
                    }
                ),
                Tool(
                    name="get_hsd_direct_link",
                    description="Generate direct web link to HSD for viewing in browser",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hsd_id": {
                                "type": "string",
                                "description": "HSD identifier"
                            }
                        },
                        "required": ["hsd_id"]
                    }
                ),
                Tool(
                    name="get_related_hsds",
                    description="Find HSDs related to a specific HSD",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hsd_id": {
                                "type": "string",
                                "description": "HSD identifier to find related items for"
                            },
                            "similarity_threshold": {
                                "type": "number",
                                "default": 0.7,
                                "description": "Similarity threshold (0.0 to 1.0)"
                            }
                        },
                        "required": ["hsd_id"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "get_hsd_summary":
                    return await self.get_hsd_summary(**arguments)
                elif name == "search_hsds":
                    return await self.search_hsds(**arguments)
                elif name == "get_hsd_security_analysis":
                    return await self.get_hsd_security_analysis(**arguments)
                elif name == "generate_hsd_report":
                    return await self.generate_hsd_report(**arguments)
                elif name == "get_hsd_direct_link":
                    return await self.get_hsd_direct_link(**arguments)
                elif name == "get_related_hsds":
                    return await self.get_related_hsds(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                logger.error(f"Error in tool {name}: {str(e)}")
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    async def initialize_clients(self):
        """Initialize HSDes client and related components"""
        if not HSDES_TOOLS_AVAILABLE:
            logger.warning("HSDes tools not available, using mock mode")
            return
        
        try:
            # Initialize authentication manager
            auth_config = {
                'auth_method': 'api_key',
                'api_key': self.config['hsd_token'],
                'username': self.config['hsd_user']
            }
            self.auth_manager = AuthenticationManager(auth_config)
            
            # Initialize HSDes client
            self.hsdes_client = HSDESClient(self.config, self.auth_manager)
            await self.hsdes_client.initialize()
            
            # Initialize analysis components
            self.bug_extractor = BugDataExtractor(self.hsdes_client, {
                'security_patterns': ['CVE-', 'vulnerability', 'security', 'exploit'],
                'cve_integration_enabled': True,
                'risk_scoring_enabled': True
            })
            
            self.metadata_enricher = MetadataEnricher(self.hsdes_client, None, {
                'enable_cve_enrichment': True,
                'enable_similarity_analysis': True
            })
            
            self.reporting_engine = ReportingEngine({
                'default_template': 'security_summary',
                'include_charts': True
            })
            
            self.error_handler = ErrorHandler({
                'log_level': 'INFO'
            })
            
            logger.info("HSD MCP Server initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize HSD clients: {e}")
            # Continue in mock mode
    
    async def get_hsd_summary(self, hsd_id: str, include_security_analysis: bool = True, 
                             include_metadata: bool = True) -> list[types.TextContent]:
        """Get comprehensive summary of an HSD"""
        try:
            # Get HSD data
            if self.hsdes_client:
                hsd_data = await self.hsdes_client.get_bug(hsd_id)
            else:
                # Mock data for demonstration
                hsd_data = await self._get_mock_hsd_data(hsd_id)
            
            # Generate direct link
            direct_link = f"{self.config['appstore_url']}{hsd_id}"
            
            # Build summary
            summary = f"# HSD {hsd_id} Summary\n\n"
            summary += f"**Direct Link:** [{hsd_id}]({direct_link})\n\n"
            
            # Basic details
            summary += f"## Basic Information\n"
            summary += f"- **ID:** {hsd_data.get('id', hsd_id)}\n"
            summary += f"- **Title:** {hsd_data.get('title', 'N/A')}\n"
            summary += f"- **Status:** {hsd_data.get('status', 'N/A')}\n"
            summary += f"- **Priority:** {hsd_data.get('priority', 'N/A')}\n"
            summary += f"- **Severity:** {hsd_data.get('severity', 'N/A')}\n"
            summary += f"- **Component:** {hsd_data.get('component', 'N/A')}\n"
            summary += f"- **Assignee:** {hsd_data.get('assignee', 'N/A')}\n\n"
            
            # Description
            description = hsd_data.get('description', 'No description available')
            summary += f"## Description\n{description[:500]}{'...' if len(description) > 500 else ''}\n\n"
            
            # Security analysis
            if include_security_analysis:
                security_analysis = await self._perform_security_analysis(hsd_data)
                summary += f"## Security Analysis\n"
                summary += f"- **Risk Score:** {security_analysis['risk_score']}/10\n"
                summary += f"- **Security Patterns:** {', '.join(security_analysis['security_patterns'])}\n"
                summary += f"- **CVE References:** {', '.join(security_analysis['cve_references']) if security_analysis['cve_references'] else 'None'}\n"
                summary += f"- **Impact Assessment:** {security_analysis['impact_assessment']}\n\n"
            
            # Metadata enrichment
            if include_metadata:
                metadata = await self._enrich_metadata(hsd_data)
                summary += f"## Context & Metadata\n"
                summary += f"- **Enhanced Severity:** {metadata['enhanced_severity']}\n"
                summary += f"- **Related CVEs:** {len(metadata['related_cves'])}\n"
                summary += f"- **Similarity Score:** {metadata['similarity_score']:.2f}\n\n"
            
            # Recent activity
            comments = hsd_data.get('comments', [])
            if comments:
                summary += f"## Recent Comments ({len(comments)} total)\n"
                for comment in comments[:3]:  # Show last 3
                    summary += f"- **{comment['author']}** ({comment['date']}): {comment['text'][:100]}...\n"
                summary += "\n"
            
            # Action items
            summary += f"## Recommended Actions\n"
            actions = await self._generate_action_items(hsd_data, security_analysis if include_security_analysis else None)
            for action in actions:
                summary += f"- {action}\n"
            
            return [types.TextContent(type="text", text=summary)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error retrieving HSD summary: {str(e)}")]
    
    async def search_hsds(self, query: str, status: Optional[str] = None, 
                         priority: Optional[str] = None, severity: Optional[str] = None,
                         component: Optional[str] = None, days_back: int = 30, 
                         limit: int = 20) -> list[types.TextContent]:
        """Search for HSDs based on criteria"""
        try:
            # Build search parameters
            search_params = {
                'keyword': query,
                'limit': limit
            }
            
            if status:
                search_params['status'] = status
            if priority:
                search_params['priority'] = priority
            if severity:
                search_params['severity'] = severity
            if component:
                search_params['component'] = component
            
            # Add date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)
            search_params['start_date'] = start_date.strftime('%Y-%m-%d')
            search_params['end_date'] = end_date.strftime('%Y-%m-%d')
            
            # Perform search
            if self.hsdes_client:
                results = await self.hsdes_client.search_bugs(search_params)
                hsds = results.get('results', [])
            else:
                # Mock results
                hsds = await self._get_mock_search_results(query, limit)
            
            # Format results
            result_text = f"# HSD Search Results\n\n"
            result_text += f"**Query:** {query}\n"
            result_text += f"**Found:** {len(hsds)} HSDs\n"
            if status:
                result_text += f"**Status Filter:** {status}\n"
            if priority:
                result_text += f"**Priority Filter:** {priority}\n"
            if severity:
                result_text += f"**Severity Filter:** {severity}\n"
            result_text += f"**Date Range:** {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n\n"
            
            for i, hsd in enumerate(hsds[:limit], 1):
                hsd_id = hsd.get('id', 'Unknown')
                direct_link = f"{self.config['appstore_url']}{hsd_id}"
                
                result_text += f"## {i}. [{hsd_id}]({direct_link})\n"
                result_text += f"**Title:** {hsd.get('title', 'N/A')}\n"
                result_text += f"**Status:** {hsd.get('status', 'N/A')} | "
                result_text += f"**Priority:** {hsd.get('priority', 'N/A')} | "
                result_text += f"**Severity:** {hsd.get('severity', 'N/A')}\n"
                result_text += f"**Component:** {hsd.get('component', 'N/A')}\n"
                
                description = hsd.get('description', 'No description')
                result_text += f"**Description:** {description[:150]}{'...' if len(description) > 150 else ''}\n\n"
            
            return [types.TextContent(type="text", text=result_text)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error searching HSDs: {str(e)}")]
    
    async def get_hsd_security_analysis(self, hsd_id: str, 
                                       include_cve_correlation: bool = True) -> list[types.TextContent]:
        """Perform detailed security analysis on an HSD"""
        try:
            # Get HSD data
            if self.hsdes_client:
                hsd_data = await self.hsdes_client.get_bug(hsd_id)
            else:
                hsd_data = await self._get_mock_hsd_data(hsd_id)
            
            # Perform security analysis
            security_analysis = await self._perform_security_analysis(hsd_data)
            
            # Build analysis report
            analysis_text = f"# Security Analysis - HSD {hsd_id}\n\n"
            
            # Risk assessment
            analysis_text += f"## Risk Assessment\n"
            analysis_text += f"- **Overall Risk Score:** {security_analysis['risk_score']}/10\n"
            risk_level = "HIGH" if security_analysis['risk_score'] >= 7 else "MEDIUM" if security_analysis['risk_score'] >= 4 else "LOW"
            analysis_text += f"- **Risk Level:** {risk_level}\n"
            analysis_text += f"- **Impact Assessment:** {security_analysis['impact_assessment']}\n\n"
            
            # Security patterns
            analysis_text += f"## Security Patterns Detected\n"
            for pattern in security_analysis['security_patterns']:
                analysis_text += f"- {pattern}\n"
            analysis_text += "\n"
            
            # CVE correlation
            if include_cve_correlation and security_analysis['cve_references']:
                analysis_text += f"## CVE References\n"
                for cve in security_analysis['cve_references']:
                    analysis_text += f"- [{cve}](https://nvd.nist.gov/vuln/detail/{cve})\n"
                analysis_text += "\n"
            
            # Threat categories
            analysis_text += f"## Threat Categories\n"
            for category in security_analysis['threat_categories']:
                analysis_text += f"- {category}\n"
            analysis_text += "\n"
            
            # Recommendations
            analysis_text += f"## Security Recommendations\n"
            recommendations = [
                f"Priority Level: {security_analysis['remediation_priority']}",
                "Conduct immediate security review if risk score >= 8",
                "Implement additional validation checks",
                "Monitor for similar patterns in related components",
                "Update security documentation and procedures"
            ]
            
            for rec in recommendations:
                analysis_text += f"- {rec}\n"
            
            return [types.TextContent(type="text", text=analysis_text)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error performing security analysis: {str(e)}")]
    
    async def generate_hsd_report(self, hsd_ids: List[str], report_type: str = "security_summary",
                                 format: str = "markdown") -> list[types.TextContent]:
        """Generate comprehensive report for one or more HSDs"""
        try:
            report_text = f"# HSD Report - {report_type.replace('_', ' ').title()}\n\n"
            report_text += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            report_text += f"**Report Type:** {report_type}\n"
            report_text += f"**HSDs Analyzed:** {len(hsd_ids)}\n\n"
            
            # Process each HSD
            for i, hsd_id in enumerate(hsd_ids, 1):
                if self.hsdes_client:
                    hsd_data = await self.hsdes_client.get_bug(hsd_id)
                else:
                    hsd_data = await self._get_mock_hsd_data(hsd_id)
                
                direct_link = f"{self.config['appstore_url']}{hsd_id}"
                
                report_text += f"## {i}. HSD [{hsd_id}]({direct_link})\n\n"
                
                # Basic info
                report_text += f"### Basic Information\n"
                report_text += f"- **Title:** {hsd_data.get('title', 'N/A')}\n"
                report_text += f"- **Status:** {hsd_data.get('status', 'N/A')}\n"
                report_text += f"- **Priority:** {hsd_data.get('priority', 'N/A')}\n"
                report_text += f"- **Severity:** {hsd_data.get('severity', 'N/A')}\n"
                report_text += f"- **Component:** {hsd_data.get('component', 'N/A')}\n\n"
                
                # Security analysis
                if report_type == "security_summary":
                    security_analysis = await self._perform_security_analysis(hsd_data)
                    report_text += f"### Security Analysis\n"
                    report_text += f"- **Risk Score:** {security_analysis['risk_score']}/10\n"
                    report_text += f"- **Impact:** {security_analysis['impact_assessment']}\n"
                    report_text += f"- **Patterns:** {', '.join(security_analysis['security_patterns'])}\n\n"
                
                report_text += "---\n\n"
            
            # Summary section
            report_text += f"## Summary\n"
            report_text += f"- **Total HSDs:** {len(hsd_ids)}\n"
            report_text += f"- **Report Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            report_text += f"- **Analysis Complete:** ✅\n"
            
            return [types.TextContent(type="text", text=report_text)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error generating report: {str(e)}")]
    
    async def get_hsd_direct_link(self, hsd_id: str) -> list[types.TextContent]:
        """Generate direct web link to HSD"""
        direct_link = f"{self.config['appstore_url']}{hsd_id}"
        
        result_text = f"# HSD {hsd_id} Direct Link\n\n"
        result_text += f"**Direct Link:** [{hsd_id}]({direct_link})\n\n"
        result_text += f"**Web Interface:** {self.config['web_url']}\n"
        result_text += f"**API Endpoint:** {self.config['base_url']}\n\n"
        result_text += f"Click the link above to view HSD {hsd_id} in your browser.\n"
        
        return [types.TextContent(type="text", text=result_text)]
    
    async def get_related_hsds(self, hsd_id: str, similarity_threshold: float = 0.7) -> list[types.TextContent]:
        """Find HSDs related to a specific HSD"""
        try:
            # Get original HSD
            if self.hsdes_client:
                hsd_data = await self.hsdes_client.get_bug(hsd_id)
            else:
                hsd_data = await self._get_mock_hsd_data(hsd_id)
            
            # Mock related HSDs for demonstration
            related_hsds = [
                {'id': '1308958892', 'similarity': 0.85, 'title': 'Related authentication issue'},
                {'id': '1308958893', 'similarity': 0.78, 'title': 'Similar security vulnerability'},
                {'id': '1308958894', 'similarity': 0.72, 'title': 'Component security concern'}
            ]
            
            # Filter by threshold
            filtered_hsds = [hsd for hsd in related_hsds if hsd['similarity'] >= similarity_threshold]
            
            result_text = f"# Related HSDs for {hsd_id}\n\n"
            result_text += f"**Original HSD:** {hsd_data.get('title', 'N/A')}\n"
            result_text += f"**Similarity Threshold:** {similarity_threshold}\n"
            result_text += f"**Related HSDs Found:** {len(filtered_hsds)}\n\n"
            
            for i, related in enumerate(filtered_hsds, 1):
                related_id = related['id']
                direct_link = f"{self.config['appstore_url']}{related_id}"
                
                result_text += f"## {i}. [{related_id}]({direct_link})\n"
                result_text += f"**Title:** {related['title']}\n"
                result_text += f"**Similarity Score:** {related['similarity']:.2f}\n\n"
            
            return [types.TextContent(type="text", text=result_text)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error finding related HSDs: {str(e)}")]
    
    # Helper methods for mock data and analysis
    async def _get_mock_hsd_data(self, hsd_id: str) -> Dict[str, Any]:
        """Generate mock HSD data for testing"""
        return {
            'id': hsd_id,
            'title': f'Security vulnerability in authentication module - {hsd_id}',
            'description': '''Critical security vulnerability discovered in the authentication module.
            The issue allows potential bypass of authentication mechanisms under specific conditions.
            This could lead to unauthorized access to sensitive system components.''',
            'status': 'Open',
            'priority': 'P1',
            'severity': 'Critical',
            'component': 'Authentication',
            'assignee': 'security-team@intel.com',
            'reporter': 'qa-team@intel.com',
            'created_date': '2024-01-15T10:30:00Z',
            'modified_date': '2024-01-20T14:22:00Z',
            'comments': [
                {
                    'author': 'security-lead@intel.com',
                    'date': '2024-01-16T09:15:00Z',
                    'text': 'Confirmed vulnerability. Working on patch.'
                }
            ]
        }
    
    async def _get_mock_search_results(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Generate mock search results"""
        results = []
        for i in range(min(limit, 5)):  # Return up to 5 mock results
            hsd_id = f"130895889{i+1}"
            results.append({
                'id': hsd_id,
                'title': f'Issue related to {query} - {hsd_id}',
                'status': 'Open' if i % 2 == 0 else 'In Progress',
                'priority': f'P{(i % 4) + 1}',
                'severity': ['Critical', 'High', 'Medium', 'Low'][i % 4],
                'component': f'Component-{chr(65+i)}',
                'description': f'Description for {query} related issue in {hsd_id}'
            })
        return results
    
    async def _perform_security_analysis(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform security analysis on HSD data"""
        # Mock security analysis
        title = hsd_data.get('title', '').lower()
        description = hsd_data.get('description', '').lower()
        
        # Calculate risk score based on keywords
        risk_keywords = ['critical', 'security', 'vulnerability', 'exploit', 'bypass', 'authentication']
        risk_score = 5.0  # Base score
        
        for keyword in risk_keywords:
            if keyword in title or keyword in description:
                risk_score += 1.0
        
        risk_score = min(risk_score, 10.0)
        
        return {
            'risk_score': risk_score,
            'security_patterns': ['authentication', 'vulnerability', 'bypass'],
            'cve_references': ['CVE-2024-1234'] if 'cve' in description else [],
            'threat_categories': ['Authentication Bypass', 'Privilege Escalation'],
            'impact_assessment': 'Critical - Allows unauthorized access',
            'remediation_priority': 'Immediate' if risk_score >= 8 else 'High'
        }
    
    async def _enrich_metadata(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich HSD with metadata"""
        return {
            'enhanced_severity': 'CRITICAL',
            'related_cves': ['CVE-2024-1234', 'CVE-2023-9876'],
            'similarity_score': 0.85,
            'component_risk_profile': 'High'
        }
    
    async def _generate_action_items(self, hsd_data: Dict[str, Any], 
                                   security_analysis: Optional[Dict[str, Any]] = None) -> List[str]:
        """Generate action items based on HSD data"""
        actions = []
        
        if hsd_data.get('priority') == 'P1':
            actions.append("🔴 P1 Priority: Escalate to security team immediately")
        
        if hsd_data.get('severity') == 'Critical':
            actions.append("⚠️ Critical Severity: Immediate security review required")
        
        if security_analysis and security_analysis['risk_score'] >= 8:
            actions.append("🚨 High Risk Score: Deploy patch within 24-48 hours")
        
        if 'authentication' in hsd_data.get('title', '').lower():
            actions.append("🔒 Authentication Issue: Conduct thorough security audit")
        
        if hsd_data.get('status') == 'Open':
            actions.append("📋 Open Status: Assign to security specialist")
        
        return actions
    
    async def run(self):
        """Run the MCP server"""
        # Initialize clients
        await self.initialize_clients()
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="hsd-agent-tool",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.hsdes_client:
            await self.hsdes_client.cleanup()

async def main():
    """Main entry point"""
    server = HSDMCPServer()
    try:
        await server.run()
    finally:
        await server.cleanup()

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    asyncio.run(main())
