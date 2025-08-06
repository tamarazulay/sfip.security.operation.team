#!/usr/bin/env python3
"""
Unified MCP Server Registry - All Intel-Safe MCP Servers
Manages and provides access to all local MCP servers for secure code analysis.
"""

import asyncio
import json
import sys
import importlib.util
from typing import List, Dict, Any, Optional
from pathlib import Path

# Import all local MCP servers
from mcp_tools.servers.filesystem_mcp_server import FilesystemMCPServer
from mcp_tools.servers.memory_mcp_server import MemoryMCPServer
from mcp_tools.servers.sequential_thinking_mcp_server import SequentialThinkingMCPServer
from mcp_tools.servers.safedep_vet_mcp_server import SafeDepVetMCPServer
from mcp_tools.servers.hsd_mcp_server import HSDMCPServer
from mcp_tools.servers.cve_mcp_server import CVEMCPServer

class MCPServerRegistry:
    """Registry for all available MCP servers"""
    
    def __init__(self, workspace_folder: str = None):
        self.workspace_folder = workspace_folder or str(Path.cwd())
        self.servers = {}
        self.server_configs = {
            "filesystem": {
                "class": FilesystemMCPServer,
                "description": "File operations and workspace management",
                "intel_safe": True,
                "args": [self.workspace_folder]
            },
            "memory": {
                "class": MemoryMCPServer,
                "description": "In-memory storage and retrieval",
                "intel_safe": True,
                "args": []
            },
            "sequential-thinking": {
                "class": SequentialThinkingMCPServer,
                "description": "Structured thinking and analysis tools",
                "intel_safe": True,
                "args": []
            },
            "safedep-vet": {
                "class": SafeDepVetMCPServer,
                "description": "Offline vulnerability scanning",
                "intel_safe": True,
                "args": []
            },
            "hsd": {
                "class": HSDMCPServer,
                "description": "Hardware Security Database integration",
                "intel_safe": True,
                "args": []
            },
            "cve": {
                "class": CVEMCPServer,
                "description": "CVE database analysis",
                "intel_safe": True,
                "args": []
            }
        }
    
    def list_available_servers(self) -> Dict[str, Dict[str, Any]]:
        """List all available MCP servers"""
        return {
            name: {
                "description": config["description"],
                "intel_safe": config["intel_safe"],
                "status": "available"
            }
            for name, config in self.server_configs.items()
        }
    
    def get_server(self, server_name: str) -> Optional[Any]:
        """Get a specific MCP server instance"""
        if server_name not in self.server_configs:
            raise ValueError(f"Unknown server: {server_name}")
        
        if server_name not in self.servers:
            config = self.server_configs[server_name]
            server_class = config["class"]
            args = config["args"]
            self.servers[server_name] = server_class(*args)
        
        return self.servers[server_name]
    
    async def run_server(self, server_name: str):
        """Run a specific MCP server"""
        server = self.get_server(server_name)
        await server.run()
    
    def generate_vscode_config(self) -> Dict[str, Any]:
        """Generate VS Code MCP configuration"""
        base_path = Path(__file__).parent
        
        config = {
            "mcpServers": {}
        }
        
        for server_name, server_config in self.server_configs.items():
            if server_config["intel_safe"]:
                server_path = base_path / "servers" / f"{server_name.replace('-', '_')}_mcp_server.py"
                
                config["mcpServers"][server_name] = {
                    "command": sys.executable,
                    "args": [str(server_path), self.workspace_folder] if server_config["args"] else [str(server_path)],
                    "env": {
                        "PYTHONPATH": str(base_path.parent),
                        "MCP_OFFLINE_MODE": "true",
                        "INTEL_SAFE_MODE": "true"
                    }
                }
        
        return config
    
    def save_vscode_config(self, config_path: str = None):
        """Save VS Code MCP configuration to file"""
        if config_path is None:
            config_path = Path(self.workspace_folder) / ".vscode" / "settings.json"
        
        config_path = Path(config_path)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing settings if they exist
        existing_settings = {}
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    existing_settings = json.load(f)
            except:
                pass
        
        # Update with MCP configuration
        mcp_config = self.generate_vscode_config()
        existing_settings.update(mcp_config)
        
        # Save updated settings
        with open(config_path, 'w') as f:
            json.dump(existing_settings, f, indent=2)
        
        print(f"✅ VS Code MCP configuration saved to: {config_path}")
    
    def generate_documentation(self) -> str:
        """Generate documentation for all servers"""
        doc = "# Intel-Safe MCP Servers Documentation\n\n"
        doc += "## Available Servers\n\n"
        
        for server_name, config in self.server_configs.items():
            if config["intel_safe"]:
                doc += f"### {server_name}\n"
                doc += f"**Description:** {config['description']}\n"
                doc += f"**Intel Safe:** ✅ Yes\n"
                doc += f"**Local Processing:** ✅ Yes\n"
                doc += f"**External Connectivity:** ❌ None\n\n"
        
        doc += "## Usage\n\n"
        doc += "```python\n"
        doc += "from mcp_tools.server import MCPServerRegistry\n\n"
        doc += "# Initialize registry\n"
        doc += "registry = MCPServerRegistry('/path/to/workspace')\n\n"
        doc += "# List available servers\n"
        doc += "servers = registry.list_available_servers()\n\n"
        doc += "# Run a specific server\n"
        doc += "await registry.run_server('filesystem')\n\n"
        doc += "# Generate VS Code configuration\n"
        doc += "registry.save_vscode_config()\n"
        doc += "```\n\n"
        
        doc += "## Security Features\n\n"
        doc += "- ✅ All servers run locally\n"
        doc += "- ✅ No external API calls\n"
        doc += "- ✅ No data transmission outside workspace\n"
        doc += "- ✅ Intel security compliant\n"
        doc += "- ✅ Offline operation mode\n"
        doc += "- ✅ Access control and path validation\n\n"
        
        doc += "## Installation\n\n"
        doc += "All MCP servers are included in your codebase under `mcp_tools/servers/`.\n"
        doc += "No external installations required.\n\n"
        
        return doc

async def main():
    """Main entry point for running specific servers"""
    if len(sys.argv) < 2:
        print("Usage: python server.py <server_name> [workspace_path]")
        print("\nAvailable servers:")
        registry = MCPServerRegistry()
        for name, info in registry.list_available_servers().items():
            print(f"  - {name}: {info['description']}")
        return
    
    server_name = sys.argv[1]
    workspace = sys.argv[2] if len(sys.argv) > 2 else None
    
    registry = MCPServerRegistry(workspace)
    
    try:
        print(f"🚀 Starting {server_name} MCP server...")
        await registry.run_server(server_name)
    except KeyboardInterrupt:
        print(f"\n✅ {server_name} MCP server stopped")
    except Exception as e:
        print(f"❌ Error running {server_name}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
