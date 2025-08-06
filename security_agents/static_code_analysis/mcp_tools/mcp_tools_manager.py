#!/usr/bin/env python3
"""
MCP Tools Manager
Main entry point for managing all MCP tools in the system.
"""

import asyncio
import subprocess
import sys
from pathlib import Path

class MCPToolsManager:
    """Manager for all MCP tools in the system."""
    
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.servers_dir = self.base_dir / "servers"
        self.configs_dir = self.base_dir / "configs"
        self.tests_dir = self.base_dir / "tests"
        
    def list_servers(self):
        """List all available MCP servers."""
        servers = list(self.servers_dir.glob("*_mcp_server.py"))
        print("Available MCP Servers:")
        for server in servers:
            print(f"  - {server.stem}")
        return servers
    
    def run_server(self, server_name: str):
        """Run a specific MCP server."""
        server_path = self.servers_dir / f"{server_name}_mcp_server.py"
        if not server_path.exists():
            print(f"Error: Server '{server_name}' not found")
            return False
        
        print(f"Starting {server_name} MCP server...")
        try:
            subprocess.run([sys.executable, str(server_path)], check=True)
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error running server: {e}")
            return False
    
    def run_tests(self, test_name: str = None):
        """Run tests for MCP tools."""
        if test_name:
            test_path = self.tests_dir / f"test_{test_name}.py"
            if not test_path.exists():
                print(f"Error: Test '{test_name}' not found")
                return False
            test_files = [test_path]
        else:
            test_files = list(self.tests_dir.glob("test_*.py"))
        
        print("Running MCP tool tests...")
        for test_file in test_files:
            print(f"  Running {test_file.name}...")
            try:
                subprocess.run([sys.executable, str(test_file)], check=True)
            except subprocess.CalledProcessError as e:
                print(f"  Error in {test_file.name}: {e}")
                return False
        
        print("All tests completed successfully!")
        return True

def main():
    """Main entry point."""
    manager = MCPToolsManager()
    
    if len(sys.argv) < 2:
        print("MCP Tools Manager")
        print("Usage:")
        print("  python mcp_tools_manager.py list        - List all servers")
        print("  python mcp_tools_manager.py run <name>  - Run specific server")
        print("  python mcp_tools_manager.py test [name] - Run tests")
        print("")
        manager.list_servers()
        return
    
    command = sys.argv[1]
    
    if command == "list":
        manager.list_servers()
    elif command == "run":
        if len(sys.argv) < 3:
            print("Error: Server name required")
            return
        server_name = sys.argv[2]
        manager.run_server(server_name)
    elif command == "test":
        test_name = sys.argv[2] if len(sys.argv) > 2 else None
        manager.run_tests(test_name)
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main()
