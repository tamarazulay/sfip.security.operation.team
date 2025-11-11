#!/usr/bin/env python3
"""
TFS MCP Server Tool - AUTHENTIC INTEL DATA ONLY
Integrates Team Foundation Server (TFS) as an MCP tool for AI agents
Only works with genuine Intel TFS connections - No synthetic data
"""

import asyncio
import json
import os
import sys
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import logging
import base64
import httpx

# Load environment variables from .env file
def load_env_file():
    """Load environment variables from .env file"""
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

from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
    LoggingLevel
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AuthenticTFSMCPServer:
    """TFS MCP Server - Authentic Intel Data Only"""
    
    def __init__(self):
        """Initialize with real TFS connection only"""
        self.server = Server("tfs-authentic-data")
        self.tfs_url = os.environ.get('TFS_URL', 'https://tfs-alm.intel.com:8088/tfs/SOC_FW/')
        self.tfs_project = os.environ.get('TFS_PROJECT', 'CSE')
        self.tfs_username = os.environ.get('TFS_USERNAME', '')
        self.tfs_pat = os.environ.get('TFS_PAT', '')
        
        # Validate credentials
        if not self.tfs_pat or not self.tfs_username:
            raise ValueError("❌ AUTHENTIC DATA ONLY: TFS_PAT and TFS_USERNAME required in .env file")
        
        # Setup authentication
        auth_string = f"{self.tfs_username}:{self.tfs_pat}"
        auth_bytes = auth_string.encode('ascii')
        self.auth_header = base64.b64encode(auth_bytes).decode('ascii')
        
        # HTTP client for real TFS API calls
        self.http_client = httpx.AsyncClient(
            timeout=30.0,
            verify=False,  # Intel corporate certs
            headers={
                'Authorization': f'Basic {self.auth_header}',
                'Content-Type': 'application/json',
                'Accept': 'application/json'
            }
        )
        
        logger.info(f"✅ TFS Authentic Data Server initialized")
        logger.info(f"📡 TFS URL: {self.tfs_url}")
        logger.info(f"👤 Username: {self.tfs_username}")
        logger.info(f"🔐 Authentication: Configured")
        
        # Setup handlers
        self.setup_handlers()
    
    def setup_handlers(self):
        """Setup MCP handlers for authentic TFS operations only"""
        
        @self.server.list_tools()
        async def list_tools() -> List[Tool]:
            """List available TFS tools - Authentic Data Only"""
            return [
                Tool(
                    name="get_tfs_workitem_authentic",
                    description="Get authentic work item details from Intel TFS",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "workitem_id": {
                                "type": "string",
                                "description": "Work item ID to retrieve from real TFS"
                            }
                        },
                        "required": ["workitem_id"]
                    }
                ),
                Tool(
                    name="get_tfs_workitem_history_authentic", 
                    description="Get authentic work item history from Intel TFS",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "workitem_id": {
                                "type": "string", 
                                "description": "Work item ID to get real history for"
                            }
                        },
                        "required": ["workitem_id"]
                    }
                ),
                Tool(
                    name="verify_tfs_connection_authentic",
                    description="Verify authentic TFS connection and get server info",
                    inputSchema={
                        "type": "object",
                        "properties": {},
                        "required": []
                    }
                ),
                Tool(
                    name="get_authentic_tfs_project_info",
                    description="Get authentic TFS project information from Intel servers",
                    inputSchema={
                        "type": "object", 
                        "properties": {
                            "project_name": {
                                "type": "string",
                                "description": "TFS project name (default: CSE)",
                                "default": "CSE"
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="search_authentic_tfs_workitems",
                    description="Search authentic work items in Intel TFS using WIQL queries",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "WIQL query to search real work items"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Maximum number of results",
                                "default": 50
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="batch_get_workitems_git_info",
                    description="Batch fetch git PR and commit information for multiple work items from Intel TFS",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "workitem_ids": {
                                "type": "array",
                                "items": {
                                    "type": "string"
                                },
                                "description": "List of work item IDs to fetch git information for"
                            },
                            "format": {
                                "type": "string",
                                "enum": ["text", "json"],
                                "description": "Output format: 'text' for human-readable or 'json' for structured data",
                                "default": "text"
                            }
                        },
                        "required": ["workitem_ids"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def call_tool(name: str, arguments: Dict[str, Any]) -> List[types.TextContent]:
            """Handle tool calls - Authentic Data Only"""
            
            if name == "verify_tfs_connection_authentic":
                return await self._verify_authentic_tfs_connection()
            
            elif name == "get_tfs_workitem_authentic":
                workitem_id = arguments.get("workitem_id")
                if not workitem_id:
                    return [types.TextContent(type="text", text="❌ AUTHENTIC DATA ERROR: workitem_id required")]
                return await self._get_authentic_workitem(workitem_id)
            
            elif name == "get_tfs_workitem_history_authentic":
                workitem_id = arguments.get("workitem_id")
                if not workitem_id:
                    return [types.TextContent(type="text", text="❌ AUTHENTIC DATA ERROR: workitem_id required")]
                return await self._get_authentic_workitem_history(workitem_id)
            
            elif name == "get_authentic_tfs_project_info":
                project_name = arguments.get("project_name", self.tfs_project)
                return await self._get_authentic_project_info(project_name)
            
            elif name == "search_authentic_tfs_workitems":
                query = arguments.get("query")
                limit = arguments.get("limit", 50)
                if not query:
                    return [types.TextContent(type="text", text="❌ AUTHENTIC DATA ERROR: query required")]
                return await self._search_authentic_workitems(query, limit)
            
            elif name == "batch_get_workitems_git_info":
                workitem_ids = arguments.get("workitem_ids")
                output_format = arguments.get("format", "text")
                if not workitem_ids or not isinstance(workitem_ids, list):
                    return [types.TextContent(type="text", text="❌ AUTHENTIC DATA ERROR: workitem_ids (array) required")]
                return await self._batch_get_workitems_git_info(workitem_ids, output_format)
            
            else:
                return [types.TextContent(type="text", text=f"❌ AUTHENTIC DATA ERROR: Unknown tool '{name}'")]
    
    async def _verify_authentic_tfs_connection(self) -> List[types.TextContent]:
        """Verify authentic TFS connection"""
        try:
            # Test real TFS API connection
            test_url = f"{self.tfs_url}_apis/projects"
            
            logger.info(f"🔍 Testing authentic TFS connection: {test_url}")
            
            response = await self.http_client.get(test_url)
            
            if response.status_code == 200:
                data = response.json()
                projects = data.get('value', [])
                
                result = f"""✅ AUTHENTIC TFS CONNECTION VERIFIED
                
**Connection Details:**
- 🌐 TFS Server: {self.tfs_url}
- 👤 Username: {self.tfs_username}
- 🔐 Authentication: ✅ Valid PAT Token
- 📊 Status Code: {response.status_code}
- 📋 Projects Found: {len(projects)}

**Available Projects:**
"""
                for project in projects[:10]:  # Show first 10 projects
                    result += f"- {project.get('name', 'Unknown')} (ID: {project.get('id', 'N/A')})\n"
                
                if len(projects) > 10:
                    result += f"- ... and {len(projects) - 10} more projects\n"
                
                result += f"\n🎯 **100% AUTHENTIC INTEL TFS CONNECTION**"
                
                return [types.TextContent(type="text", text=result)]
            
            else:
                error_msg = f"""❌ AUTHENTIC TFS CONNECTION FAILED
                
**Error Details:**
- Status Code: {response.status_code}
- URL: {test_url}
- Response: {response.text[:500]}

**Troubleshooting:**
1. Verify TFS_PAT token is valid
2. Check TFS_URL is correct
3. Ensure Intel VPN connection
4. Validate TFS_USERNAME

🚫 AUTHENTIC DATA ONLY - REAL CONNECTION REQUIRED"""
                
                return [types.TextContent(type="text", text=error_msg)]
                
        except Exception as e:
            error_msg = f"""💥 AUTHENTIC TFS CONNECTION ERROR
            
**Exception:** {str(e)}
**Type:** {type(e).__name__}

🚫 AUTHENTIC DATA ONLY - FIX REAL CONNECTION REQUIRED"""
            
            return [types.TextContent(type="text", text=error_msg)]
    
    async def _get_authentic_workitem(self, workitem_id: str) -> List[types.TextContent]:
        """Get authentic work item from Intel TFS"""
        try:
            # Real TFS REST API call
            url = f"{self.tfs_url}{self.tfs_project}/_apis/wit/workitems/{workitem_id}"
            
            logger.info(f"🔍 Fetching authentic work item: {url}")
            
            response = await self.http_client.get(url)
            
            if response.status_code == 200:
                workitem = response.json()
                fields = workitem.get('fields', {})
                
                result = f"""✅ AUTHENTIC WORK ITEM FROM INTEL TFS
                
**Work Item ID:** {workitem_id}
**URL:** {url}

**Authentic Field Data:**
- **Title:** {fields.get('System.Title', 'N/A')}
- **State:** {fields.get('System.State', 'N/A')}
- **Assigned To:** {fields.get('System.AssignedTo', {}).get('displayName', 'Unassigned')}
- **Work Item Type:** {fields.get('System.WorkItemType', 'N/A')}
- **Area Path:** {fields.get('System.AreaPath', 'N/A')}
- **Iteration:** {fields.get('System.IterationPath', 'N/A')}
- **Created Date:** {fields.get('System.CreatedDate', 'N/A')}
- **Changed Date:** {fields.get('System.ChangedDate', 'N/A')}
- **Created By:** {fields.get('System.CreatedBy', {}).get('displayName', 'N/A')}

**Git & Pull Request Information:**
- **Git Merge Commit ID:** {fields.get('Intel.SCM.GitMergeCommitId', 'N/A')}
- **Git Baseline Commit ID:** {fields.get('Intel.SCM.GitBaselineCommitId', 'N/A')}
- **Git Pull Request Number:** {fields.get('Intel.SCM.GitPullRequestNumber', 'N/A')}
- **Git Pull Request URL:** {fields.get('Intel.SCM.GitPullRequestURL', 'N/A')}
- **Git Pull Request Title:** {fields.get('Intel.SCM.GitPullRequestTitle', 'N/A')}
- **Git Project:** {fields.get('Intel.SCM.GitProject', 'N/A')}
- **Git Source Branch:** {fields.get('Intel.SCM.GitSourceBranch', 'N/A')}
- **Git Target Branch:** {fields.get('Intel.SCM.GitTargetBranch', 'N/A')}

**CI/CD Information:**
- **CI Job State:** {fields.get('Intel.CI.JobState', 'N/A')}
- **CI Job URL:** {fields.get('Intel.CI.JobURL', 'N/A')}
- **Code Classification:** {fields.get('Intel.CI.CodeClassification', 'N/A')}
- **Classification ID:** {fields.get('Intel.SCM.ClassificationID', 'N/A')}
- **Functional Code Reviewer:** {fields.get('Intel.CI.FunctionalCodeReviewer', 'N/A')}
- **Security Code Reviewer:** {fields.get('Intel.CI.SecurityCodeReviewer', 'N/A')}

**Description:**
{fields.get('System.Description', 'No description available')}

🎯 **100% AUTHENTIC INTEL TFS DATA**"""
                
                return [types.TextContent(type="text", text=result)]
            
            elif response.status_code == 404:
                error_msg = f"""❌ AUTHENTIC WORK ITEM NOT FOUND
                
**Work Item ID:** {workitem_id}
**URL:** {url}
**Status:** 404 - Not Found

This work item does not exist in Intel TFS or you don't have permission to view it.

🚫 AUTHENTIC DATA PROVIDED - ONLY REAL TFS DATA"""
                
                return [types.TextContent(type="text", text=error_msg)]
            
            else:
                error_msg = f"""❌ AUTHENTIC TFS API ERROR
                
**Work Item ID:** {workitem_id}
**Status Code:** {response.status_code}
**Response:** {response.text[:500]}

🚫 AUTHENTIC DATA ONLY - REAL TFS CONNECTION REQUIRED"""
                
                return [types.TextContent(type="text", text=error_msg)]
                
        except Exception as e:
            error_msg = f"""💥 AUTHENTIC TFS WORKITEM ERROR
            
**Work Item ID:** {workitem_id}
**Exception:** {str(e)}
**Type:** {type(e).__name__}

🚫 AUTHENTIC DATA ONLY - FIX REAL CONNECTION"""
            
            return [types.TextContent(type="text", text=error_msg)]
    
    async def _get_authentic_workitem_history(self, workitem_id: str) -> List[types.TextContent]:
        """Get authentic work item history from Intel TFS"""
        try:
            # Real TFS REST API call for history/updates
            url = f"{self.tfs_url}{self.tfs_project}/_apis/wit/workitems/{workitem_id}/updates"
            
            logger.info(f"🔍 Fetching authentic work item history: {url}")
            
            response = await self.http_client.get(url)
            
            if response.status_code == 200:
                updates = response.json()
                history_entries = updates.get('value', [])
                
                result = f"""✅ AUTHENTIC WORK ITEM HISTORY FROM INTEL TFS
                
**Work Item ID:** {workitem_id}
**History Entries:** {len(history_entries)}
**URL:** {url}

**Authentic History Data:**
"""
                
                for i, entry in enumerate(history_entries[:10]):  # Show last 10 updates
                    revised_date = entry.get('fields', {}).get('System.ChangedDate', {}).get('newValue', 'N/A')
                    changed_by = entry.get('fields', {}).get('System.ChangedBy', {}).get('newValue', {})
                    if isinstance(changed_by, dict):
                        changed_by = changed_by.get('displayName', 'N/A')
                    
                    result += f"\n**Update #{i+1}:**\n"
                    result += f"- **Date:** {revised_date}\n"
                    result += f"- **Changed By:** {changed_by}\n"
                    
                    # Show field changes
                    fields = entry.get('fields', {})
                    for field_name, field_data in fields.items():
                        if 'oldValue' in field_data and 'newValue' in field_data:
                            old_val = field_data.get('oldValue', 'N/A')
                            new_val = field_data.get('newValue', 'N/A')
                            result += f"- **{field_name}:** {old_val} → {new_val}\n"
                
                if len(history_entries) > 10:
                    result += f"\n... and {len(history_entries) - 10} more history entries\n"
                
                result += f"\n🎯 **100% AUTHENTIC INTEL TFS HISTORY**"
                
                return [types.TextContent(type="text", text=result)]
            
            elif response.status_code == 404:
                error_msg = f"""❌ AUTHENTIC WORK ITEM HISTORY NOT FOUND
                
**Work Item ID:** {workitem_id}
**Status:** 404 - Not Found

This work item does not exist or you don't have permission to view its history.

🚫 AUTHENTIC DATA PROVIDED - ONLY REAL TFS DATA"""
                
                return [types.TextContent(type="text", text=error_msg)]
            
            else:
                error_msg = f"""❌ AUTHENTIC TFS HISTORY API ERROR
                
**Work Item ID:** {workitem_id}
**Status Code:** {response.status_code}
**Response:** {response.text[:500]}

🚫 AUTHENTIC DATA ONLY - REAL TFS CONNECTION REQUIRED"""
                
                return [types.TextContent(type="text", text=error_msg)]
                
        except Exception as e:
            error_msg = f"""💥 AUTHENTIC TFS HISTORY ERROR
            
**Work Item ID:** {workitem_id}
**Exception:** {str(e)}
**Type:** {type(e).__name__}

🚫 AUTHENTIC DATA ONLY - FIX REAL CONNECTION"""
            
            return [types.TextContent(type="text", text=error_msg)]
    
    async def _get_authentic_project_info(self, project_name: str) -> List[types.TextContent]:
        """Get authentic TFS project information"""
        try:
            # Real TFS REST API call for project info
            url = f"{self.tfs_url}_apis/projects/{project_name}"
            
            logger.info(f"🔍 Fetching authentic project info: {url}")
            
            response = await self.http_client.get(url)
            
            if response.status_code == 200:
                project = response.json()
                
                result = f"""✅ AUTHENTIC TFS PROJECT INFO FROM INTEL
                
**Project Name:** {project.get('name', 'N/A')}
**Project ID:** {project.get('id', 'N/A')}
**Description:** {project.get('description', 'No description')}
**State:** {project.get('state', 'N/A')}
**URL:** {project.get('url', 'N/A')}
**Visibility:** {project.get('visibility', 'N/A')}

**Capabilities:**
"""
                
                capabilities = project.get('capabilities', {})
                for cap_name, cap_data in capabilities.items():
                    result += f"- **{cap_name}:** {cap_data}\n"
                
                result += f"\n🎯 **100% AUTHENTIC INTEL TFS PROJECT DATA**"
                
                return [types.TextContent(type="text", text=result)]
            
            else:
                error_msg = f"""❌ AUTHENTIC TFS PROJECT ERROR
                
**Project:** {project_name}
**Status Code:** {response.status_code}
**Response:** {response.text[:500]}

🚫 AUTHENTIC DATA ONLY - REAL TFS CONNECTION REQUIRED"""
                
                return [types.TextContent(type="text", text=error_msg)]
                
        except Exception as e:
            error_msg = f"""💥 AUTHENTIC TFS PROJECT ERROR
            
**Project:** {project_name}
**Exception:** {str(e)}
**Type:** {type(e).__name__}

🚫 AUTHENTIC DATA ONLY - FIX REAL CONNECTION"""
            
            return [types.TextContent(type="text", text=error_msg)]
    
    async def _search_authentic_workitems(self, query: str, limit: int) -> List[types.TextContent]:
        """Search authentic work items using WIQL"""
        try:
            # Real TFS WIQL API call with API version
            url = f"{self.tfs_url}{self.tfs_project}/_apis/wit/wiql?api-version=5.1"
            
            # Build WIQL query
            wiql_query = {
                "query": query
            }
            
            logger.info(f"🔍 Searching authentic work items: {url}")
            logger.info(f"📝 WIQL Query: {query}")
            
            response = await self.http_client.post(url, json=wiql_query)
            
            if response.status_code == 200:
                results = response.json()
                workitems = results.get('workItems', [])
                
                result = f"""✅ AUTHENTIC WORK ITEM SEARCH FROM INTEL TFS
                
**WIQL Query:** {query}
**Results Found:** {len(workitems)}
**Limit Applied:** {limit}

**Authentic Search Results:**
"""
                
                for i, item in enumerate(workitems[:limit]):
                    workitem_id = item.get('id', 'N/A')
                    workitem_url = item.get('url', 'N/A')
                    result += f"\n**Result #{i+1}:**\n"
                    result += f"- **ID:** {workitem_id}\n"
                    result += f"- **URL:** {workitem_url}\n"
                
                if len(workitems) > limit:
                    result += f"\n... and {len(workitems) - limit} more results (use higher limit to see more)\n"
                
                result += f"\n🎯 **100% AUTHENTIC INTEL TFS SEARCH RESULTS**"
                
                return [types.TextContent(type="text", text=result)]
            
            else:
                error_msg = f"""❌ AUTHENTIC TFS SEARCH ERROR
                
**Query:** {query}
**Status Code:** {response.status_code}
**Response:** {response.text[:500]}

🚫 AUTHENTIC DATA ONLY - REAL TFS CONNECTION REQUIRED"""
                
                return [types.TextContent(type="text", text=error_msg)]
                
        except Exception as e:
            error_msg = f"""💥 AUTHENTIC TFS SEARCH ERROR
            
**Query:** {query}
**Exception:** {str(e)}
**Type:** {type(e).__name__}

🚫 AUTHENTIC DATA ONLY - FIX REAL CONNECTION"""
            
            return [types.TextContent(type="text", text=error_msg)]
    
    async def _batch_get_workitems_git_info(self, workitem_ids: List[str], output_format: str = "text") -> List[types.TextContent]:
        """Batch fetch git PR and commit information for multiple work items"""
        try:
            logger.info(f"🔍 Batch fetching git info for {len(workitem_ids)} work items")
            
            results = []
            errors = []
            
            # Fetch each work item
            for workitem_id in workitem_ids:
                try:
                    url = f"{self.tfs_url}{self.tfs_project}/_apis/wit/workitems/{workitem_id}?api-version=5.1"
                    logger.info(f"📥 Fetching work item {workitem_id}")
                    
                    response = await self.http_client.get(url)
                    
                    if response.status_code == 200:
                        workitem = response.json()
                        fields = workitem.get('fields', {})
                        
                        # Extract git information
                        git_info = {
                            'workitem_id': workitem_id,
                            'title': fields.get('System.Title', 'N/A'),
                            'state': fields.get('System.State', 'N/A'),
                            'assigned_to': fields.get('System.AssignedTo', {}).get('displayName', 'Unassigned'),
                            'git_merge_commit_id': fields.get('Intel.SCM.GitMergeCommitId', 'N/A'),
                            'git_baseline_commit_id': fields.get('Intel.SCM.GitBaselineCommitId', 'N/A'),
                            'git_pr_number': fields.get('Intel.SCM.GitPullRequestNumber', 'N/A'),
                            'git_pr_url': fields.get('Intel.SCM.GitPullRequestURL', 'N/A'),
                            'git_pr_title': fields.get('Intel.SCM.GitPullRequestTitle', 'N/A'),
                            'git_project': fields.get('Intel.SCM.GitProject', 'N/A'),
                            'git_source_branch': fields.get('Intel.SCM.GitSourceBranch', 'N/A'),
                            'git_target_branch': fields.get('Intel.SCM.GitTargetBranch', 'N/A'),
                            'ci_job_state': fields.get('Intel.CI.JobState', 'N/A'),
                            'ci_job_url': fields.get('Intel.CI.JobURL', 'N/A')
                        }
                        
                        results.append(git_info)
                        logger.info(f"✅ Successfully fetched work item {workitem_id}")
                        
                    elif response.status_code == 404:
                        errors.append(f"Work item {workitem_id} not found (404)")
                        logger.warning(f"⚠️ Work item {workitem_id} not found")
                    else:
                        errors.append(f"Work item {workitem_id} failed with status {response.status_code}")
                        logger.error(f"❌ Work item {workitem_id} failed: {response.status_code}")
                        
                except Exception as e:
                    errors.append(f"Work item {workitem_id} exception: {str(e)}")
                    logger.error(f"💥 Exception fetching work item {workitem_id}: {str(e)}")
            
            # Format output
            if output_format == "json":
                # JSON format
                output_data = {
                    'success': True,
                    'total_requested': len(workitem_ids),
                    'total_fetched': len(results),
                    'total_errors': len(errors),
                    'work_items': results,
                    'errors': errors
                }
                
                return [types.TextContent(type="text", text=json.dumps(output_data, indent=2))]
            
            else:
                # Human-readable text format
                result = f"""✅ BATCH GIT INFORMATION FROM INTEL TFS

**Summary:**
- 📋 Total Requested: {len(workitem_ids)}
- ✅ Successfully Fetched: {len(results)}
- ❌ Errors: {len(errors)}

**Git Information per Work Item:**
"""
                
                for i, git_info in enumerate(results):
                    result += f"""
**Work Item #{i+1}: {git_info['workitem_id']}**
- **Title:** {git_info['title']}
- **State:** {git_info['state']}
- **Assigned To:** {git_info['assigned_to']}
- **Git Merge Commit ID:** {git_info['git_merge_commit_id']}
- **Git Baseline Commit ID:** {git_info['git_baseline_commit_id']}
- **Git PR Number:** {git_info['git_pr_number']}
- **Git PR URL:** {git_info['git_pr_url']}
- **Git PR Title:** {git_info['git_pr_title']}
- **Git Project:** {git_info['git_project']}
- **Git Source Branch:** {git_info['git_source_branch']}
- **Git Target Branch:** {git_info['git_target_branch']}
- **CI Job State:** {git_info['ci_job_state']}
- **CI Job URL:** {git_info['ci_job_url']}
"""
                
                if errors:
                    result += f"\n**Errors Encountered:**\n"
                    for error in errors:
                        result += f"- ❌ {error}\n"
                
                result += f"\n🎯 **100% AUTHENTIC INTEL TFS DATA**"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            error_msg = f"""💥 BATCH GIT INFO FETCH ERROR
            
**Work Item IDs:** {', '.join(workitem_ids)}
**Exception:** {str(e)}
**Type:** {type(e).__name__}

🚫 AUTHENTIC DATA ONLY - FIX REAL CONNECTION"""
            
            return [types.TextContent(type="text", text=error_msg)]
    
    async def run(self):
        """Run the TFS MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="tfs-authentic-data",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

async def main():
    """Main server entry point - Authentic Data Only"""
    try:
        server_instance = AuthenticTFSMCPServer()
        
        # Run the server
        async with stdio_server() as (read_stream, write_stream):
            await server_instance.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="tfs-authentic-data",
                    server_version="1.0.0",
                    capabilities=server_instance.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )
    except Exception as e:
        logger.error(f"💥 Authentic TFS MCP Server failed: {str(e)}")
        raise

if __name__ == "__main__":
    print("🚀 Starting TFS MCP Server - AUTHENTIC DATA ONLY MODE")
    print("🚫 Synthetic data prohibited - Intel TFS connection required")
    asyncio.run(main())
