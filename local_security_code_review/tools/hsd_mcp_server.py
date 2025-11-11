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
    # These would be the real Intel internal modules if this was running inside Intel
    pass
except ImportError:
    # Running in external environment
    pass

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
        """Register HSD raw data tool - SIMPLIFIED VERSION"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            """List available HSD tools - Only raw data fetching"""
            return [
                Tool(
                    name="get_hsd_raw_data",
                    description="Get complete raw data dump of a specific HSD (Hardware Silicon Debug) from Intel HSDES API",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "hsd_id": {
                                "type": "string",
                                "description": "HSD identifier (e.g., 14020946377)"
                            }
                        },
                        "required": ["hsd_id"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            """Handle tool calls - SIMPLIFIED VERSION"""
            try:
                # Debug logging for arguments
                logger.info(f"🔧 HSD Tool '{name}' called with arguments: {arguments}")
                
                if name == "get_hsd_raw_data":
                    return await self.get_hsd_raw_data(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                logger.error(f"Error in tool {name}: {str(e)}")
                raise  # Re-raise the exception instead of returning error text
    
    async def initialize_clients(self):
        """Initialize HSDes client and related components"""
        print("🔧 Initializing HSDES clients...")
        
        # Force initialization of real HSDES client
        try:
            print("🚀 Creating real HSDES client...")
            
            # Create simplified HSDES client directly
            self.hsdes_client = self._create_simple_hsdes_client()
                
            await self.hsdes_client.initialize()
            print("✅ HSDES client initialized successfully")
            
            logger.info("HSD MCP Server initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize HSD clients: {e}")
            print(f"❌ Failed to initialize HSDES client: {e}")
            # Don't continue in mock mode - fail if we can't get real data
            raise e
    
    def _create_simple_hsdes_client(self):
        """Create a simplified HSDES client when full tools aren't available"""
        import aiohttp
        import base64
        
        class SimpleHSDESClient:
            def __init__(self, config, auth_manager=None):
                self.config = config
                self.base_url = config.get('base_url', 'https://hsdes-api.intel.com')
                self.token = config.get('hsd_token')
                self.username = config.get('hsd_user')
                self.session = None
                
                # Setup authentication headers
                if self.token and self.username:
                    # Basic auth with username:token
                    auth_string = f"{self.username}:{self.token}"
                    auth_bytes = auth_string.encode('ascii')
                    auth_b64 = base64.b64encode(auth_bytes).decode('ascii')
                    
                    self.headers = {
                        'Authorization': f'Basic {auth_b64}',
                        'Content-Type': 'application/json',
                        'Accept': 'application/json',
                        'User-Agent': 'Intel-Security-Agents/1.0'
                    }
                else:
                    raise ValueError("Missing HSD_TOKEN or HSD_USER in configuration")
            
            async def initialize(self):
                """Initialize the session"""
                connector = aiohttp.TCPConnector(ssl=False)  # Intel requirement
                self.session = aiohttp.ClientSession(
                    headers=self.headers,
                    connector=connector,
                    timeout=aiohttp.ClientTimeout(total=30)
                )
                print("✅ Simple HSDES client session initialized")
            
            async def get_bug(self, bug_id: str):
                """Get bug data from HSDES API"""
                if not self.session:
                    await self.initialize()
                
                # Use correct Intel HSDES API endpoint
                url = f"{self.base_url}/rest/auth/article/{bug_id}"
                
                try:
                    async with self.session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            return self._format_bug_data(data, bug_id)
                        elif response.status == 404:
                            raise ValueError(f"Bug {bug_id} not found")
                        elif response.status == 503:
                            raise ConnectionError("Service temporarily unavailable")
                        else:
                            error_text = await response.text()
                            raise ConnectionError(f"API Error {response.status}: {error_text}")
                            
                except Exception as e:
                    raise
            
            async def search_bugs(self, params):
                """Search for bugs in HSDES"""
                if not self.session:
                    await self.initialize()
                
                # Use correct Intel HSDES API endpoint for search
                # Note: This requires valid query IDs from Intel system
                url = f"{self.base_url}/rest/auth/query/execution/12345"  # Placeholder query ID
                
                try:
                    async with self.session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            return {'results': data.get('results', [])}
                        else:
                            return {
                                'results': [],
                                'error': f'Search failed with status {response.status}',
                                'note': 'Real HSDES search requires valid query IDs from Intel system'
                            }
                except Exception as e:
                    return {
                        'results': [],
                        'error': f'Search exception: {str(e)}',
                        'note': 'Could not connect to Intel HSDES search API'
                    }
            
            def _format_bug_data(self, raw_data, bug_id):
                """Format raw HSDES data - preserve all raw data"""
                return {
                    'id': bug_id,
                    'title': raw_data.get('title', f'HSD {bug_id}'),
                    'description': raw_data.get('description', 'Real data from Intel HSDES'),
                    'status': raw_data.get('status', 'Unknown'),
                    'priority': raw_data.get('priority', 'Unknown'),
                    'severity': raw_data.get('severity', 'Unknown'),
                    'component': raw_data.get('component', 'Unknown'),
                    'assignee': raw_data.get('assignee', 'Unknown'),
                    'reporter': raw_data.get('reporter', 'Unknown'),
                    'created_date': raw_data.get('created_date', ''),
                    'modified_date': raw_data.get('modified_date', ''),
                    'tags': raw_data.get('tags', []),
                    'labels': raw_data.get('labels', []),
                    'raw_data': raw_data,  # Include complete raw data from Intel HSDES
                    'comments': raw_data.get('comments', []),
                    'attachments': raw_data.get('attachments', []),
                    'comment_count': raw_data.get('comment_count', 0),
                    'attachment_count': raw_data.get('attachment_count', 0),
                    'family': raw_data.get('family', 'Unknown')
                }
            

            
            async def cleanup(self):
                """Cleanup session"""
                if self.session:
                    await self.session.close()
        
        return SimpleHSDESClient(self.config)
    
    # =============================================================================
    # MAIN API FUNCTION - Get HSD Raw Data
    # =============================================================================
    
    async def get_hsd_raw_data(self, hsd_id: str) -> list[types.TextContent]:
        """Get complete raw data dump of an HSD - EXACTLY like the test output"""
        try:
            # Get HSD data - ONLY REAL DATA from Intel HSDES API
            if self.hsdes_client:
                hsd_data = await self.hsdes_client.get_bug(hsd_id)
            else:
                return [types.TextContent(type="text", text="❌ No HSDES Client Available: Cannot retrieve bug data without real Intel HSDES connection")]
            
            # Build the complete data dump exactly like the test output
            data_dump = "================================================================================\n"
            data_dump += f"HSD {hsd_id} - COMPLETE DATA DUMP\n"
            data_dump += "================================================================================\n\n"
            
            # ID
            data_dump += "ID:\n---\n"
            data_dump += f"{hsd_data.get('id', hsd_id)}\n\n"
            
            # TITLE
            data_dump += "TITLE:\n------\n"
            data_dump += f"{hsd_data.get('title', 'N/A')}\n\n"
            
            # DESCRIPTION
            data_dump += "DESCRIPTION:\n------------\n"
            data_dump += f"{hsd_data.get('description', 'None')}\n\n"
            
            # STATUS
            data_dump += "STATUS:\n-------\n"
            data_dump += f"{hsd_data.get('status', 'Unknown')}\n\n"
            
            # PRIORITY
            data_dump += "PRIORITY:\n---------\n"
            data_dump += f"{hsd_data.get('priority', 'None')}\n\n"
            
            # SEVERITY
            data_dump += "SEVERITY:\n---------\n"
            data_dump += f"{hsd_data.get('severity', 'Unknown')}\n\n"
            
            # COMPONENT
            data_dump += "COMPONENT:\n----------\n"
            data_dump += f"{hsd_data.get('component', 'None')}\n\n"
            
            # ASSIGNEE
            data_dump += "ASSIGNEE:\n---------\n"
            data_dump += f"{hsd_data.get('assignee', '')}\n\n"
            
            # REPORTER
            data_dump += "REPORTER:\n---------\n"
            data_dump += f"{hsd_data.get('reporter', 'Unknown')}\n\n"
            
            # CREATED_DATE
            data_dump += "CREATED_DATE:\n-------------\n"
            data_dump += f"{hsd_data.get('created_date', '')}\n\n"
            
            # MODIFIED_DATE
            data_dump += "MODIFIED_DATE:\n--------------\n"
            data_dump += f"{hsd_data.get('modified_date', '')}\n\n"
            
            # TAGS
            data_dump += "TAGS:\n-----\n"
            tags = hsd_data.get('tags', [])
            data_dump += f"{tags}\n\n"
            
            # LABELS
            data_dump += "LABELS:\n-------\n"
            labels = hsd_data.get('labels', [])
            data_dump += f"{labels}\n\n"
            
            # RAW_DATA - The complete raw JSON data
            data_dump += "RAW_DATA:\n---------\n"
            import json
            raw_data = hsd_data.get('raw_data', {})
            if raw_data:
                data_dump += json.dumps(raw_data, indent=2, sort_keys=False)
            else:
                data_dump += "No raw data available"
            data_dump += "\n\n"
            
            # COMMENTS
            data_dump += "COMMENTS:\n---------\n"
            comments = hsd_data.get('comments', [])
            data_dump += f"{comments}\n\n"
            
            # ATTACHMENTS
            data_dump += "ATTACHMENTS:\n------------\n"
            attachments = hsd_data.get('attachments', [])
            data_dump += f"{attachments}\n\n"
            
            # COMMENT_COUNT
            data_dump += "COMMENT_COUNT:\n--------------\n"
            data_dump += f"{hsd_data.get('comment_count', 0)}\n\n"
            
            # ATTACHMENT_COUNT
            data_dump += "ATTACHMENT_COUNT:\n-----------------\n"
            data_dump += f"{hsd_data.get('attachment_count', 0)}\n\n"
            
            # FAMILY
            data_dump += "FAMILY:\n-------\n"
            data_dump += f"{hsd_data.get('family', 'Unknown')}\n\n"
            
            # End marker
            data_dump += "================================================================================\n"
            data_dump += "DATA DUMP COMPLETE\n"
            data_dump += "================================================================================\n"
            
            return [types.TextContent(type="text", text=data_dump)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error retrieving HSD raw data: {str(e)}")]
    
    # =============================================================================
    # COMMENTED OUT FUNCTIONS - All other APIs removed to keep only raw data
    # =============================================================================
    
    """
    REMOVED FUNCTIONS - Put in comments as requested:
    
    async def get_hsd_summary(self, hsd_id: str, include_security_analysis: bool = True, 
                             include_metadata: bool = True) -> list[types.TextContent]:
        # This function provided formatted summary - REMOVED
        pass
    
    async def search_hsds(self, query: str, status: Optional[str] = None, 
                         priority: Optional[str] = None, severity: Optional[str] = None,
                         component: Optional[str] = None, days_back: int = 30, 
                         limit: int = 20) -> list[types.TextContent]:
        # This function searched for HSDs - REMOVED  
        pass
    
    async def generate_hsd_report(self, hsd_ids: List[str], report_type: str = "security_summary",
                                 format: str = "markdown") -> list[types.TextContent]:
        # This function generated reports for multiple HSDs - REMOVED
        pass
    
    async def get_hsd_direct_link(self, hsd_id: str) -> list[types.TextContent]:
        # This function generated direct links - REMOVED
        pass
    
    async def get_related_hsds(self, hsd_id: str, similarity_threshold: float = 0.7) -> list[types.TextContent]:
        # This function found related HSDs - REMOVED
        pass
    """
    
    # =============================================================================
    # HELPER METHODS (Simple implementations for raw data function)
    # =============================================================================
    
    async def _enrich_metadata(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Simple metadata enrichment for raw data function"""
        return {
            'enhanced_severity': str(hsd_data.get('severity', 'Unknown')).upper(),
            'related_cves': [],
            'similarity_score': 0.0,
            'component_risk_profile': 'Unknown'
        }

    async def _generate_action_items(self, hsd_data: Dict[str, Any], 
                                   security_analysis: Optional[Dict[str, Any]] = None) -> List[str]:
        """Simple action items for raw data function"""
        actions = []
        if hsd_data.get('priority') == 'P1':
            actions.append("🔴 P1 Priority: Escalate immediately")
        if hsd_data.get('status') == 'Open':
            actions.append("📋 Open Status: Needs attention")
        return actions

    def _calculate_similarity(self, hsd1: Dict[str, Any], hsd2: Dict[str, Any]) -> float:
        """Simple similarity calculation"""
        return 0.0
    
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
