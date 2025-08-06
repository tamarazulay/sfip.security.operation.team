#!/usr/bin/env python3
"""
MCP Tools Test Suite Runner
Beautiful organized test execution for all MCP functionality
"""
import os
import sys
import subprocess
import asyncio
from datetime import datetime
from pathlib import Path

class MCPTestSuiteRunner:
    """Master test runner for organized MCP test suite"""
    
    def __init__(self):
        # Use dynamic paths based on current file location
        current_dir = os.path.dirname(os.path.abspath(__file__))
        self.base_path = current_dir  # tests_organized directory
        self.mcp_tools_path = os.path.dirname(current_dir)  # mcp_tools directory
        self.security_agents_path = os.path.dirname(os.path.dirname(self.mcp_tools_path))  # security_agents
        
        # Find Python executable dynamically
        venv_path = os.path.join(os.path.dirname(self.security_agents_path), '.venv', 'bin', 'python')
        self.python_path = venv_path if os.path.exists(venv_path) else sys.executable
        
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "test_suites": {},
            "overall_summary": {}
        }
    
    def run_test_file(self, test_file, description, category):
        """Run a specific test file and return results"""
        print(f"\n🧪 Running {description}...")
        print("=" * 60)
        
        try:
            # Use dynamic working directory - run from mcp_tools for proper imports
            work_dir = self.mcp_tools_path
            
            # Create environment with proper Python path for imports
            env = os.environ.copy()
            env['PYTHONPATH'] = work_dir
            
            result = subprocess.run(
                [self.python_path, test_file], 
                capture_output=True, 
                text=True, 
                cwd=work_dir,  # Run from mcp_tools directory
                timeout=300,  # 5 minute timeout
                env=env
            )
            
            success = result.returncode == 0
            status = "✅ PASSED" if success else "❌ FAILED"
            
            print(f"{status}: {description}")
            if not success and result.stderr:
                print(f"Error details: {result.stderr[:500]}...")
            
            self.results["test_suites"][description] = {
                "category": category,
                "status": "PASSED" if success else "FAILED",
                "output_length": len(result.stdout) if result.stdout else 0,
                "error": result.stderr if result.stderr else None
            }
            
            return success, result.stdout, result.stderr
            
        except subprocess.TimeoutExpired:
            print(f"⏰ TIMEOUT: {description}")
            self.results["test_suites"][description] = {
                "category": category,
                "status": "TIMEOUT",
                "error": "Test exceeded 5 minute timeout"
            }
            return False, "", "Timeout"
        except Exception as e:
            print(f"❌ ERROR: {description} - {str(e)}")
            self.results["test_suites"][description] = {
                "category": category,
                "status": "ERROR",
                "error": str(e)
            }
            return False, "", str(e)
    
    def run_all_tests(self):
        """Execute all test suites"""
        print("🎯 MCP Tools Comprehensive Test Suite")
        print("=" * 60)
        print(f"Test Base Path: {self.base_path}")
        print(f"Python Path: {self.python_path}")
        print(f"Start Time: {self.results['timestamp']}")
        
        # Define test suites to run (actual existing tests after cleanup)
        test_suites = [
            # === DATA VALIDATION TESTS (Critical First) ===
            {
                "file": "validation_tests/test_100_percent_real_data_only.py",
                "description": "100% Real Data Validation (HSD + TFS)",
                "category": "critical_validation"
            },
            
            # === UNIT TESTS (Individual Server Testing) ===
            {
                "file": "unit_tests/test_hsd_mcp_server.py",
                "description": "HSD MCP Server Unit Tests",
                "category": "unit_tests"
            },
            {
                "file": "unit_tests/test_cve_mcp_server.py",
                "description": "CVE MCP Server Unit Tests",
                "category": "unit_tests"
            },
            {
                "file": "unit_tests/test_safedep_vet_mcp_server.py",
                "description": "SafeDep VET MCP Server Unit Tests",
                "category": "unit_tests"
            },
            
            # === COMPREHENSIVE TESTS (Full Server Testing) ===
            {
                "file": "comprehensive/test_hsd_mcp_comprehensive.py",
                "description": "HSD MCP Server Comprehensive Tests",
                "category": "comprehensive"
            },
            {
                "file": "comprehensive/test_tfs_mcp_comprehensive.py",
                "description": "TFS MCP Server Comprehensive Tests",
                "category": "comprehensive"
            },
            {
                "file": "comprehensive/test_all_mcp_servers.py",
                "description": "All MCP Servers Comprehensive Tests",
                "category": "comprehensive"
            },
            
            # === INTEGRATION TESTS (Cross-System Workflows) ===
            {
                "file": "integration_tests/test_user_specified_tfs_workitems.py",
                "description": "User-Specified TFS Work Items Integration",
                "category": "integration"
            },
            {
                "file": "integration_tests/test_hsd_1309021481_real_tfs_integration.py",
                "description": "HSD 1309021481 Real TFS Integration",
                "category": "integration"
            },
            {
                "file": "integration_tests/test_comprehensive_real_data_hsd_1309021481.py",
                "description": "Comprehensive Real Data HSD 1309021481",
                "category": "integration"
            },
            {
                "file": "integration_tests/test_data_source_analysis.py",
                "description": "Data Source Analysis Integration",
                "category": "integration"
            },
            {
                "file": "integration_tests/test_github_vet_integration.py",
                "description": "GitHub VET Security Integration",
                "category": "integration"
            },
            
            # === SECURITY ANALYSIS TESTS (Production Workflows) ===
            {
                "file": "security_analysis/test_cse_security_analysis.py",
                "description": "CSE Security Analysis Workflows",
                "category": "security_analysis"
            },
            {
                "file": "security_analysis/test_s3m_security_analysis.py",
                "description": "S3M VET Security Analysis Workflows",
                "category": "security_analysis"
            }
        ]
        
        # Execute all test suites
        total_tests = len(test_suites)
        passed_tests = 0
        failed_tests = 0
        timeout_tests = 0
        
        print(f"\n📋 Total Test Suites to Execute: {total_tests}")
        print("=" * 60)
        
        for i, test_suite in enumerate(test_suites, 1):
            test_file = os.path.join(self.base_path, test_suite["file"])
            
            print(f"\n[{i}/{total_tests}] {test_suite['category'].upper()}")
            print("-" * 40)
            
            if not os.path.exists(test_file):
                print(f"⚠️  SKIPPED: {test_suite['description']} - File not found: {test_file}")
                self.results["test_suites"][test_suite["description"]] = {
                    "category": test_suite["category"],
                    "status": "SKIPPED",
                    "error": "File not found"
                }
                continue
            
            success, stdout, stderr = self.run_test_file(
                test_file, 
                test_suite["description"], 
                test_suite["category"]
            )
            
            if success:
                passed_tests += 1
            elif "TIMEOUT" in str(stderr):
                timeout_tests += 1
            else:
                failed_tests += 1
        
        # Generate summary
        self.results["overall_summary"] = {
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "timeouts": timeout_tests,
            "success_rate": f"{(passed_tests/total_tests)*100:.1f}%" if total_tests > 0 else "0%"
        }
        
        # Print final summary
        print("\n" + "=" * 60)
        print("🏆 FINAL TEST SUITE SUMMARY")
        print("=" * 60)
        print(f"📊 Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"⏰ Timeouts: {timeout_tests}")
        print(f"📈 Success Rate: {self.results['overall_summary']['success_rate']}")
        
        # Save results to file using dynamic path
        results_file = os.path.join(self.base_path, "test_execution_results.json")
        with open(results_file, 'w') as f:
            import json
            json.dump(self.results, f, indent=2)
        
        print(f"💾 Detailed results saved to: {results_file}")
        
        if passed_tests == total_tests:
            print("\n🎉 ALL TESTS PASSED! MCP Tools are production ready!")
            return True
        else:
            print(f"\n⚠️  {failed_tests + timeout_tests} tests need attention")
            return False

def main():
    """Main runner function"""
    runner = MCPTestSuiteRunner()
    results = runner.run_all_tests()
    
    # Exit with appropriate code
    if results:
        print("\n✅ Test suite completed successfully!")
        return 0
    else:
        print("\n❌ Test suite completed with failures!")
        return 1

if __name__ == "__main__":
    main()
