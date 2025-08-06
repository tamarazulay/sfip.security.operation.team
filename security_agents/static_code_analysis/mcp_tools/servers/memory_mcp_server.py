#!/usr/bin/env python3
"""
Memory MCP Server - Local Implementation
Provides in-memory storage and retrieval for Intel-safe code analysis.
"""

import asyncio
import json
import time
from typing import List, Optional, Dict, Any
from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

class MemoryMCPServer:
    def __init__(self):
        self.server = Server("memory")
        self.memory_store: Dict[str, Dict[str, Any]] = {}
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.current_session = "default"
        
        # Register tools
        self.setup_tools()
    
    def setup_tools(self):
        """Register all memory-related tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available memory tools"""
            return [
                Tool(
                    name="store_memory",
                    description="Store information in memory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "key": {
                                "type": "string",
                                "description": "Key to store the data under"
                            },
                            "value": {
                                "type": "string",
                                "description": "Value to store"
                            },
                            "tags": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Optional tags for categorization"
                            },
                            "session": {
                                "type": "string",
                                "description": "Session ID (optional)"
                            }
                        },
                        "required": ["key", "value"]
                    }
                ),
                Tool(
                    name="retrieve_memory",
                    description="Retrieve information from memory",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "key": {
                                "type": "string",
                                "description": "Key to retrieve"
                            },
                            "session": {
                                "type": "string",
                                "description": "Session ID (optional)"
                            }
                        },
                        "required": ["key"]
                    }
                ),
                Tool(
                    name="search_memory",
                    description="Search memory by tags or content",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query"
                            },
                            "tags": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Tags to filter by"
                            },
                            "session": {
                                "type": "string",
                                "description": "Session ID (optional)"
                            }
                        }
                    }
                ),
                Tool(
                    name="list_memory",
                    description="List all stored memory entries",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "session": {
                                "type": "string",
                                "description": "Session ID (optional)"
                            }
                        }
                    }
                ),
                Tool(
                    name="delete_memory",
                    description="Delete a memory entry",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "key": {
                                "type": "string",
                                "description": "Key to delete"
                            },
                            "session": {
                                "type": "string",
                                "description": "Session ID (optional)"
                            }
                        },
                        "required": ["key"]
                    }
                ),
                Tool(
                    name="clear_memory",
                    description="Clear all memory (or specific session)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "session": {
                                "type": "string",
                                "description": "Session ID to clear (optional, clears all if not provided)"
                            }
                        }
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "store_memory":
                    return await self.store_memory(**arguments)
                elif name == "retrieve_memory":
                    return await self.retrieve_memory(**arguments)
                elif name == "search_memory":
                    return await self.search_memory(**arguments)
                elif name == "list_memory":
                    return await self.list_memory(**arguments)
                elif name == "delete_memory":
                    return await self.delete_memory(**arguments)
                elif name == "clear_memory":
                    return await self.clear_memory(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    def _get_session_store(self, session: str = None) -> Dict[str, Dict[str, Any]]:
        """Get memory store for a specific session"""
        session_id = session or self.current_session
        if session_id not in self.sessions:
            self.sessions[session_id] = {}
        return self.sessions[session_id]
    
    async def store_memory(self, key: str, value: str, tags: List[str] = None, session: str = None) -> List[types.TextContent]:
        """Store information in memory"""
        store = self._get_session_store(session)
        
        entry = {
            "value": value,
            "tags": tags or [],
            "timestamp": time.time(),
            "session": session or self.current_session
        }
        
        store[key] = entry
        
        result = f"✅ Stored in memory:\n"
        result += f"**Key:** {key}\n"
        result += f"**Value:** {value[:100]}{'...' if len(value) > 100 else ''}\n"
        if tags:
            result += f"**Tags:** {', '.join(tags)}\n"
        result += f"**Session:** {session or self.current_session}"
        
        return [types.TextContent(type="text", text=result)]
    
    async def retrieve_memory(self, key: str, session: str = None) -> List[types.TextContent]:
        """Retrieve information from memory"""
        store = self._get_session_store(session)
        
        if key not in store:
            return [types.TextContent(type="text", text=f"❌ Key '{key}' not found in memory")]
        
        entry = store[key]
        result = f"📋 Retrieved from memory:\n"
        result += f"**Key:** {key}\n"
        result += f"**Value:** {entry['value']}\n"
        if entry['tags']:
            result += f"**Tags:** {', '.join(entry['tags'])}\n"
        result += f"**Stored:** {time.ctime(entry['timestamp'])}\n"
        result += f"**Session:** {entry['session']}"
        
        return [types.TextContent(type="text", text=result)]
    
    async def search_memory(self, query: str = None, tags: List[str] = None, session: str = None) -> List[types.TextContent]:
        """Search memory by tags or content"""
        store = self._get_session_store(session)
        
        if not store:
            return [types.TextContent(type="text", text="No entries found in memory")]
        
        matches = []
        
        for key, entry in store.items():
            match = False
            
            # Search by query in key or value
            if query:
                if query.lower() in key.lower() or query.lower() in entry['value'].lower():
                    match = True
            
            # Search by tags
            if tags:
                if any(tag in entry['tags'] for tag in tags):
                    match = True
            
            # If no query or tags specified, return all
            if not query and not tags:
                match = True
            
            if match:
                matches.append((key, entry))
        
        if not matches:
            return [types.TextContent(type="text", text="No matching entries found")]
        
        result = f"🔍 Search results ({len(matches)} found):\n\n"
        
        for key, entry in matches:
            result += f"**{key}**\n"
            result += f"  Value: {entry['value'][:100]}{'...' if len(entry['value']) > 100 else ''}\n"
            if entry['tags']:
                result += f"  Tags: {', '.join(entry['tags'])}\n"
            result += f"  Stored: {time.ctime(entry['timestamp'])}\n\n"
        
        return [types.TextContent(type="text", text=result)]
    
    async def list_memory(self, session: str = None) -> List[types.TextContent]:
        """List all stored memory entries"""
        store = self._get_session_store(session)
        
        if not store:
            return [types.TextContent(type="text", text="No entries in memory")]
        
        result = f"📚 Memory entries ({len(store)} total):\n\n"
        
        for key, entry in sorted(store.items()):
            result += f"🔸 **{key}**\n"
            result += f"   Preview: {entry['value'][:50]}{'...' if len(entry['value']) > 50 else ''}\n"
            if entry['tags']:
                result += f"   Tags: {', '.join(entry['tags'])}\n"
            result += f"   Stored: {time.ctime(entry['timestamp'])}\n\n"
        
        return [types.TextContent(type="text", text=result)]
    
    async def delete_memory(self, key: str, session: str = None) -> List[types.TextContent]:
        """Delete a memory entry"""
        store = self._get_session_store(session)
        
        if key not in store:
            return [types.TextContent(type="text", text=f"❌ Key '{key}' not found in memory")]
        
        del store[key]
        return [types.TextContent(type="text", text=f"🗑️ Deleted '{key}' from memory")]
    
    async def clear_memory(self, session: str = None) -> List[types.TextContent]:
        """Clear all memory (or specific session)"""
        if session:
            if session in self.sessions:
                del self.sessions[session]
                return [types.TextContent(type="text", text=f"🧹 Cleared memory for session '{session}'")]
            else:
                return [types.TextContent(type="text", text=f"❌ Session '{session}' not found")]
        else:
            self.sessions.clear()
            self.memory_store.clear()
            return [types.TextContent(type="text", text="🧹 Cleared all memory")]
    
    async def run(self):
        """Run the MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="memory",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

async def main():
    """Main entry point"""
    server = MemoryMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
