#!/usr/bin/env python3
"""
Comprehensive HSD MCP Server Test Suite
Tests all functionality of the Intel HSDES MCP integration
"""

import asyncio
import sys
import os
from pathlib import Path

# Add parent directories to path for imports
test_dir = Path(__file__).parent
mcp_tools_dir = test_dir.parent.parent
servers_dir = mcp_tools_dir / 'servers'
sys.path.insert(0, str(servers_dir))
sys.path.insert(0, str(servers_dir / 'hsdes_agent_tools'))

# Test imports
try:
    from hsd_mcp_server import HSDMCPServer
    from hsdes_client import HSDESClient
    print("✅ All HSD MCP imports successful")
except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

class HSDMCPTestSuite:
    """Comprehensive test suite for HSD MCP Server"""
    
    def __init__(self):
        self.server = None
        self.test_results = {}
        
    async def setup(self):
        """Setup test environment"""
        print("🔧 Setting up HSD MCP Test Suite")
        self.server = HSDMCPServer()
        await self.server.initialize_clients()
        print("✅ Test environment ready")
        
    async def test_server_initialization(self):
        """Test MCP server initialization"""
        print("\n📋 Testing Server Initialization")
        
        try:
            server = HSDMCPServer()
            self.test_results['server_init'] = True
            print("✅ Server initialization successful")
        except Exception as e:
            self.test_results['server_init'] = False
            print(f"❌ Server initialization failed: {e}")
            
    async def test_tool_availability(self):
        """Test that all 6 HSD tools are available"""
        print("\n🔍 Testing Tool Availability")
        
        expected_tools = [
            'get_hsd_summary',
            'search_hsds',
            'get_hsd_security_analysis', 
            'generate_hsd_report',
            'get_hsd_direct_link',
            'get_related_hsds'
        ]
        
        available_tools = []
        for tool_name in expected_tools:
            if hasattr(self.server, tool_name):
                available_tools.append(tool_name)
                print(f"   ✅ {tool_name}")
            else:
                print(f"   ❌ {tool_name} - Missing")
                
        self.test_results['tools_available'] = len(available_tools) == len(expected_tools)
        print(f"📊 Tools: {len(available_tools)}/{len(expected_tools)} available")
        
    async def test_hsd_summary(self):
        """Test HSD summary functionality"""
        print("\n📄 Testing HSD Summary")
        
        try:
            result = await self.server.get_hsd_summary("1308958891")
            if result and len(result) > 0:
                content = result[0].text
                if "HSD 1308958891 Summary" in content:
                    self.test_results['hsd_summary'] = True
                    print("✅ HSD summary generated successfully")
                    print(f"   📝 Content length: {len(content)} chars")
                else:
                    self.test_results['hsd_summary'] = False
                    print("❌ HSD summary content invalid")
            else:
                self.test_results['hsd_summary'] = False
                print("❌ HSD summary returned empty result")
        except Exception as e:
            self.test_results['hsd_summary'] = False
            print(f"❌ HSD summary failed: {e}")
            
    async def test_hsd_search(self):
        """Test HSD search functionality"""
        print("\n🔍 Testing HSD Search")
        
        try:
            result = await self.server.search_hsds("security vulnerability")
            if result and len(result) > 0:
                content = result[0].text
                if "HSD Search Results" in content:
                    self.test_results['hsd_search'] = True
                    print("✅ HSD search completed successfully")
                    print(f"   📝 Results length: {len(content)} chars")
                else:
                    self.test_results['hsd_search'] = False
                    print("❌ HSD search content invalid")
            else:
                self.test_results['hsd_search'] = False
                print("❌ HSD search returned empty result")
        except Exception as e:
            self.test_results['hsd_search'] = False
            print(f"❌ HSD search failed: {e}")
            
    async def test_security_analysis(self):
        """Test security analysis functionality"""
        print("\n🔒 Testing Security Analysis")
        
        try:
            result = await self.server.get_hsd_security_analysis("1308958891")
            if result and len(result) > 0:
                content = result[0].text
                if "Security Analysis" in content and "Risk Assessment" in content:
                    self.test_results['security_analysis'] = True
                    print("✅ Security analysis completed successfully")
                    print(f"   📊 Analysis length: {len(content)} chars")
                else:
                    self.test_results['security_analysis'] = False
                    print("❌ Security analysis content invalid")
            else:
                self.test_results['security_analysis'] = False
                print("❌ Security analysis returned empty result")
        except Exception as e:
            self.test_results['security_analysis'] = False
            print(f"❌ Security analysis failed: {e}")
            
    async def test_report_generation(self):
        """Test report generation functionality"""
        print("\n📊 Testing Report Generation")
        
        try:
            result = await self.server.generate_hsd_report(["1308958891", "1309021481"])
            if result and len(result) > 0:
                content = result[0].text
                if "HSD Report" in content and "Summary" in content:
                    self.test_results['report_generation'] = True
                    print("✅ Report generation completed successfully")
                    print(f"   📈 Report length: {len(content)} chars")
                else:
                    self.test_results['report_generation'] = False
                    print("❌ Report generation content invalid")
            else:
                self.test_results['report_generation'] = False
                print("❌ Report generation returned empty result")
        except Exception as e:
            self.test_results['report_generation'] = False
            print(f"❌ Report generation failed: {e}")
            
    async def test_direct_links(self):
        """Test direct link functionality"""
        print("\n🔗 Testing Direct Links")
        
        try:
            result = await self.server.get_hsd_direct_link("1308958891")
            if result and len(result) > 0:
                content = result[0].text
                if "Direct Link" in content and "hsdes.intel.com" in content:
                    self.test_results['direct_links'] = True
                    print("✅ Direct link generation successful")
                else:
                    self.test_results['direct_links'] = False
                    print("❌ Direct link content invalid")
            else:
                self.test_results['direct_links'] = False
                print("❌ Direct link returned empty result")
        except Exception as e:
            self.test_results['direct_links'] = False
            print(f"❌ Direct link failed: {e}")
            
    async def test_related_hsds(self):
        """Test related HSDs functionality"""
        print("\n🔄 Testing Related HSDs")
        
        try:
            result = await self.server.get_related_hsds("1308958891")
            if result and len(result) > 0:
                content = result[0].text
                if "Related HSDs" in content and "Similarity" in content:
                    self.test_results['related_hsds'] = True
                    print("✅ Related HSDs search successful")
                else:
                    self.test_results['related_hsds'] = False
                    print("❌ Related HSDs content invalid")
            else:
                self.test_results['related_hsds'] = False
                print("❌ Related HSDs returned empty result")
        except Exception as e:
            self.test_results['related_hsds'] = False
            print(f"❌ Related HSDs failed: {e}")
            
    async def cleanup(self):
        """Cleanup test environment"""
        if self.server:
            await self.server.cleanup()
        print("🧹 Test cleanup completed")
        
    def generate_report(self):
        """Generate final test report"""
        print("\n" + "="*60)
        print("📊 HSD MCP SERVER TEST RESULTS")
        print("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result)
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} {test_name.replace('_', ' ').title()}")
            
        print("-"*60)
        print(f"📈 Overall: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests:.0%})")
        
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED - HSD MCP SERVER READY!")
        else:
            print("⚠️ Some tests failed - review implementation")
            
        return passed_tests == total_tests

async def main():
    """Main test runner"""
    print("🎯 HSD MCP Server Comprehensive Test Suite")
    print("="*60)
    
    test_suite = HSDMCPTestSuite()
    
    try:
        await test_suite.setup()
        
        # Run all tests
        await test_suite.test_server_initialization()
        await test_suite.test_tool_availability()
        await test_suite.test_hsd_summary()
        await test_suite.test_hsd_search()
        await test_suite.test_security_analysis()
        await test_suite.test_report_generation()
        await test_suite.test_direct_links()
        await test_suite.test_related_hsds()
        
        # Generate final report
        success = test_suite.generate_report()
        
        await test_suite.cleanup()
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"❌ Test suite failed: {e}")
        await test_suite.cleanup()
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
