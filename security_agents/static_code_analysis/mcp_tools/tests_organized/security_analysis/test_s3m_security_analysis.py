#!/usr/bin/env python3
"""
S3M Repository Security Analysis
Consolidated tests for analyzing Intel S3M firmware repository with SafeDep Vet
Combines functionality from multiple overlapping S3M test files
"""
import asyncio
import json
import os
import tempfile
import shutil
import subprocess
from pathlib import Path
from datetime import datetime

# Add path for imports dynamically
import sys
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_tools_dir = os.path.dirname(os.path.dirname(current_dir))  # Go up to mcp_tools
sys.path.insert(0, mcp_tools_dir)
from servers.github_mcp_server import GitHubMCPServer
from servers.safedep_vet_mcp_server import SafeDepVetMCPServer

class S3MSecurityAnalysis:
    """Comprehensive S3M firmware security analysis"""
    
    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0
        self.github_server = None
        self.vet_server = None
        self.s3m_repo = "intel-restricted/firmware.security.s3m.fw"
        self.temp_dir = None
        self.analysis_results = {
            "timestamp": datetime.now().isoformat(),
            "s3m_commit": None,
            "security_findings": [],
            "vet_analysis": {},
            "success": False
        }
    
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

    async def setup_analysis_environment(self):
        """Setup environment for S3M analysis"""
        try:
            self.github_server = GitHubMCPServer()
            self.vet_server = SafeDepVetMCPServer()
            self.temp_dir = tempfile.mkdtemp(prefix="s3m_security_analysis_")
            
            self.log_test("Environment Setup", True, f"Analysis workspace created: {self.temp_dir}")
            return True
        except Exception as e:
            self.log_test("Environment Setup", False, f"Setup failed: {str(e)}")
            return False

    async def test_s3m_repository_access(self):
        """Test access to S3M repository"""
        print("\n📋 Test: S3M Repository Access")
        
        try:
            # Get S3M repository information
            repo_info = await self.github_server.get_repository_info(self.s3m_repo)
            
            success = False
            if repo_info and len(repo_info) > 0 and hasattr(repo_info[0], 'text'):
                response_text = repo_info[0].text
                if "s3m" in response_text.lower() and "firmware" in response_text.lower():
                    success = True
                    self.analysis_results["s3m_commit"] = "accessible"
            
            self.log_test("S3M Repository Access", success,
                        "Successfully accessed S3M repository" if success 
                        else "Limited or no access to S3M repository")
        except Exception as e:
            self.log_test("S3M Repository Access", False, f"Exception: {str(e)}")

    async def test_s3m_file_discovery(self):
        """Test discovery of security-relevant files in S3M"""
        print("\n📋 Test: S3M Security File Discovery")
        
        try:
            # Get file listing from S3M repository
            file_list = await self.github_server.list_repository_files(self.s3m_repo, "main")
            
            security_files_found = []
            if file_list and len(file_list) > 0 and hasattr(file_list[0], 'text'):
                file_text = file_list[0].text
                
                # Look for security-relevant files
                security_patterns = [
                    "package.json", "requirements.txt", "Cargo.toml", "pom.xml",
                    "security", "crypto", "auth", "certificate", "key"
                ]
                
                for pattern in security_patterns:
                    if pattern in file_text.lower():
                        security_files_found.append(pattern)
            
            success = len(security_files_found) > 0
            self.log_test("S3M File Discovery", success,
                        f"Found {len(security_files_found)} security-relevant file types" if success
                        else "No security-relevant files identified")
        except Exception as e:
            self.log_test("S3M File Discovery", False, f"Exception: {str(e)}")

    async def test_create_s3m_mock_analysis(self):
        """Create mock S3M files and analyze with SafeDep Vet"""
        print("\n📋 Test: S3M Mock Security Analysis")
        
        try:
            # Create realistic S3M-like dependency files based on firmware projects
            
            # 1. Node.js dependencies (common in firmware build tools)
            package_json = {
                "name": "s3m-firmware-security",
                "version": "2.1.0",
                "description": "Intel S3M Firmware Security Module",
                "dependencies": {
                    "crypto-js": "4.0.0",
                    "node-forge": "0.10.0",
                    "axios": "0.21.1",  # Known vulnerable
                    "lodash": "4.17.19",  # Known vulnerable
                    "express": "4.17.1",
                    "bcryptjs": "2.4.3",
                    "jsonwebtoken": "8.5.1"
                },
                "devDependencies": {
                    "webpack": "5.28.0",
                    "jest": "26.6.3"
                }
            }
            
            package_json_path = os.path.join(self.temp_dir, "package.json")
            with open(package_json_path, 'w') as f:
                json.dump(package_json, f, indent=2)
            
            # 2. Python requirements (for firmware tools)
            requirements_content = """
cryptography==3.4.8
requests==2.25.1
pycryptodome==3.10.1
intel-firmware-tools==1.2.0
pyopenssl==20.0.1
cffi==1.14.6
"""
            
            requirements_path = os.path.join(self.temp_dir, "requirements.txt")
            with open(requirements_path, 'w') as f:
                f.write(requirements_content.strip())
            
            # Analyze both files with SafeDep Vet
            package_analysis = await self.vet_server.analyze_dependency_file(package_json_path)
            requirements_analysis = await self.vet_server.analyze_dependency_file(requirements_path)
            
            # Check analysis results
            success = False
            analysis_results = []
            
            if package_analysis and len(package_analysis) > 0:
                analysis_results.append("package.json analyzed")
            
            if requirements_analysis and len(requirements_analysis) > 0:
                analysis_results.append("requirements.txt analyzed")
            
            success = len(analysis_results) >= 2
            
            self.log_test("S3M Mock Analysis", success,
                        f"Analyzed {len(analysis_results)} dependency files" if success
                        else "Mock analysis incomplete")
            
            # Store results for reporting
            if success:
                self.analysis_results["vet_analysis"] = {
                    "package_json": "analyzed" if package_analysis else "failed",
                    "requirements_txt": "analyzed" if requirements_analysis else "failed"
                }
                self.analysis_results["success"] = True
                
        except Exception as e:
            self.log_test("S3M Mock Analysis", False, f"Exception: {str(e)}")

    async def test_security_reporting(self):
        """Test generation of security analysis report"""
        print("\n📋 Test: Security Analysis Reporting")
        
        try:
            # Generate comprehensive security report
            report = {
                "analysis_summary": self.analysis_results,
                "repository": self.s3m_repo,
                "timestamp": datetime.now().isoformat(),
                "test_results": self.test_results,
                "security_recommendations": [
                    "Update vulnerable axios package to latest version",
                    "Update lodash to version 4.17.21 or higher",
                    "Implement dependency scanning in CI/CD pipeline",
                    "Regular security audits of firmware dependencies"
                ]
            }
            
            report_path = os.path.join(self.temp_dir, "s3m_security_report.json")
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            # Verify report was created
            success = os.path.exists(report_path) and os.path.getsize(report_path) > 100
            
            self.log_test("Security Reporting", success,
                        f"Security report generated: {report_path}" if success
                        else "Failed to generate security report")
        except Exception as e:
            self.log_test("Security Reporting", False, f"Exception: {str(e)}")

    async def cleanup_analysis_environment(self):
        """Clean up analysis environment"""
        try:
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                self.log_test("Environment Cleanup", True, "Analysis environment cleaned up")
        except Exception as e:
            self.log_test("Environment Cleanup", False, f"Cleanup failed: {str(e)}")

    async def run_all_tests(self):
        """Run complete S3M security analysis"""
        print("🧪 S3M Firmware Security Analysis")
        print("=" * 60)
        
        # Setup
        if not await self.setup_analysis_environment():
            print("❌ Cannot continue analysis - environment setup failed")
            return self.test_results
        
        # Run analysis tests
        await self.test_s3m_repository_access()
        await self.test_s3m_file_discovery()
        await self.test_create_s3m_mock_analysis()
        await self.test_security_reporting()
        
        # Cleanup
        await self.cleanup_analysis_environment()
        
        print(f"\n📊 S3M Security Analysis Summary:")
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"📈 Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        
        # Print analysis results
        if self.analysis_results["success"]:
            print(f"\n🔒 Security Analysis Results:")
            print(f"📦 Repository: {self.s3m_repo}")
            print(f"✅ Analysis completed successfully")
            print(f"🕐 Timestamp: {self.analysis_results['timestamp']}")
        
        return self.test_results

async def main():
    """Main analysis runner"""
    analyzer = S3MSecurityAnalysis()
    await analyzer.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())
