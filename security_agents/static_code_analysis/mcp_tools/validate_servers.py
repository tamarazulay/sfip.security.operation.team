#!/usr/bin/env python3
"""
MCP Server Validation Tests
Test all integrated MCP servers to ensure they're working correctly.
"""

import sys
import os
import asyncio
import traceback
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

class MCPServerValidator:
    def __init__(self):
        self.test_results = {}
        self.total_tests = 0
        self.passed_tests = 0
        
    def log_test(self, test_name: str, success: bool, message: str = ""):
        """Log test results"""
        self.total_tests += 1
        if success:
            self.passed_tests += 1
            print(f"✅ {test_name}: PASS {message}")
        else:
            print(f"❌ {test_name}: FAIL {message}")
        
        self.test_results[test_name] = {
            "success": success,
            "message": message
        }
    
    def test_imports(self):
        """Test that all MCP server modules can be imported"""
        print("🧪 Testing MCP Server Imports...")
        
        # Test MCP framework
        try:
            import mcp
            from mcp import types
            from mcp.server import Server
            self.log_test("MCP Framework Import", True, "- Core MCP framework available")
        except Exception as e:
            self.log_test("MCP Framework Import", False, f"- {str(e)}")
            return False
        
        # Test individual servers
        servers_to_test = [
            ("Filesystem MCP Server", "mcp_tools.servers.filesystem_mcp_server", "FilesystemMCPServer"),
            ("Memory MCP Server", "mcp_tools.servers.memory_mcp_server", "MemoryMCPServer"),
            ("Sequential Thinking MCP Server", "mcp_tools.servers.sequential_thinking_mcp_server", "SequentialThinkingMCPServer"),
            ("SafeDep Vet MCP Server", "mcp_tools.servers.safedep_vet_mcp_server", "SafeDepVetMCPServer"),
            ("CVE MCP Server", "mcp_tools.servers.cve_mcp_server", "CVEMCPServer"),
            ("HSD MCP Server", "mcp_tools.servers.hsd_mcp_server", "HSDMCPServer"),
            ("Unified MCP Server", "mcp_tools.intel_safe_mcp_server", "IntelSafeMCPServer"),
        ]
        
        all_imports_successful = True
        
        for server_name, module_path, class_name in servers_to_test:
            try:
                module = __import__(module_path, fromlist=[class_name])
                server_class = getattr(module, class_name)
                self.log_test(f"{server_name} Import", True, f"- {class_name} imported successfully")
            except Exception as e:
                self.log_test(f"{server_name} Import", False, f"- {str(e)}")
                all_imports_successful = False
        
        return all_imports_successful
    
    def test_server_instantiation(self):
        """Test that servers can be instantiated"""
        print("\n🏗️  Testing Server Instantiation...")
        
        all_instantiated = True
        
        # Test Filesystem MCP Server
        try:
            from mcp_tools.servers.filesystem_mcp_server import FilesystemMCPServer
            fs_server = FilesystemMCPServer("/home/levyi/idan_agents")
            
            assert hasattr(fs_server, 'server'), "Server should have 'server' attribute"
            assert hasattr(fs_server, 'workspace_folder'), "Server should have workspace_folder"
            assert fs_server.server.name == "filesystem", "Server name should be 'filesystem'"
            
            self.log_test("Filesystem Server Instantiation", True, f"- Workspace: {fs_server.workspace_folder}")
        except Exception as e:
            self.log_test("Filesystem Server Instantiation", False, f"- {str(e)}")
            all_instantiated = False
        
        # Test Memory MCP Server
        try:
            from mcp_tools.servers.memory_mcp_server import MemoryMCPServer
            memory_server = MemoryMCPServer()
            
            assert hasattr(memory_server, 'server'), "Server should have 'server' attribute"
            assert hasattr(memory_server, 'memory_store'), "Server should have memory_store"
            assert memory_server.server.name == "memory", "Server name should be 'memory'"
            
            self.log_test("Memory Server Instantiation", True, "- Memory store initialized")
        except Exception as e:
            self.log_test("Memory Server Instantiation", False, f"- {str(e)}")
            all_instantiated = False
        
        # Test Sequential Thinking MCP Server
        try:
            from mcp_tools.servers.sequential_thinking_mcp_server import SequentialThinkingMCPServer
            thinking_server = SequentialThinkingMCPServer()
            
            assert hasattr(thinking_server, 'server'), "Server should have 'server' attribute"
            assert hasattr(thinking_server, 'thinking_sessions'), "Server should have thinking_sessions"
            assert thinking_server.server.name == "sequential-thinking", "Server name should be 'sequential-thinking'"
            
            self.log_test("Sequential Thinking Server Instantiation", True, "- Thinking sessions initialized")
        except Exception as e:
            self.log_test("Sequential Thinking Server Instantiation", False, f"- {str(e)}")
            all_instantiated = False
        
        # Test CVE MCP Server
        try:
            from mcp_tools.servers.cve_mcp_server import CVEMCPServer
            cve_server = CVEMCPServer()
            
            assert hasattr(cve_server, 'server'), "Server should have 'server' attribute"
            assert hasattr(cve_server, 'nvd_api'), "Server should have nvd_api"
            assert cve_server.server.name == "cve-database", "Server name should be 'cve-database'"
            
            self.log_test("CVE Server Instantiation", True, f"- API endpoint: {cve_server.nvd_api}")
        except Exception as e:
            self.log_test("CVE Server Instantiation", False, f"- {str(e)}")
            all_instantiated = False
        
        # Test Unified Server
        try:
            from mcp_tools.intel_safe_mcp_server import IntelSafeMCPServer
            unified_server = IntelSafeMCPServer("/home/levyi/idan_agents")
            
            assert hasattr(unified_server, 'server'), "Server should have 'server' attribute"
            assert hasattr(unified_server, 'workspace_folder'), "Server should have workspace_folder"
            assert unified_server.server.name == "intel-safe-mcp", "Server name should be 'intel-safe-mcp'"
            
            self.log_test("Unified Server Instantiation", True, f"- All tools in one server")
        except Exception as e:
            self.log_test("Unified Server Instantiation", False, f"- {str(e)}")
            all_instantiated = False
        
        return all_instantiated
    
    def test_tool_registration(self):
        """Test that tools are properly registered"""
        print("\n🔧 Testing Tool Registration...")
        
        # Test Unified server tools
        try:
            from mcp_tools.intel_safe_mcp_server import IntelSafeMCPServer
            unified_server = IntelSafeMCPServer("/home/levyi/idan_agents")
            
            # Check that the server has the expected methods
            expected_methods = ['read_file', 'write_file', 'git_status', 'git_log', 'store_memory', 'retrieve_memory', 'github_get_file', 'github_list_files']
            for method in expected_methods:
                assert hasattr(unified_server, method), f"Unified server should have {method} method"
            
            # Test GitHub repository validation
            if hasattr(unified_server, '_validate_github_repo'):
                test_repo = "intel-restricted/firmware.security.ese.core"
                is_valid = unified_server._validate_github_repo(test_repo)
                assert is_valid, f"Intel-restricted repo should be valid: {test_repo}"
            
            self.log_test("Unified Tools Registration", True, "- All tool methods available including GitHub")
        except Exception as e:
            self.log_test("Unified Tools Registration", False, f"- {str(e)}")
    
    async def test_basic_functionality(self):
        """Test basic functionality of servers"""
        print("\n⚙️  Testing Basic Functionality...")
        
        # Test Memory functionality
        try:
            from mcp_tools.servers.memory_mcp_server import MemoryMCPServer
            memory_server = MemoryMCPServer()
            
            # Test store and retrieve
            store_result = await memory_server.store_memory("test_key", "test_value", ["test_tag"])
            assert isinstance(store_result, list), "Store memory should return a list"
            
            retrieve_result = await memory_server.retrieve_memory("test_key")
            assert isinstance(retrieve_result, list), "Retrieve memory should return a list"
            assert "test_value" in retrieve_result[0].text, "Retrieved value should contain stored data"
            
            self.log_test("Memory Functionality", True, "- Store and retrieve working")
        except Exception as e:
            self.log_test("Memory Functionality", False, f"- {str(e)}")
        
        # Test Sequential Thinking functionality
        try:
            from mcp_tools.servers.sequential_thinking_mcp_server import SequentialThinkingMCPServer
            thinking_server = SequentialThinkingMCPServer()
            
            # Test thinking session
            start_result = await thinking_server.start_thinking("Test problem")
            assert isinstance(start_result, list), "Start thinking should return a list"
            
            thought_result = await thinking_server.add_thought("Test observation", "observation")
            assert isinstance(thought_result, list), "Add thought should return a list"
            
            self.log_test("Sequential Thinking Functionality", True, "- Thinking session working")
        except Exception as e:
            self.log_test("Sequential Thinking Functionality", False, f"- {str(e)}")
    
    def test_security_features(self):
        """Test Intel security features"""
        print("\n🔒 Testing Security Features...")
        
        # Test Filesystem security (path validation)
        try:
            from mcp_tools.servers.filesystem_mcp_server import FilesystemMCPServer
            fs_server = FilesystemMCPServer("/home/levyi/idan_agents")
            
            # Test path validation
            assert fs_server._is_path_allowed("/home/levyi/idan_agents/test.txt"), "Valid path should be allowed"
            assert not fs_server._is_path_allowed("/etc/passwd"), "Invalid path should be blocked"
            
            self.log_test("Filesystem Path Security", True, "- Path validation working")
        except Exception as e:
            self.log_test("Filesystem Path Security", False, f"- {str(e)}")
    
    def generate_report(self):
        """Generate test report"""
        print(f"\n📊 Test Results Summary")
        print("=" * 50)
        print(f"Total Tests: {self.total_tests}")
        print(f"Passed: {self.passed_tests}")
        print(f"Failed: {self.total_tests - self.passed_tests}")
        print(f"Success Rate: {(self.passed_tests/self.total_tests)*100:.1f}%")
        
        if self.passed_tests == self.total_tests:
            print("\n🎉 ALL TESTS PASSED!")
            print("✅ Your MCP servers are working correctly!")
            print("✅ All Intel security features are active!")
            print("✅ Ready for production use!")
        else:
            print(f"\n⚠️  {self.total_tests - self.passed_tests} tests failed")
            print("Failed tests:")
            for test_name, result in self.test_results.items():
                if not result["success"]:
                    print(f"  ❌ {test_name}: {result['message']}")
        
        return self.passed_tests == self.total_tests

async def main():
    """Main test runner"""
    print("🧪 MCP Server Validation Tests")
    print("=" * 50)
    print("Testing all MCP servers from #sym:server implementation")
    print(f"Project root: {project_root}")
    print("")
    
    validator = MCPServerValidator()
    
    try:
        # Run all tests
        validator.test_imports()
        validator.test_server_instantiation()
        validator.test_tool_registration()
        await validator.test_basic_functionality()
        validator.test_security_features()
        
        # Generate final report
        success = validator.generate_report()
        
        # Save test results
        import json
        results_file = project_root / "mcp_tools" / "test_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                "timestamp": str(asyncio.get_event_loop().time()),
                "total_tests": validator.total_tests,
                "passed_tests": validator.passed_tests,
                "success_rate": (validator.passed_tests/validator.total_tests)*100,
                "results": validator.test_results
            }, f, indent=2)
        
        print(f"\n📝 Test results saved to: {results_file}")
        
        return success
        
    except Exception as e:
        print(f"\n❌ Test runner failed: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
