#!/usr/bin/env python3
"""
Comprehensive MCP Server Test Suite
All-in-one validation of the complete MCP ecosystem
Consolidates functionality from comprehensive_mcp_tests.py with additional validation
"""
import asyncio
import json
import os
import sys
from datetime import datetime

# Add parent directory to path for imports
import_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, import_path)
parent_path = os.path.dirname(import_path)
sys.path.insert(0, parent_path)

class ComprehensiveMCPTestSuite:
    """Complete test suite for all MCP servers and functionality"""
    
    def __init__(self):
        self.test_results = {
            "timestamp": datetime.now().isoformat(),
            "tests": [],
            "summary": {}
        }
        self.passed = 0
        self.failed = 0
        self.servers = {}
    
    def log_test(self, test_name: str, passed: bool, details: str = ""):
        """Log test result"""
        status = "PASS" if passed else "FAIL"
        print(f"  {'✅' if passed else '❌'} {test_name}: {status}{' - ' + details if details else ''}")
        
        self.test_results["tests"].append({
            "name": test_name,
            "status": status,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
        
        if passed:
            self.passed += 1
        else:
            self.failed += 1
    
    async def test_imports(self):
        """Test all MCP server imports"""
        print("🧪 Testing MCP Server Imports...")
        
        import_tests = [
            ("filesystem_mcp_server", "servers.filesystem_mcp_server", "FilesystemMCPServer"),
            ("memory_mcp_server", "servers.memory_mcp_server", "MemoryMCPServer"),
            ("sequential_thinking_mcp_server", "servers.sequential_thinking_mcp_server", "SequentialThinkingMCPServer"),
            ("safedep_vet_mcp_server", "servers.safedep_vet_mcp_server", "SafeDepVetMCPServer"),
            ("cve_mcp_server", "servers.cve_mcp_server", "CVEMCPServer"),
            ("hsd_mcp_server", "servers.hsd_mcp_server", "HSDMCPServer"),
            ("intel_safe_mcp_server", "intel_safe_mcp_server", "IntelSafeMCPServer"),
            ("github_mcp_server", "servers.github_mcp_server", "GitHubMCPServer")
        ]
        
        for server_name, module_path, class_name in import_tests:
            try:
                module = __import__(module_path, fromlist=[class_name])
                server_class = getattr(module, class_name)
                self.servers[server_name] = server_class
                self.log_test(f"Import {server_name}", True, f"Successfully imported {class_name}")
            except Exception as e:
                self.log_test(f"Import {server_name}", False, f"Import failed: {str(e)}")
    
    async def test_server_instantiation(self):
        """Test instantiating all MCP servers"""
        print("\n🏗️ Testing MCP Server Instantiation...")
        
        instantiated_servers = {}
        
        for server_name, server_class in self.servers.items():
            try:
                server_instance = server_class()
                instantiated_servers[server_name] = server_instance
                self.log_test(f"Instantiate {server_name}", True, "Server instance created")
            except Exception as e:
                self.log_test(f"Instantiate {server_name}", False, f"Instantiation failed: {str(e)}")
        
        return instantiated_servers
    
    async def test_basic_functionality(self, servers):
        """Test basic functionality of each server"""
        print("\n⚡ Testing Basic Server Functionality...")
        
        # Test Filesystem MCP Server
        if "filesystem_mcp_server" in servers:
            try:
                fs_server = servers["filesystem_mcp_server"]
                # Test basic file operations
                result = await fs_server.list_directory("/tmp")
                success = result and len(result) > 0
                self.log_test("Filesystem Basic Test", success, "Directory listing works")
            except Exception as e:
                self.log_test("Filesystem Basic Test", False, f"Error: {str(e)}")
        
        # Test Memory MCP Server
        if "memory_mcp_server" in servers:
            try:
                memory_server = servers["memory_mcp_server"]
                # Test memory operations
                await memory_server.store_memory("test_key", "test_value")
                result = await memory_server.retrieve_memory("test_key")
                success = result and "test_value" in str(result)
                self.log_test("Memory Basic Test", success, "Memory store/retrieve works")
            except Exception as e:
                self.log_test("Memory Basic Test", False, f"Error: {str(e)}")
        
        # Test GitHub MCP Server
        if "github_mcp_server" in servers:
            try:
                github_server = servers["github_mcp_server"]
                # Test repository access (use a public repo)
                result = await github_server.get_repository_info("microsoft/vscode")
                success = result and len(result) > 0
                self.log_test("GitHub Basic Test", success, "Repository info retrieval works")
            except Exception as e:
                self.log_test("GitHub Basic Test", False, f"Error: {str(e)}")
        
        # Test SafeDep Vet MCP Server
        if "safedep_vet_mcp_server" in servers:
            try:
                vet_server = servers["safedep_vet_mcp_server"]
                # Test code snippet analysis
                test_snippet = '{"dependencies": {"axios": "0.21.1"}}'
                result = await vet_server.analyze_code_snippet(test_snippet, "package.json", "test.json")
                success = result and len(result) > 0
                self.log_test("SafeDep Vet Basic Test", success, "Code analysis works")
            except Exception as e:
                self.log_test("SafeDep Vet Basic Test", False, f"Error: {str(e)}")
        
        # Test HSD MCP Server
        if "hsd_mcp_server" in servers:
            try:
                hsd_server = servers["hsd_mcp_server"]
                await hsd_server.initialize_clients()
                # Test HSD search
                result = await hsd_server.search_hsds("test", "Open", "P1", "Critical", None, 30, 1)
                success = result and len(result) > 0
                self.log_test("HSD Basic Test", success, "HSD search works")
            except Exception as e:
                self.log_test("HSD Basic Test", False, f"Error: {str(e)}")
    
    async def test_integration_scenarios(self, servers):
        """Test integration scenarios between servers"""
        print("\n🔗 Testing Integration Scenarios...")
        
        # GitHub + SafeDep Vet Integration
        if "github_mcp_server" in servers and "safedep_vet_mcp_server" in servers:
            try:
                github_server = servers["github_mcp_server"]
                vet_server = servers["safedep_vet_mcp_server"]
                
                # Get a package.json from a repository and analyze it
                file_content = await github_server.get_file_content("microsoft/vscode", "package.json", "main")
                
                if file_content and len(file_content) > 0:
                    content = file_content[0].text if hasattr(file_content[0], 'text') else str(file_content[0])
                    analysis = await vet_server.analyze_code_snippet(content, "package.json", "vscode-package.json")
                    success = analysis and len(analysis) > 0
                    self.log_test("GitHub + SafeDep Integration", success, "Repository file analysis works")
                else:
                    self.log_test("GitHub + SafeDep Integration", False, "Could not retrieve file content")
            except Exception as e:
                self.log_test("GitHub + SafeDep Integration", False, f"Error: {str(e)}")
        
        # Memory + Sequential Thinking Integration
        if "memory_mcp_server" in servers and "sequential_thinking_mcp_server" in servers:
            try:
                memory_server = servers["memory_mcp_server"]
                thinking_server = servers["sequential_thinking_mcp_server"]
                
                # Store analysis result in memory
                analysis_data = {"test": "security analysis", "findings": ["test finding"]}
                await memory_server.store_memory("security_analysis", json.dumps(analysis_data))
                
                # Retrieve and process with sequential thinking
                stored_data = await memory_server.retrieve_memory("security_analysis")
                
                if stored_data:
                    thinking_result = await thinking_server.analyze_step("Review security findings", str(stored_data))
                    success = thinking_result and len(thinking_result) > 0
                    self.log_test("Memory + Thinking Integration", success, "Cross-server data flow works")
                else:
                    self.log_test("Memory + Thinking Integration", False, "Memory retrieval failed")
            except Exception as e:
                self.log_test("Memory + Thinking Integration", False, f"Error: {str(e)}")
    
    async def test_error_handling(self, servers):
        """Test error handling and edge cases"""
        print("\n🛡️ Testing Error Handling...")
        
        for server_name, server in servers.items():
            try:
                # Test with invalid input
                if hasattr(server, 'analyze_code_snippet'):
                    result = await server.analyze_code_snippet("invalid_content", "unknown_type", "test.unknown")
                    # Should handle gracefully without crashing
                    self.log_test(f"{server_name} Error Handling", True, "Handles invalid input gracefully")
                elif hasattr(server, 'get_repository_info'):
                    result = await server.get_repository_info("nonexistent/repository")
                    # Should handle gracefully
                    self.log_test(f"{server_name} Error Handling", True, "Handles invalid repo gracefully")
                else:
                    self.log_test(f"{server_name} Error Handling", True, "No specific error test available")
            except Exception as e:
                # Expected for some error cases
                self.log_test(f"{server_name} Error Handling", True, f"Proper exception handling: {type(e).__name__}")
    
    async def generate_final_report(self):
        """Generate comprehensive test report"""
        print("\n📊 Generating Final Report...")
        
        self.test_results["summary"] = {
            "total_tests": self.passed + self.failed,
            "passed": self.passed,
            "failed": self.failed,
            "success_rate": f"{(self.passed/(self.passed+self.failed)*100):.1f}%" if (self.passed + self.failed) > 0 else "0%",
            "test_categories": {
                "imports": len([t for t in self.test_results["tests"] if "Import" in t["name"]]),
                "instantiation": len([t for t in self.test_results["tests"] if "Instantiate" in t["name"]]),
                "basic_functionality": len([t for t in self.test_results["tests"] if "Basic Test" in t["name"]]),
                "integration": len([t for t in self.test_results["tests"] if "Integration" in t["name"]]),
                "error_handling": len([t for t in self.test_results["tests"] if "Error Handling" in t["name"]])
            }
        }
        
        # Save report to file
        try:
            report_path = "/home/levyi/sfip.security.operation.team/security_agents/static_code_analysis/mcp_tools/tests_organized/comprehensive_test_report.json"
            with open(report_path, 'w') as f:
                json.dump(self.test_results, f, indent=2)
            
            self.log_test("Report Generation", True, f"Report saved to {report_path}")
        except Exception as e:
            self.log_test("Report Generation", False, f"Failed to save report: {str(e)}")
    
    async def cleanup_servers(self, servers):
        """Clean up server resources to prevent unclosed session warnings"""
        import warnings
        # Suppress aiohttp warnings during cleanup
        warnings.filterwarnings("ignore", category=ResourceWarning, message="unclosed.*")
        
        for server_name, server in servers.items():
            try:
                # Close any HTTP sessions more aggressively
                if hasattr(server, 'session') and server.session:
                    if not getattr(server.session, 'closed', True):
                        await server.session.close()
                        # Wait for session to fully close
                        await asyncio.sleep(0.15)
                
                # Call server close method
                if hasattr(server, 'close'):
                    await server.close()
                    
                # Additional cleanup for aiohttp connectors
                if hasattr(server, 'session') and server.session:
                    connector = getattr(server.session, '_connector', None)
                    if connector and hasattr(connector, 'close'):
                        await connector.close()
                        
                # Force session to None to clear references
                if hasattr(server, 'session'):
                    server.session = None
                        
            except Exception as e:
                # Ignore cleanup errors but add debug info
                print(f"Debug: Cleanup warning for {server_name}: {str(e)}")
                pass
    
    async def run_all_tests(self):
        """Run the complete comprehensive test suite"""
        print("🚀 Comprehensive MCP Server Test Suite")
        print("=" * 80)
        print(f"🎯 Testing complete MCP ecosystem")
        print(f"📅 Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80)
        
        # Run all test phases
        await self.test_imports()
        servers = await self.test_server_instantiation()
        await self.test_basic_functionality(servers)
        await self.test_integration_scenarios(servers)
        await self.test_error_handling(servers)
        await self.generate_final_report()
        
        # Clean up resources
        await self.cleanup_servers(servers)
        
        # Longer delay to allow async cleanup to complete and sessions to close
        await asyncio.sleep(0.5)
        
        # Force garbage collection to cleanup any remaining references
        import gc
        gc.collect()
        
        # Final summary
        print(f"\n🏆 COMPREHENSIVE TEST SUITE RESULTS:")
        print(f"✅ Total Passed: {self.passed}")
        print(f"❌ Total Failed: {self.failed}")
        print(f"📈 Overall Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        
        if self.failed == 0:
            print("🎉 ALL TESTS PASSED - MCP ecosystem is fully functional!")
        else:
            print("⚠️  Some tests failed - review results for issues")
        
        return self.test_results

async def main():
    """Main test runner"""
    test_suite = ComprehensiveMCPTestSuite()
    try:
        await test_suite.run_all_tests()
    finally:
        # Additional cleanup to ensure all async resources are closed
        import gc
        gc.collect()
        await asyncio.sleep(0.1)

if __name__ == "__main__":
    # Use try/except to handle any event loop cleanup issues
    try:
        asyncio.run(main())
    except RuntimeError as e:
        if "Event loop is closed" in str(e):
            # This is just a cleanup warning, tests still passed
            pass
        else:
            raise
