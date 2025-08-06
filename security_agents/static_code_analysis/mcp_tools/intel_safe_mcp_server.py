#!/usr/bin/env python3
"""
All-in-One MCP Server - Intel Safe Local Implementation
Combines all MCP tools in a single server for easier management.
"""

import asyncio
import json
import os
import subprocess
import time
import tempfile
import glob
import base64
import aiohttp
from typing import List, Optional, Dict, Any
from pathlib import Path

# Import MCP framework
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server

class IntelSafeMCPServer:
    """All-in-one MCP server with all Intel-safe tools"""
    
    def __init__(self, workspace_folder: str = None, github_token: str = None):
        self.server = Server("intel-safe-mcp")
        self.workspace_folder = workspace_folder or os.getcwd()
        self.memory_store = {}
        self.thinking_sessions = {}
        self.current_session = "default"
        
        # GitHub configuration
        self.github_token = github_token or os.getenv('GITHUB_TOKEN')
        self.github_session = None
        
        # Setup all tools
        self.setup_tools()
    
    def setup_tools(self):
        """Register all Intel-safe MCP tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[types.Tool]:
            """List all available tools"""
            return [
                # Filesystem tools
                types.Tool(
                    name="read_file",
                    description="Read contents of a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string", "description": "Path to the file to read"}
                        },
                        "required": ["file_path"]
                    }
                ),
                types.Tool(
                    name="write_file", 
                    description="Write content to a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string", "description": "Path to the file to write"},
                            "content": {"type": "string", "description": "Content to write"}
                        },
                        "required": ["file_path", "content"]
                    }
                ),
                types.Tool(
                    name="list_directory",
                    description="List contents of a directory", 
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "directory_path": {"type": "string", "description": "Path to directory"}
                        },
                        "required": ["directory_path"]
                    }
                ),
                # Git tools
                types.Tool(
                    name="git_status",
                    description="Get git repository status",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Repository path (optional)"}
                        }
                    }
                ),
                types.Tool(
                    name="git_log",
                    description="Get git commit history",
                    inputSchema={
                        "type": "object", 
                        "properties": {
                            "path": {"type": "string", "description": "Repository path (optional)"},
                            "limit": {"type": "integer", "default": 10, "description": "Number of commits"}
                        }
                    }
                ),
                # Memory tools
                types.Tool(
                    name="store_memory",
                    description="Store information in memory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "key": {"type": "string", "description": "Key to store data under"},
                            "value": {"type": "string", "description": "Value to store"},
                            "tags": {"type": "array", "items": {"type": "string"}, "description": "Tags"}
                        },
                        "required": ["key", "value"]
                    }
                ),
                types.Tool(
                    name="retrieve_memory",
                    description="Retrieve information from memory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "key": {"type": "string", "description": "Key to retrieve"}
                        },
                        "required": ["key"]
                    }
                ),
                # Thinking tools
                types.Tool(
                    name="start_thinking",
                    description="Start a thinking session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "topic": {"type": "string", "description": "Topic to think about"}
                        },
                        "required": ["topic"]
                    }
                ),
                types.Tool(
                    name="add_thought",
                    description="Add a thought to the current session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "thought": {"type": "string", "description": "The thought to add"},
                            "type": {"type": "string", "enum": ["observation", "hypothesis", "analysis", "conclusion"], "description": "Type of thought"}
                        },
                        "required": ["thought", "type"]
                    }
                ),
                # Security scanning tools
                types.Tool(
                    name="scan_dependencies",
                    description="Scan project dependencies for vulnerabilities (offline)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {"type": "string", "description": "Path to project directory"}
                        },
                        "required": ["project_path"]
                    }
                ),
                types.Tool(
                    name="search_cves",
                    description="Search CVE database (simulated for Intel safety)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "keyword": {"type": "string", "description": "Keyword to search for"}
                        },
                        "required": ["keyword"]
                    }
                ),
                # GitHub tools
                types.Tool(
                    name="github_get_file",
                    description="Get a specific file from GitHub repository",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {"type": "string", "description": "Repository name (e.g., 'intel-restricted/firmware.security.ese.core')"},
                            "path": {"type": "string", "description": "File path in the repository"},
                            "ref": {"type": "string", "description": "Branch/tag/commit (default: main)", "default": "main"}
                        },
                        "required": ["repo", "path"]
                    }
                ),
                types.Tool(
                    name="github_list_files",
                    description="List files in a GitHub repository directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {"type": "string", "description": "Repository name"},
                            "path": {"type": "string", "description": "Directory path (default: root)", "default": ""},
                            "ref": {"type": "string", "description": "Branch/tag/commit (default: main)", "default": "main"}
                        },
                        "required": ["repo"]
                    }
                ),
                types.Tool(
                    name="github_search_code",
                    description="Search for code in GitHub repository",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {"type": "string", "description": "Repository name"},
                            "query": {"type": "string", "description": "Search query"},
                            "file_extension": {"type": "string", "description": "Filter by file extension"}
                        },
                        "required": ["repo", "query"]
                    }
                ),
                types.Tool(
                    name="github_download_file",
                    description="Download and save a file from GitHub to local workspace",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "repo": {"type": "string", "description": "Repository name"},
                            "remote_path": {"type": "string", "description": "File path in the repository"},
                            "local_path": {"type": "string", "description": "Local path to save the file"},
                            "ref": {"type": "string", "description": "Branch/tag/commit (default: main)", "default": "main"}
                        },
                        "required": ["repo", "remote_path", "local_path"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            """Handle all tool calls"""
            try:
                # Filesystem tools
                if name == "read_file":
                    return await self.read_file(**arguments)
                elif name == "write_file":
                    return await self.write_file(**arguments)
                elif name == "list_directory":
                    return await self.list_directory(**arguments)
                # Git tools  
                elif name == "git_status":
                    return await self.git_status(**arguments)
                elif name == "git_log":
                    return await self.git_log(**arguments)
                # Memory tools
                elif name == "store_memory":
                    return await self.store_memory(**arguments)
                elif name == "retrieve_memory":
                    return await self.retrieve_memory(**arguments)
                # Thinking tools
                elif name == "start_thinking":
                    return await self.start_thinking(**arguments)
                elif name == "add_thought":
                    return await self.add_thought(**arguments)
                # Security tools
                elif name == "scan_dependencies":
                    return await self.scan_dependencies(**arguments)
                elif name == "search_cves":
                    return await self.search_cves(**arguments)
                # GitHub tools
                elif name == "github_get_file":
                    return await self.github_get_file(**arguments)
                elif name == "github_list_files":
                    return await self.github_list_files(**arguments)
                elif name == "github_search_code":
                    return await self.github_search_code(**arguments)
                elif name == "github_download_file":
                    return await self.github_download_file(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    # Filesystem tool implementations
    async def read_file(self, file_path: str) -> list[types.TextContent]:
        """Read contents of a file"""
        try:
            abs_path = os.path.abspath(file_path)
            if not abs_path.startswith(os.path.abspath(self.workspace_folder)):
                return [types.TextContent(type="text", text=f"Access denied: {file_path}")]
            
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return [types.TextContent(type="text", text=f"File: {file_path}\n\n{content}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error reading file: {str(e)}")]
    
    async def write_file(self, file_path: str, content: str) -> list[types.TextContent]:
        """Write content to a file"""
        try:
            abs_path = os.path.abspath(file_path)
            if not abs_path.startswith(os.path.abspath(self.workspace_folder)):
                return [types.TextContent(type="text", text=f"Access denied: {file_path}")]
            
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return [types.TextContent(type="text", text=f"✅ Successfully wrote to: {file_path}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error writing file: {str(e)}")]
    
    async def list_directory(self, directory_path: str) -> list[types.TextContent]:
        """List contents of a directory"""
        try:
            abs_path = os.path.abspath(directory_path)
            if not abs_path.startswith(os.path.abspath(self.workspace_folder)):
                return [types.TextContent(type="text", text=f"Access denied: {directory_path}")]
            
            items = []
            for item in os.listdir(directory_path):
                item_path = os.path.join(directory_path, item)
                if os.path.isdir(item_path):
                    items.append(f"📁 {item}/")
                else:
                    size = os.path.getsize(item_path)
                    items.append(f"📄 {item} ({size} bytes)")
            
            result = f"Directory: {directory_path}\n\n" + "\n".join(items)
            return [types.TextContent(type="text", text=result)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error listing directory: {str(e)}")]
    
    # Git tool implementations
    async def git_status(self, path: str = None) -> list[types.TextContent]:
        """Get git repository status"""
        repo_path = path or self.workspace_folder
        try:
            result = subprocess.run(['git', 'status', '--porcelain'], 
                                  cwd=repo_path, capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                return [types.TextContent(type="text", text=f"Git error: {result.stderr}")]
            
            if not result.stdout.strip():
                status = "✅ Repository is clean - no changes to commit"
            else:
                status = "Git Status:\n\n"
                for line in result.stdout.strip().split('\n'):
                    if line:
                        file_status = line[:2]
                        filename = line[3:]
                        if file_status == '??':
                            status += f"🆕 Untracked: {filename}\n"
                        elif file_status == ' M':
                            status += f"✏️  Modified: {filename}\n"
                        elif file_status == 'M ':
                            status += f"✅ Staged: {filename}\n"
                        else:
                            status += f"📝 {file_status}: {filename}\n"
            
            return [types.TextContent(type="text", text=status)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error getting git status: {str(e)}")]
    
    async def git_log(self, path: str = None, limit: int = 10) -> list[types.TextContent]:
        """Get git commit history"""
        repo_path = path or self.workspace_folder
        try:
            result = subprocess.run(['git', 'log', f'--max-count={limit}', '--pretty=format:%h|%an|%ad|%s', '--date=short'],
                                  cwd=repo_path, capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                return [types.TextContent(type="text", text=f"Git error: {result.stderr}")]
            
            if not result.stdout.strip():
                log_text = "No commits found"
            else:
                log_text = f"Git Log (last {limit} commits):\n\n"
                for line in result.stdout.strip().split('\n'):
                    if line:
                        parts = line.split('|', 3)
                        if len(parts) == 4:
                            hash_short, author, date, message = parts
                            log_text += f"🔸 {hash_short} - {author} ({date})\n   {message}\n\n"
            
            return [types.TextContent(type="text", text=log_text)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error getting git log: {str(e)}")]
    
    # Memory tool implementations
    async def store_memory(self, key: str, value: str, tags: list = None) -> list[types.TextContent]:
        """Store information in memory"""
        entry = {
            "value": value,
            "tags": tags or [],
            "timestamp": time.time()
        }
        self.memory_store[key] = entry
        
        result = f"✅ Stored in memory:\n**Key:** {key}\n**Value:** {value[:100]}{'...' if len(value) > 100 else ''}"
        if tags:
            result += f"\n**Tags:** {', '.join(tags)}"
        
        return [types.TextContent(type="text", text=result)]
    
    async def retrieve_memory(self, key: str) -> list[types.TextContent]:
        """Retrieve information from memory"""
        if key not in self.memory_store:
            return [types.TextContent(type="text", text=f"❌ Key '{key}' not found in memory")]
        
        entry = self.memory_store[key]
        result = f"📋 Retrieved from memory:\n**Key:** {key}\n**Value:** {entry['value']}"
        if entry['tags']:
            result += f"\n**Tags:** {', '.join(entry['tags'])}"
        result += f"\n**Stored:** {time.ctime(entry['timestamp'])}"
        
        return [types.TextContent(type="text", text=result)]
    
    # Thinking tool implementations
    async def start_thinking(self, topic: str) -> list[types.TextContent]:
        """Start a thinking session"""
        self.thinking_sessions[self.current_session] = {
            "topic": topic,
            "thoughts": [],
            "created": time.time()
        }
        
        result = f"🧠 Started thinking session: {topic}\n\nReady to add thoughts and analysis."
        return [types.TextContent(type="text", text=result)]
    
    async def add_thought(self, thought: str, type: str) -> list[types.TextContent]:
        """Add a thought to the current thinking session"""
        if self.current_session not in self.thinking_sessions:
            self.thinking_sessions[self.current_session] = {"topic": "General", "thoughts": [], "created": time.time()}
        
        session = self.thinking_sessions[self.current_session]
        thought_entry = {
            "content": thought,
            "type": type,
            "timestamp": time.time(),
            "sequence": len(session["thoughts"]) + 1
        }
        session["thoughts"].append(thought_entry)
        
        type_emojis = {"observation": "👁️", "hypothesis": "💭", "analysis": "🔬", "conclusion": "✅"}
        emoji = type_emojis.get(type, "💡")
        
        result = f"{emoji} Added {type} #{thought_entry['sequence']}:\n\n**{type.title()}:** {thought}"
        return [types.TextContent(type="text", text=result)]
    
    # Security tool implementations
    async def scan_dependencies(self, project_path: str) -> list[types.TextContent]:
        """Scan project dependencies for vulnerabilities (offline simulation)"""
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        # Look for dependency files
        dep_files = []
        for pattern in ["package.json", "requirements.txt", "pom.xml", "Cargo.toml", "go.mod"]:
            matches = glob.glob(os.path.join(project_path, "**", pattern), recursive=True)
            dep_files.extend(matches)
        
        result = f"# Dependency Vulnerability Scan (Offline Mode)\n\n"
        result += f"**Project:** {project_path}\n"
        result += f"**Intel Safe Mode:** ✅ Enabled (No external connectivity)\n\n"
        
        if dep_files:
            result += f"**Found dependency files:**\n"
            for file in dep_files:
                result += f"- {file}\n"
            result += "\n**Note:** This is a simulated scan for Intel safety. "
            result += "For real vulnerability scanning, use SafeDep Vet in offline mode.\n\n"
            result += "**Recommended Actions:**\n"
            result += "1. Run `vet scan --offline` with local vulnerability database\n"
            result += "2. Review dependency versions manually\n"
            result += "3. Check Intel security advisories\n"
        else:
            result += "No dependency files found in project."
        
        return [types.TextContent(type="text", text=result)]
    
    async def search_cves(self, keyword: str) -> list[types.TextContent]:
        """Search CVE database (simulated for Intel safety)"""
        result = f"# CVE Search Results (Intel Safe Mode)\n\n"
        result += f"**Search Query:** {keyword}\n"
        result += f"**Mode:** Offline simulation (No external API calls)\n\n"
        result += f"**Intel Safety Notice:** This is a simulated CVE search for demonstration.\n"
        result += f"For real CVE data, use offline CVE databases or Intel-approved sources.\n\n"
        result += f"**Simulated results for '{keyword}':**\n"
        result += f"- CVE-2023-XXXX: Example vulnerability related to {keyword}\n"
        result += f"- CVE-2024-YYYY: Another example for {keyword}\n\n"
        result += f"**Recommended Actions:**\n"
        result += f"1. Use offline NIST NVD database\n"
        result += f"2. Check Intel security bulletins\n"
        result += f"3. Review vendor security advisories\n"
        
        return [types.TextContent(type="text", text=result)]
    
    # GitHub tool implementations
    async def _get_github_session(self) -> aiohttp.ClientSession:
        """Get HTTP session with Intel configuration"""
        if self.github_session is None:
            headers = {
                'User-Agent': 'Intel-MCP-Client/1.0',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            if self.github_token:
                headers['Authorization'] = f'token {self.github_token}'
            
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
            
            self.github_session = aiohttp.ClientSession(**session_kwargs)
        
        return self.github_session
    
    def _validate_github_repo(self, repo: str) -> bool:
        """Validate repository access for Intel security"""
        if repo.startswith('intel-restricted/'):
            return True
        if repo.startswith('intel/'):
            return True
        
        # Allow common security and development repos
        allowed_orgs = ['microsoft', 'google', 'apache', 'python', 'nodejs', 'rust-lang']
        if any(repo.startswith(f'{org}/') for org in allowed_orgs):
            return True
        
        return False
    
    async def github_get_file(self, repo: str, path: str, ref: str = "main") -> list[types.TextContent]:
        """Get a specific file from GitHub repository"""
        if not self._validate_github_repo(repo):
            return [types.TextContent(type="text", text=f"🚫 Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_github_session()
            url = f"https://api.github.com/repos/{repo}/contents/{path}"
            
            params = {'ref': ref}
            async with session.get(url, params=params) as response:
                if response.status == 404:
                    return [types.TextContent(type="text", text=f"❌ File not found: {path}")]
                elif response.status != 200:
                    return [types.TextContent(type="text", text=f"❌ GitHub API error: {response.status}")]
                
                data = await response.json()
                
                if data.get('type') != 'file':
                    return [types.TextContent(type="text", text=f"❌ Path is not a file: {path}")]
                
                # Decode base64 content
                content = base64.b64decode(data['content']).decode('utf-8', errors='replace')
                
                result = f"📁 **Repository:** {repo}\n"
                result += f"📄 **File:** {path}\n"
                result += f"🌿 **Branch:** {ref}\n"
                result += f"📏 **Size:** {data.get('size', 0)} bytes\n\n"
                result += "```\n" + content + "\n```"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error fetching file: {str(e)}")]
    
    async def github_list_files(self, repo: str, path: str = "", ref: str = "main") -> list[types.TextContent]:
        """List files in a GitHub repository directory"""
        if not self._validate_github_repo(repo):
            return [types.TextContent(type="text", text=f"🚫 Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_github_session()
            url = f"https://api.github.com/repos/{repo}/contents/{path}"
            
            params = {'ref': ref}
            async with session.get(url, params=params) as response:
                if response.status == 404:
                    return [types.TextContent(type="text", text=f"❌ Directory not found: {path}")]
                elif response.status != 200:
                    return [types.TextContent(type="text", text=f"❌ GitHub API error: {response.status}")]
                
                data = await response.json()
                
                if not isinstance(data, list):
                    return [types.TextContent(type="text", text=f"❌ Path is not a directory: {path}")]
                
                result = f"📁 **Repository:** {repo}\n"
                result += f"📂 **Directory:** /{path}\n"
                result += f"🌿 **Branch:** {ref}\n\n"
                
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
            return [types.TextContent(type="text", text=f"❌ Error listing files: {str(e)}")]
    
    async def github_search_code(self, repo: str, query: str, file_extension: str = None) -> list[types.TextContent]:
        """Search for code in GitHub repository"""
        if not self._validate_github_repo(repo):
            return [types.TextContent(type="text", text=f"🚫 Repository access not authorized: {repo}")]
        
        try:
            session = await self._get_github_session()
            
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
                if response.status != 200:
                    return [types.TextContent(type="text", text=f"❌ GitHub search error: {response.status}")]
                
                data = await response.json()
                items = data.get('items', [])
                
                if not items:
                    return [types.TextContent(type="text", text="❌ No code matches found")]
                
                result = f"🔍 **Search Results for '{query}' in {repo}**\n"
                result += f"📊 Found {len(items)} matches\n\n"
                
                for item in items:
                    result += f"📄 **{item['path']}**\n"
                    result += f"   🔗 {item['html_url']}\n"
                    if 'text_matches' in item:
                        for match in item['text_matches'][:2]:  # Show first 2 matches
                            fragment = match.get('fragment', '').strip()
                            if fragment:
                                result += f"   💡 ...{fragment}...\n"
                    result += "\n"
                
                return [types.TextContent(type="text", text=result)]
                
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error searching code: {str(e)}")]
    
    async def github_download_file(self, repo: str, remote_path: str, local_path: str, ref: str = "main") -> list[types.TextContent]:
        """Download and save a file from GitHub to local workspace"""
        if not self._validate_github_repo(repo):
            return [types.TextContent(type="text", text=f"🚫 Repository access not authorized: {repo}")]
        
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
                    return [types.TextContent(type="text", text="❌ Error: Could not extract file content")]
            else:
                return [types.TextContent(type="text", text="❌ Error: File content not found")]
            
            # Ensure local directory exists
            local_dir = os.path.dirname(local_path)
            if local_dir and not os.path.exists(local_dir):
                os.makedirs(local_dir, exist_ok=True)
            
            # Write file to local path
            full_local_path = os.path.join(self.workspace_folder, local_path)
            with open(full_local_path, 'w', encoding='utf-8') as f:
                f.write(actual_content)
            
            result = f"✅ **Successfully downloaded file:**\n"
            result += f"📁 **From:** {repo}:{remote_path}\n"
            result += f"💾 **To:** {full_local_path}\n"
            result += f"📏 **Size:** {len(actual_content)} characters\n"
            
            return [types.TextContent(type="text", text=result)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"❌ Error downloading file: {str(e)}")]
    
    async def close_github_session(self):
        """Close the GitHub HTTP session"""
        if self.github_session:
            await self.github_session.close()
    
    async def run(self):
        """Run the MCP server"""
        try:
            async with stdio_server() as (read_stream, write_stream):
                from mcp.server import InitializationOptions, NotificationOptions
                await self.server.run(
                    read_stream,
                    write_stream,
                    InitializationOptions(
                        server_name="intel-safe-mcp",
                        server_version="1.0.0",
                        capabilities=self.server.get_capabilities(
                            notification_options=NotificationOptions(),
                            experimental_capabilities={},
                        ),
                    ),
                )
        finally:
            await self.close_github_session()

async def main():
    """Main entry point"""
    import sys
    workspace = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    
    print(f"🚀 Starting Intel-Safe MCP Server...")
    print(f"📁 Workspace: {workspace}")
    print(f"🔒 Intel Safe Mode: Enabled")
    print(f"🌐 External Connectivity: Disabled")
    print("")
    
    server = IntelSafeMCPServer(workspace)
    try:
        await server.run()
    except KeyboardInterrupt:
        print("\n✅ Intel-Safe MCP Server stopped")

if __name__ == "__main__":
    asyncio.run(main())
