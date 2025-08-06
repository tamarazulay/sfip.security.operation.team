#!/usr/bin/env python3
"""
Filesystem MCP Server - Local Implementation
Provides secure file operations with access controls for Intel-safe code analysis.
"""

import asyncio
import json
import os
import pathlib
from typing import List, Optional, Dict, Any
from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

class FilesystemMCPServer:
    def __init__(self, workspace_folder: str = None):
        self.server = Server("filesystem")
        self.workspace_folder = workspace_folder or os.getcwd()
        self.allowed_paths = [self.workspace_folder]
        
        # Register tools
        self.setup_tools()
    
    def setup_tools(self):
        """Register all filesystem-related tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available filesystem tools"""
            return [
                Tool(
                    name="read_file",
                    description="Read contents of a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to the file to read"
                            }
                        },
                        "required": ["file_path"]
                    }
                ),
                Tool(
                    name="write_file",
                    description="Write content to a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_path": {
                                "type": "string",
                                "description": "Path to the file to write"
                            },
                            "content": {
                                "type": "string",
                                "description": "Content to write to the file"
                            }
                        },
                        "required": ["file_path", "content"]
                    }
                ),
                Tool(
                    name="list_directory",
                    description="List contents of a directory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "directory_path": {
                                "type": "string",
                                "description": "Path to the directory to list"
                            }
                        },
                        "required": ["directory_path"]
                    }
                ),
                Tool(
                    name="search_files",
                    description="Search for files by pattern",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "pattern": {
                                "type": "string",
                                "description": "Glob pattern to search for"
                            },
                            "directory": {
                                "type": "string",
                                "description": "Directory to search in (optional)"
                            }
                        },
                        "required": ["pattern"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "read_file":
                    return await self.read_file(**arguments)
                elif name == "write_file":
                    return await self.write_file(**arguments)
                elif name == "list_directory":
                    return await self.list_directory(**arguments)
                elif name == "search_files":
                    return await self.search_files(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    def _is_path_allowed(self, path: str) -> bool:
        """Check if path is within allowed directories"""
        abs_path = os.path.abspath(path)
        return any(abs_path.startswith(allowed) for allowed in self.allowed_paths)
    
    async def read_file(self, file_path: str) -> List[types.TextContent]:
        """Read contents of a file"""
        if not self._is_path_allowed(file_path):
            return [types.TextContent(type="text", text=f"Access denied: {file_path}")]
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return [types.TextContent(type="text", text=f"File: {file_path}\n\n{content}")]
        except FileNotFoundError:
            return [types.TextContent(type="text", text=f"File not found: {file_path}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error reading file: {str(e)}")]
    
    async def write_file(self, file_path: str, content: str) -> List[types.TextContent]:
        """Write content to a file"""
        if not self._is_path_allowed(file_path):
            return [types.TextContent(type="text", text=f"Access denied: {file_path}")]
        
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return [types.TextContent(type="text", text=f"Successfully wrote to: {file_path}")]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error writing file: {str(e)}")]
    
    async def list_directory(self, directory_path: str) -> List[types.TextContent]:
        """List contents of a directory"""
        if not self._is_path_allowed(directory_path):
            return [types.TextContent(type="text", text=f"Access denied: {directory_path}")]
        
        try:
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
    
    async def search_files(self, pattern: str, directory: str = None) -> List[types.TextContent]:
        """Search for files by pattern"""
        search_dir = directory or self.workspace_folder
        
        if not self._is_path_allowed(search_dir):
            return [types.TextContent(type="text", text=f"Access denied: {search_dir}")]
        
        try:
            import glob
            search_pattern = os.path.join(search_dir, pattern)
            matches = glob.glob(search_pattern, recursive=True)
            
            if matches:
                result = f"Found {len(matches)} matches for '{pattern}':\n\n"
                for match in matches:
                    if self._is_path_allowed(match):
                        result += f"- {match}\n"
            else:
                result = f"No files found matching pattern: {pattern}"
            
            return [types.TextContent(type="text", text=result)]
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error searching files: {str(e)}")]
    
    async def run(self):
        """Run the MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="filesystem",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

async def main():
    """Main entry point"""
    import sys
    workspace = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    server = FilesystemMCPServer(workspace)
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
