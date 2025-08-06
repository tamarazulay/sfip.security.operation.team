#!/usr/bin/env python3
"""
CVE MCP Server Unit Tests
Focused testing of CVE lookup and vulnerability database functionality
"""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class CVEMCPServerTests:
    """Unit tests for CVE MCP Server"""
    
    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0
    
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

    async def test_known_cves(self):
        """Test the CVE MCP server with known CVEs to verify results"""
        print("🧪 Testing CVE MCP Server")
        print("=" * 50)
        
        try:
            # Create server parameters
            server_params = StdioServerParameters(
                command=sys.executable,
                args=["../../servers/cve_mcp_server.py"]
            )
            
            # Connect to the server
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    # Initialize the session
                    await session.initialize()
                    
                    # Test 1: Get details for a well-known CVE (Log4Shell)
                    print("\n📋 Test 1: CVE-2021-44228 (Log4Shell) Details")
                    try:
                        cve_details = await session.call_tool(
                            "get_cve_details",
                            {"cve_id": "CVE-2021-44228"}
                        )
                        
                        success = False
                        for content in cve_details.content:
                            if hasattr(content, 'text'):
                                if "CVE-2021-44228" in content.text and "Apache Log4j" in content.text:
                                    success = True
                                    break
                        
                        self.log_test("CVE-2021-44228 Details", success, 
                                    "Log4Shell CVE correctly identified" if success else "Failed to identify Log4Shell")
                    except Exception as e:
                        self.log_test("CVE-2021-44228 Details", False, f"Exception: {str(e)}")
                    
                    # Test 2: Search for buffer overflow CVEs
                    print("\n📋 Test 2: Buffer Overflow CVE Search")
                    try:
                        search_results = await session.call_tool(
                            "search_cves",
                            {"query": "buffer overflow", "limit": 5}
                        )
                        
                        success = False
                        for content in search_results.content:
                            if hasattr(content, 'text'):
                                if "buffer overflow" in content.text.lower() and "CVE-" in content.text:
                                    success = True
                                    break
                        
                        self.log_test("Buffer Overflow Search", success,
                                    "Found buffer overflow CVEs" if success else "No relevant CVEs found")
                    except Exception as e:
                        self.log_test("Buffer Overflow Search", False, f"Exception: {str(e)}")
                    
                    # Test 3: Search for Intel-specific CVEs
                    print("\n📋 Test 3: Intel CVE Search")
                    try:
                        intel_results = await session.call_tool(
                            "search_cves",
                            {"query": "Intel", "limit": 3}
                        )
                        
                        success = False
                        for content in intel_results.content:
                            if hasattr(content, 'text'):
                                if "intel" in content.text.lower() and "CVE-" in content.text:
                                    success = True
                                    break
                        
                        self.log_test("Intel CVE Search", success,
                                    "Found Intel-related CVEs" if success else "No Intel CVEs found")
                    except Exception as e:
                        self.log_test("Intel CVE Search", False, f"Exception: {str(e)}")
                        
        except Exception as e:
            self.log_test("CVE Server Connection", False, f"Failed to connect: {str(e)}")
    
    async def run_all_tests(self):
        """Run all CVE MCP server tests"""
        await self.test_known_cves()
        
        print(f"\n📊 CVE MCP Server Test Summary:")
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"📈 Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        
        return self.test_results

async def main():
    """Main test runner"""
    tester = CVEMCPServerTests()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())
