#!/usr/bin/env python3
"""
GitHub MCP Server - Read-Only Implementation
Provides secure GitHub repository access for Intel-safe code analysis.
Read-only operations only - no write/push capabilities.
"""

import asyncio
import json
import os
import base64
import aiohttp
from typing import List, Optional, Dict, Any
from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Look for .env file in the security_agents directory
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env')
    if os.path.exists(env_path):
        load_dotenv(env_path)
    else:
        # Fallback to current directory
        load_dotenv()
except ImportError:
    pass  # dotenv not available, rely on system environment

class GitHubMCPServer:
    def __init__(self, token: str = None, workspace_folder: str = None):
        self.server = Server("github")
        self.workspace_folder = workspace_folder or os.getcwd()
        self.token = token or os.getenv('GITHUB_TOKEN')
        self.read_only = True  # Intel-safe: read-only operations
        
        # Intel-specific configuration
        self.intel_repos = [
            "intel-restricted/firmware.security.ese.core",
            "intel-restricted/firmware.security.cse.main", 
            "intel-restricted/firmware.security.s3m.fw",
            # Add more Intel repos as needed
        ]
        
        # Configure session with Intel proxy if needed
        self.session = None
        self._closed = False
        
        # Register tools
        self.setup_tools()
    
    async def __aenter__(self):
        """Async context manager entry"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
    
    def setup_tools(self):
        """Register all GitHub-related tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available GitHub tools"""
            return [
                Tool(
                    name="github_get_file",
                    description="Get a specific file from GitHub repository",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            },
                            "path": {
                                "type": "string",
                                "description": "File path in the repository"
                            },
                            "ref": {
                                "type": "string",
                                "description": "Branch/tag/commit (default: main)",
                                "default": "main"
                            }
                        },
                        "required": ["repo", "path"]
                    }
                ),
                Tool(
                    name="github_list_files",
                    description="List files in a GitHub repository directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            },
                            "path": {
                                "type": "string",
                                "description": "Directory path (default: root)",
                                "default": ""
                            },
                            "ref": {
                                "type": "string",
                                "description": "Branch/tag/commit (default: main)",
                                "default": "main"
                            }
                        },
                        "required": ["repo"]
                    }
                ),
                Tool(
                    name="github_search_code",
                    description="Search for code in GitHub repository",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            },
                            "query": {
                                "type": "string",
                                "description": "Search query"
                            },
                            "file_extension": {
                                "type": "string",
                                "description": "Filter by file extension (e.g., 'py', 'c', 'h')"
                            }
                        },
                        "required": ["repo", "query"]
                    }
                ),
                Tool(
                    name="github_get_repo_info",
                    description="Get repository information and structure",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            }
                        },
                        "required": ["repo"]
                    }
                ),
                Tool(
                    name="github_get_branches",
                    description="List repository branches",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            }
                        },
                        "required": ["repo"]
                    }
                ),
                Tool(
                    name="github_get_commits",
                    description="Get recent commits from repository",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            },
                            "ref": {
                                "type": "string",
                                "description": "Branch/tag/commit (default: main)",
                                "default": "main"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Number of commits to fetch (default: 10)",
                                "default": 10
                            }
                        },
                        "required": ["repo"]
                    }
                ),
                Tool(
                    name="github_download_file",
                    description="Download and save a file from GitHub to local workspace",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {
                                "type": "string",
                                "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"
                            },
                            "remote_path": {
                                "type": "string",
                                "description": "File path in the repository"
                            },
                            "local_path": {
                                "type": "string",
                                "description": "Local path to save the file"
                            },
                            "ref": {
                                "type": "string",
                                "description": "Branch/tag/commit (default: main)",
                                "default": "main"
                            }
                        },
                        "required": ["repo", "remote_path", "local_path"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "github_get_file":
                    return await self.github_get_file(**arguments)
                elif name == "github_list_files":
                    return await self.github_list_files(**arguments)
                elif name == "github_search_code":
                    return await self.github_search_code(**arguments)
                elif name == "github_get_repo_info":
                    return await self.github_get_repo_info(**arguments)
                elif name == "github_get_branches":
                    return await self.github_get_branches(**arguments)
                elif name == "github_get_commits":
                    return await self.github_get_commits(**arguments)
                elif name == "github_download_file":
                    return await self.github_download_file(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get HTTP session with Intel proxy configuration"""
        if self.session is None and not self._closed:
            headers = {
                'User-Agent': 'Intel-MCP-Client/1.0',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            if self.token:
                headers['Authorization'] = f'token {self.token}'
            
            # Intel proxy configuration from environment
            proxy_url = os.getenv('HTTPS_PROXY') or os.getenv('https_proxy')
            
            # Create connector with proxy support
            connector = None
            if proxy_url:
                connector = aiohttp.TCPConnector(
                    limit=100,
                    limit_per_host=30,
                    keepalive_timeout=30,
                    enable_cleanup_closed=True
                )
            else:
                connector = aiohttp.TCPConnector()
            
            # Create session with proxy support
            timeout = aiohttp.ClientTimeout(
                total=60,  # Increased timeout for corporate networks
                connect=30,
                sock_read=30
            )
            
            # Session configuration
            session_kwargs = {
                'headers': headers,
                'connector': connector,
                'timeout': timeout,
                'trust_env': True  # Use environment proxy settings
            }
            
            self.session = aiohttp.ClientSession(**session_kwargs)
        
        return self.session
    
    def _validate_repo(self, repo: str) -> bool:
        """Validate repository access for Intel security"""
        # Allow Intel-restricted repos and common open source
        if repo.startswith('intel-restricted/'):
            return True
        if repo.startswith('intel/'):
            return True
        
        # Allow common security and development repos
        allowed_orgs = ['microsoft', 'google', 'apache', 'python', 'nodejs', 'rust-lang']
        if any(repo.startswith(f'{org}/') for org in allowed_orgs):
            return True
        
        # For other repos, require explicit approval
        return False
    
    async def github_get_file(self, repo: str, path: str, ref: str = "main") -> List[types.TextContent]:
        """Get a specific file from GitHub repository"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_session()
            url = f"https://api.github.com/repos/{repo}/contents/{path}"
            
            params = {'ref': ref}
            async with session.get(url, params=params) as response:
                if response.status == 404:
                    return [types.TextContent(type="text", text=f"File not found: {path}")]
                elif response.status == 401:
                    return [types.TextContent(type="text", text=f"GitHub authentication failed. Check token permissions.")]
                elif response.status == 403:
                    return [types.TextContent(type="text", text=f"GitHub API rate limit exceeded or access forbidden.")]
                elif response.status != 200:
                    error_text = await response.text()
                    return [types.TextContent(type="text", text=f"GitHub API error {response.status}: {error_text}")]
                
                data = await response.json()
                
                if data.get('type') != 'file':
                    return [types.TextContent(type="text", text=f"Path is not a file: {path}")]
                
                # Decode base64 content
                content = base64.b64decode(data['content']).decode('utf-8', errors='replace')
                
                result = f"📁 Repository: {repo}\n"
                result += f"📄 File: {path}\n"
                result += f"🌿 Branch: {ref}\n"
                result += f"📏 Size: {data.get('size', 0)} bytes\n\n"
                result += "```\n" + content + "\n```"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error fetching file: {str(e)}")]
    
    async def github_list_files(self, repo: str, path: str = "", ref: str = "main") -> List[types.TextContent]:
        """List files in a GitHub repository directory"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_session()
            url = f"https://api.github.com/repos/{repo}/contents/{path}"
            
            params = {'ref': ref}
            async with session.get(url, params=params) as response:
                if response.status == 404:
                    return [types.TextContent(type="text", text=f"Directory not found: {path}")]
                elif response.status == 401:
                    return [types.TextContent(type="text", text=f"GitHub authentication failed. Check token permissions.")]
                elif response.status == 403:
                    return [types.TextContent(type="text", text=f"GitHub API rate limit exceeded or access forbidden.")]
                elif response.status != 200:
                    error_text = await response.text()
                    return [types.TextContent(type="text", text=f"GitHub API error {response.status}: {error_text}")]
                
                data = await response.json()
                
                if not isinstance(data, list):
                    return [types.TextContent(type="text", text=f"Path is not a directory: {path}")]
                
                result = f"📁 Repository: {repo}\n"
                result += f"📂 Directory: /{path}\n"
                result += f"🌿 Branch: {ref}\n\n"
                
                # Sort by type (directories first) then name
                items = sorted(data, key=lambda x: (x['type'] != 'dir', x['name']))
                
                for item in items:
                    if item['type'] == 'dir':
                        result += f"📁 {item['name']}/\n"
                    else:
                        size = item.get('size', 0)
                        result += f"📄 {item['name']} ({size} bytes)\n"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error listing files: {str(e)}")]
    
    async def github_search_code(self, repo: str, query: str, file_extension: str = None) -> List[types.TextContent]:
        """Search for code in GitHub repository"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_session()
            
            # Build search query
            search_query = f"{query} repo:{repo}"
            if file_extension:
                search_query += f" extension:{file_extension}"
            
            url = "https://api.github.com/search/code"
            params = {
                'q': search_query,
                'per_page': 20
            }
            
            async with session.get(url, params=params) as response:
                if response.status == 401:
                    return [types.TextContent(type="text", text=f"GitHub authentication failed. Check token permissions.")]
                elif response.status == 403:
                    return [types.TextContent(type="text", text=f"GitHub API rate limit exceeded or access forbidden.")]
                elif response.status == 422:
                    return [types.TextContent(type="text", text=f"GitHub search query validation failed.")]
                elif response.status != 200:
                    error_text = await response.text()
                    return [types.TextContent(type="text", text=f"GitHub search error {response.status}: {error_text}")]
                
                data = await response.json()
                items = data.get('items', [])
                
                if not items:
                    return [types.TextContent(type="text", text="No code matches found")]
                
                result = f"🔍 Search Results for '{query}' in {repo}\n"
                result += f"📊 Found {len(items)} matches\n\n"
                
                for item in items:
                    result += f"📄 {item['path']}\n"
                    result += f"   🔗 {item['html_url']}\n"
                    if 'text_matches' in item:
                        for match in item['text_matches'][:2]:  # Show first 2 matches
                            fragment = match.get('fragment', '').strip()
                            if fragment:
                                result += f"   💡 ...{fragment}...\n"
                    result += "\n"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error searching code: {str(e)}")]
    
    async def github_get_repo_info(self, repo: str) -> List[types.TextContent]:
        """Get repository information and structure"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_session()
            url = f"https://api.github.com/repos/{repo}"
            
            async with session.get(url) as response:
                if response.status == 404:
                    return [types.TextContent(type="text", text=f"Repository not found: {repo}")]
                elif response.status == 401:
                    return [types.TextContent(type="text", text=f"GitHub authentication failed. Check token permissions.")]
                elif response.status == 403:
                    return [types.TextContent(type="text", text=f"GitHub API rate limit exceeded or repository access forbidden.")]
                elif response.status != 200:
                    error_text = await response.text()
                    return [types.TextContent(type="text", text=f"GitHub API error {response.status}: {error_text}")]
                
                data = await response.json()
                
                result = f"📚 Repository Information: {repo}\n\n"
                result += f"📝 Description: {data.get('description', 'No description')}\n"
                result += f"🌐 Language: {data.get('language', 'Unknown')}\n"
                result += f"⭐ Stars: {data.get('stargazers_count', 0)}\n"
                result += f"🍴 Forks: {data.get('forks_count', 0)}\n"
                result += f"📊 Size: {data.get('size', 0)} KB\n"
                result += f"🌿 Default Branch: {data.get('default_branch', 'main')}\n"
                result += f"🔒 Private: {data.get('private', False)}\n"
                result += f"📅 Created: {data.get('created_at', 'Unknown')}\n"
                result += f"🔄 Updated: {data.get('updated_at', 'Unknown')}\n"
                
                if data.get('topics'):
                    result += f"🏷️  Topics: {', '.join(data['topics'])}\n"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error getting repo info: {str(e)}")]
    
    async def github_get_branches(self, repo: str) -> List[types.TextContent]:
        """List repository branches"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_session()
            url = f"https://api.github.com/repos/{repo}/branches"
            
            async with session.get(url) as response:
                if response.status == 401:
                    return [types.TextContent(type="text", text=f"GitHub authentication failed. Check token permissions.")]
                elif response.status == 403:
                    return [types.TextContent(type="text", text=f"GitHub API rate limit exceeded or repository access forbidden.")]
                elif response.status == 404:
                    return [types.TextContent(type="text", text=f"Repository not found or no branches available: {repo}")]
                elif response.status != 200:
                    error_text = await response.text()
                    return [types.TextContent(type="text", text=f"GitHub API error {response.status}: {error_text}")]
                
                branches = await response.json()
                
                result = f"🌿 Branches in {repo}:\n\n"
                for branch in branches:
                    result += f"🌱 {branch['name']}\n"
                    result += f"   📍 Commit: {branch['commit']['sha'][:8]}\n\n"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error getting branches: {str(e)}")]
    
    async def github_get_commits(self, repo: str, ref: str = "main", limit: int = 10) -> List[types.TextContent]:
        """Get recent commits from repository"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_session()
            url = f"https://api.github.com/repos/{repo}/commits"
            
            params = {
                'sha': ref,
                'per_page': limit
            }
            
            async with session.get(url, params=params) as response:
                if response.status == 401:
                    return [types.TextContent(type="text", text=f"GitHub authentication failed. Check token permissions.")]
                elif response.status == 403:
                    return [types.TextContent(type="text", text=f"GitHub API rate limit exceeded or repository access forbidden.")]
                elif response.status == 404:
                    return [types.TextContent(type="text", text=f"Repository or branch not found: {repo}")]
                elif response.status != 200:
                    error_text = await response.text()
                    return [types.TextContent(type="text", text=f"GitHub API error {response.status}: {error_text}")]
                
                commits = await response.json()
                
                result = f"📝 Recent Commits in {repo} ({ref}):\n\n"
                for commit in commits:
                    sha = commit['sha'][:8]
                    message = commit['commit']['message'].split('\n')[0]
                    author = commit['commit']['author']['name']
                    date = commit['commit']['author']['date'][:10]
                    
                    result += f"🔸 {sha} - {author} ({date})\n"
                    result += f"   {message}\n\n"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error getting commits: {str(e)}")]
    
    async def github_download_file(self, repo: str, remote_path: str, local_path: str, ref: str = "main") -> List[types.TextContent]:
        """Download and save a file from GitHub to local workspace"""
        if not self._validate_repo(repo):
            return [types.TextContent(type="text", text=f"Repository access not authorized: {repo}")]
        
        try:
            # Get file content first
            file_response = await self.github_get_file(repo, remote_path, ref)
            file_content = file_response[0].text
            
            # Extract actual content from the formatted response
            if "```\n" in file_content:
                content_start = file_content.find("```\n") + 4
                content_end = file_content.rfind("\n```")
                if content_end > content_start:
                    actual_content = file_content[content_start:content_end]
                else:
                    return [types.TextContent(type="text", text="Error: Could not extract file content")]
            else:
                return [types.TextContent(type="text", text="Error: File content not found")]
            
            # Ensure local directory exists
            local_dir = os.path.dirname(local_path)
            if local_dir and not os.path.exists(local_dir):
                os.makedirs(local_dir, exist_ok=True)
            
            # Write file to local path
            full_local_path = os.path.join(self.workspace_folder, local_path)
            with open(full_local_path, 'w', encoding='utf-8') as f:
                f.write(actual_content)
            
            result = f"✅ Successfully downloaded file:\n"
            result += f"📁 From: {repo}:{remote_path}\n"
            result += f"💾 To: {full_local_path}\n"
            result += f"📏 Size: {len(actual_content)} characters\n"
            
            return [types.TextContent(type="text", text=result)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error downloading file: {str(e)}")]
    
    # Test compatibility methods
    async def get_repository_info(self, repo: str) -> List[types.TextContent]:
        """Get repository information (test compatibility method)"""
        return await self.github_get_repo_info(repo)
    
    async def get_file_content(self, repo: str, file_path: str, branch: str = "main") -> List[types.TextContent]:
        """Get file content (test compatibility method)"""
        return await self.github_get_file(repo, file_path, branch)
    
    async def list_repository_files(self, repo: str, branch: str = "main", path: str = "") -> List[types.TextContent]:
        """List repository files (test compatibility method)"""
        return await self.github_list_files(repo, path, branch)
    
    async def close(self):
        """Close the HTTP session properly"""
        if self.session and not self._closed:
            self._closed = True
            try:
                # Close all connections gracefully
                await self.session.close()
                # Give time for connections to close properly
                await asyncio.sleep(0.1)
            except Exception as e:
                # Ignore errors during cleanup
                pass
            finally:
                self.session = None
    
    async def run(self):
        """Run the MCP server"""
        try:
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    InitializationOptions(
                        server_name="github",
                        server_version="1.0.0",
                        capabilities=self.server.get_capabilities(
                            notification_options=NotificationOptions(),
                            experimental_capabilities={},
                        ),
                    ),
                )
        finally:
            await self.close()

async def main():
    """Main entry point"""
    import sys
    
    # Get GitHub token from environment or command line
    token = os.getenv('GITHUB_TOKEN')
    if len(sys.argv) > 1:
        token = sys.argv[1]
    
    workspace = os.getenv('WORKSPACE_FOLDER', os.getcwd())
    
    server = GitHubMCPServer(token=token, workspace_folder=workspace)
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
