#!/usr/bin/env python3
"""
HSD MCP Server Unit Tests
Focused testing of Intel Hardware Security Database functionality
"""
import asyncio
import json
import os
import sys
from datetime import datetime

# Add path for imports dynamically
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_tools_dir = os.path.dirname(os.path.dirname(current_dir))  # Go up to mcp_tools
sys.path.insert(0, mcp_tools_dir)
from servers.hsd_mcp_server import HSDMCPServer

class HSDMCPServerTests:
    """Unit tests for HSD MCP Server"""
    
    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0
        self.server = None
    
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
        """Initialize HSD MCP Server"""
        try:
            self.server = HSDMCPServer()
            await self.server.initialize_clients()
            self.log_test("Server Initialization", True, "HSD MCP Server initialized successfully")
            return True
        except Exception as e:
            self.log_test("Server Initialization", False, f"Failed to initialize: {str(e)}")
            return False

    async def test_hsd_summary(self):
        """Test getting HSD summary for a known issue"""
        print("\n📋 Test: HSD Summary Retrieval")
        
        try:
            # Test with a known HSD ID
            result = await self.server.get_hsd_summary("1308958891", True, True)
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                if len(response_text) > 100:  # Should have substantial content
                    success = True
            
            self.log_test("HSD Summary Retrieval", success,
                        f"Retrieved {len(result[0].text) if result and len(result) > 0 else 0} characters" if success 
                        else "Failed to retrieve HSD summary")
        except Exception as e:
            self.log_test("HSD Summary Retrieval", False, f"Exception: {str(e)}")

    async def test_hsd_search(self):
        """Test searching HSDs"""
        print("\n📋 Test: HSD Search Functionality")
        
        try:
            # Search for authentication-related issues
            result = await self.server.search_hsds("authentication", "Open", "P1", "Critical", None, 30, 5)
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                if "Found:" in response_text or "authentication" in response_text.lower():
                    success = True
            
            self.log_test("HSD Search", success,
                        "Found authentication-related HSDs" if success else "No relevant HSDs found")
        except Exception as e:
            self.log_test("HSD Search", False, f"Exception: {str(e)}")

    async def test_hsd_advanced_search(self):
        """Test advanced HSD search with multiple filters"""
        print("\n📋 Test: HSD Advanced Search")
        
        try:
            # Search for security issues with specific filters
            result = await self.server.search_hsds("security", "Open", "P2", "High", None, 60, 3)
            
            success = False
            if result and len(result) > 0 and hasattr(result[0], 'text'):
                response_text = result[0].text
                if len(response_text) > 50:  # Should have some content
                    success = True
            
            self.log_test("HSD Advanced Search", success,
                        "Advanced search completed" if success else "Advanced search failed")
        except Exception as e:
            self.log_test("HSD Advanced Search", False, f"Exception: {str(e)}")

    async def run_all_tests(self):
        """Run all HSD MCP server tests"""
        print("🧪 Testing HSD MCP Server")
        print("=" * 50)
        
        # Setup server
        if not await self.setup_server():
            print("❌ Cannot continue tests - server initialization failed")
            return self.test_results
        
        # Run tests
        await self.test_hsd_summary()
        await self.test_hsd_search()
        await self.test_hsd_advanced_search()
        
        print(f"\n📊 HSD MCP Server Test Summary:")
        print(f"✅ Passed: {self.passed}")
        print(f"❌ Failed: {self.failed}")
        print(f"📈 Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        
        return self.test_results

async def main():
    """Main test runner"""
    tester = HSDMCPServerTests()
    await tester.run_all_tests()

if __name__ == "__main__":
    asyncio.run(main())
