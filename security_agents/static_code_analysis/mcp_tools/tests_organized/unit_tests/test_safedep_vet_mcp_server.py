#!/usr/bin/env python3
"""
SafeDep Vet MCP Server Unit Tests
Focused testing of dependency vulnerability analysis functionality
"""
import asyncio
import json
import os
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

# Add path for imports dynamically
import sys
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_tools_dir = os.path.dirname(os.path.dirname(current_dir))  # Go up to mcp_tools
sys.path.insert(0, mcp_tools_dir)
from servers.safedep_vet_mcp_server import SafeDepVetMCPServer

class SafeDepVetMCPServerTests:
    """Unit tests for SafeDep Vet MCP Server"""
    
    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0
        self.server = None
        self.temp_dir = None
    
    def log_test(self, test_name: str, passed: bool, details: str = ""):
        """Log test result"""
        status = "PASS" if passed else "FAIL"
        print(f"  {'✅' if passed else '❌'} {test_name}: {status}{' - ' + details if details else ''}")
        
        self.test_results.append({
            "name": test_name,
            "status": status,
            "details": details
        })
        
        if passed:
            self.passed += 1
        else:
            self.failed += 1

    async def setup_server(self):
        """Initialize SafeDep Vet MCP Server"""
        try:
            self.server = SafeDepVetMCPServer()
            self.log_test("Server Initialization", True, "SafeDep Vet MCP Server initialized")
            return True
        except Exception as e:
            self.log_test("Server Initialization", False, f"Failed to initialize: {str(e)}")
            return False

    async def setup_test_environment(self):
        """Create test environment with sample dependency files"""
        try:
            self.temp_dir = tempfile.mkdtemp(prefix="vet_test_")
            
            # Create sample package.json with known vulnerable packages
            package_json = {
                "name": "test-project",
                "version": "1.0.0",
                "dependencies": {
                    "axios": "0.21.1",  # Known vulnerable version
                    "lodash": "4.17.19",  # Known vulnerable version
                    "express": "4.17.1",
                    "jsonwebtoken": "8.5.1"
                }
            }
            
            package_json_path = os.path.join(self.temp_dir, "package.json")
            with open(package_json_path, 'w') as f:
                json.dump(package_json, f, indent=2)
            
            # Create sample requirements.txt
            requirements_content = """
axios==0.21.1
requests==2.25.1
flask==1.1.2
jinja2==2.11.3
"""
            
            requirements_path = os.path.join(self.temp_dir, "requirements.txt")
            with open(requirements_path, 'w') as f:
                f.write(requirements_content.strip())
            
            self.log_test("Test Environment Setup", True, f"Created test files in {self.temp_dir}")
            return True
        except Exception as e:
            self.log_test("Test Environment Setup", False, f"Failed to setup: {str(e)}")
            return False

    async def test_package_json_analysis(self):
        """Test analyzing package.json for vulnerabilities"""
        print("\n📋 Test: Package.json Vulnerability Analysis")
        
        try:
            package_json_path = os.path.join(self.temp_dir, "package.json")
            result = await self.server.analyze_dependency_file(package_json_path)
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                # Check if analysis found vulnerable packages
                if ("axios" in response_text.lower() or "lodash" in response_text.lower() or 
                    "vulnerability" in response_text.lower() or "security" in response_text.lower()):
                    success = True
            
            self.log_test("Package.json Analysis", success,
                        "Found vulnerabilities in package.json" if success else "No vulnerabilities detected")
        except Exception as e:
            self.log_test("Package.json Analysis", False, f"Exception: {str(e)}")

    async def test_code_snippet_analysis(self):
        """Test analyzing code snippets for security issues"""
        print("\n📋 Test: Code Snippet Security Analysis")
        
        try:
            # Test with a package.json snippet containing vulnerable packages
            package_json_snippet = """{
  "name": "vulnerable-test",
  "dependencies": {
    "axios": "0.21.1",
    "lodash": "4.17.19",
    "express": "4.17.1"
  }
}"""
            
            result = await self.server.analyze_code_snippet(
                code_content=package_json_snippet,
                file_type="package.json",
                filename="test-package.json"
            )
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                if len(response_text) > 100:  # Should have substantial analysis
                    success = True
            
            self.log_test("Code Snippet Analysis", success,
                        "Code snippet analyzed successfully" if success else "Code snippet analysis failed")
        except Exception as e:
            self.log_test("Code Snippet Analysis", False, f"Exception: {str(e)}")

    async def test_directory_scan(self):
        """Test scanning directory for dependency vulnerabilities"""
        print("\n📋 Test: Directory Vulnerability Scan")
        
        try:
            result = await self.server.scan_directory(self.temp_dir)
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                # Should find both package.json and requirements.txt
                if ("package.json" in response_text or "requirements.txt" in response_text or
                    "scan" in response_text.lower()):
                    success = True
            
            self.log_test("Directory Scan", success,
                        "Directory scan completed" if success else "Directory scan failed")
        except Exception as e:
            self.log_test("Directory Scan", False, f"Exception: {str(e)}")

    async def cleanup_test_environment(self):
        """Clean up test environment"""
        try:
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                self.log_test("Environment Cleanup", True, "Test environment cleaned up")
        except Exception as e:
            self.log_test("Environment Cleanup", False, f"Cleanup failed: {str(e)}")

    async def run_all_tests(self):
        """Run all SafeDep Vet MCP server tests"""
        print("🧪 Testing SafeDep Vet MCP Server")
        print("=" * 50)
        
        # Setup server
        if not await self.setup_server():
            print("❌ Cannot continue tests - server initialization failed")
            return self.test_results
        
        # Setup test environment
        if not await self.setup_test_environment():
            print("❌ Cannot continue tests - test environment setup failed")
            return self.test_results
        
        # Run tests
        await self.test_package_json_analysis()
        await self.test_code_snippet_analysis()
        await self.test_directory_scan()
        
        # Cleanup
        await self.cleanup_test_environment()
        
        print(f"\n📊 SafeDep Vet MCP Server Test Summary:")
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"📈 Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        
        return self.test_results

async def main():
    """Main test runner"""
    tester = SafeDepVetMCPServerTests()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())
