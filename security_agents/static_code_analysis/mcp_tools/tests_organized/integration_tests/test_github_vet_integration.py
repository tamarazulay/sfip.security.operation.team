#!/usr/bin/env python3
"""
GitHub + SafeDep Vet Integration Tests
Tests the integration between GitHub MCP Server and SafeDep Vet for repository analysis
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
from servers.github_mcp_server import GitHubMCPServer
from servers.safedep_vet_mcp_server import SafeDepVetMCPServer

class GitHubVetIntegrationTests:
    """Integration tests for GitHub + SafeDep Vet MCP Servers"""
    
    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0
        self.github_server = None
        self.vet_server = None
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

    async def setup_servers(self):
        """Initialize both MCP servers"""
        try:
            self.github_server = GitHubMCPServer()
            self.vet_server = SafeDepVetMCPServer()
            self.log_test("Server Initialization", True, "Both servers initialized successfully")
            return True
        except Exception as e:
            self.log_test("Server Initialization", False, f"Failed to initialize: {str(e)}")
            return False

    async def test_github_repo_access(self):
        """Test accessing a GitHub repository"""
        print("\n📋 Test: GitHub Repository Access")
        
        try:
            # Test accessing a public repository
            result = await self.github_server.get_repository_info("microsoft/vscode")
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                if "microsoft/vscode" in response_text and ("repository" in response_text.lower() or 
                                                           "repo" in response_text.lower()):
                    success = True
            
            self.log_test("GitHub Repository Access", success,
                        "Successfully accessed repository info" if success else "Failed to access repository")
        except Exception as e:
            self.log_test("GitHub Repository Access", False, f"Exception: {str(e)}")

    async def test_repository_file_analysis(self):
        """Test analyzing repository files with SafeDep Vet"""
        print("\n📋 Test: Repository File Security Analysis")
        
        try:
            # Get package.json from a known repository
            result = await self.github_server.get_file_content("microsoft/vscode", "package.json", "main")
            
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                file_content = result[0].text
                
                # Analyze the content with SafeDep Vet
                vet_result = await self.vet_server.analyze_code_snippet(
                    code_content=file_content,
                    file_type="package.json",
                    filename="package.json"
                )
                
                success = False
                if vet_result and len(vet_result) > 0 and hasattr(vet_result[0], 'text'):
                    analysis_text = vet_result[0].text
                    if len(analysis_text) > 100:  # Should have substantial analysis
                        success = True
                
                self.log_test("Repository File Analysis", success,
                            "File analyzed successfully" if success else "File analysis failed")
            else:
                self.log_test("Repository File Analysis", False, "Could not retrieve file content")
        except Exception as e:
            self.log_test("Repository File Analysis", False, f"Exception: {str(e)}")

    async def test_intel_repository_workflow(self):
        """Test workflow for Intel repository analysis"""
        print("\n📋 Test: Intel Repository Workflow")
        
        try:
            # Test with Intel CSE repository (if accessible)
            repo_name = "intel-restricted/firmware.security.cse.main"
            
            # Step 1: Get repository info
            repo_info = await self.github_server.get_repository_info(repo_name)
            
            step1_success = False
            if repo_info and len(repo_info) > 0 and hasattr(repo_info[0], 'text'):
                if "intel-restricted" in repo_info[0].text:
                    step1_success = True
            
            # Step 2: Get file list
            file_list = await self.github_server.list_repository_files(repo_name, "main")
            
            step2_success = False
            if file_list and len(file_list) > 0 and hasattr(file_list[0], 'text'):
                if "file" in file_list[0].text.lower():
                    step2_success = True
            
            # Overall success if both steps work
            overall_success = step1_success and step2_success
            
            self.log_test("Intel Repository Workflow", overall_success,
                        "Successfully accessed Intel repository" if overall_success 
                        else "Limited access to Intel repository")
        except Exception as e:
            self.log_test("Intel Repository Workflow", False, f"Exception: {str(e)}")

    async def test_security_analysis_pipeline(self):
        """Test complete security analysis pipeline"""
        print("\n📋 Test: Security Analysis Pipeline")
        
        try:
            # Create a mock repository file with known vulnerabilities
            mock_package_json = """{
  "name": "test-security-project",
  "version": "1.0.0",
  "dependencies": {
    "axios": "0.21.1",
    "lodash": "4.17.19",
    "express": "4.17.1",
    "jsonwebtoken": "8.5.1"
  }
}"""
            
            # Analyze with SafeDep Vet
            analysis_result = await self.vet_server.analyze_code_snippet(
                code_content=mock_package_json,
                file_type="package.json",
                filename="security-test-package.json"
            )
            
            success = False
            if analysis_result and len(analysis_result) > 0 and hasattr(analysis_result[0], 'text'):
                analysis_text = analysis_result[0].text
                # Should identify security issues in the vulnerable packages
                if ("security" in analysis_text.lower() or "vulnerability" in analysis_text.lower() or
                    "axios" in analysis_text.lower() or "lodash" in analysis_text.lower()):
                    success = True
            
            self.log_test("Security Analysis Pipeline", success,
                        "Pipeline identified security issues" if success else "Pipeline analysis incomplete")
        except Exception as e:
            self.log_test("Security Analysis Pipeline", False, f"Exception: {str(e)}")

    async def run_all_tests(self):
        """Run all integration tests"""
        print("🧪 Testing GitHub + SafeDep Vet Integration")
        print("=" * 60)
        
        # Setup servers
        if not await self.setup_servers():
            print("❌ Cannot continue tests - server initialization failed")
            return self.test_results
        
        # Run integration tests
        await self.test_github_repo_access()
        await self.test_repository_file_analysis()
        await self.test_intel_repository_workflow()
        await self.test_security_analysis_pipeline()
        
        print(f"\n📊 GitHub + SafeDep Vet Integration Test Summary:")
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"📈 Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        
        return self.test_results

async def main():
    """Main test runner"""
    tester = GitHubVetIntegrationTests()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())
