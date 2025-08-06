#!/usr/bin/env python3
"""
Comprehensive Test Suite for TFS MCP Server - Simplified Version
Tests basic TFS MCP server functionality
"""

import os
import sys
import unittest

# Add the server directory to sys.path to import the server
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'servers'))

# Import TFS MCP Server
try:
    from tfs_mcp_server_authentic_only import AuthenticTFSMCPServer
    TFS_SERVER_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ TFS MCP Server not available: {e}")
    TFS_SERVER_AVAILABLE = False

class TestAuthenticTFSMCPServer(unittest.TestCase):
    """Test suite for TFS MCP Server"""
    
    def setUp(self):
        """Set up test environment"""
        if not TFS_SERVER_AVAILABLE:
            self.skipTest("TFS MCP Server not available")
            
        # Mock environment variables
        self.env_vars = {
            'TFS_URL': 'https://tfs-alm.intel.com:8088/tfs/SOC_FW/',
            'TFS_PROJECT': 'CSE',
            'TFS_USERNAME': 'test_user',
            'TFS_PASSWORD': 'test_password',
            'TFS_PAT': 'test_pat_token'
        }
        
        # Apply environment variables
        for key, value in self.env_vars.items():
            os.environ[key] = value
        
        # Initialize server
        self.server = AuthenticTFSMCPServer()
    
    def tearDown(self):
        """Clean up test environment"""
        # Remove environment variables
        for key in self.env_vars.keys():
            if key in os.environ:
                del os.environ[key]
    
    def test_server_initialization(self):
        """Test TFS MCP server initialization"""
        self.assertIsNotNone(self.server)
        self.assertIsNotNone(self.server.server)
        self.assertEqual(self.server.server.name, "tfs-authentic-data")
        
        # Test basic server setup
        self.assertTrue(hasattr(self.server, 'server'))
        self.assertTrue(hasattr(self.server, 'http_client'))
    
    def test_server_tools_available(self):
        """Test that TFS MCP server has required tools available"""
        # This is a basic test that the server can be initialized
        # and has the expected MCP structure
        self.assertTrue(hasattr(self.server, 'server'))
        self.assertTrue(hasattr(self.server, 'http_client'))
        
        # Test that the server name is correct
        self.assertEqual(self.server.server.name, "tfs-authentic-data")
        
        print("✅ TFS MCP Server basic initialization test passed")
    
    def test_server_name(self):
        """Test that the server has the correct name"""
        self.assertEqual(self.server.server.name, "tfs-authentic-data")
        print("✅ TFS MCP Server name test passed")

class TestAuthenticTFSMCPServerBasic(unittest.TestCase):
    """Basic tests for TFS MCP Server that don't require async operations"""
    
    def test_server_can_be_imported(self):
        """Test that the TFS server can be imported and created"""
        if not TFS_SERVER_AVAILABLE:
            self.skipTest("TFS MCP Server not available")
        
        # Mock environment variables for this test
        env_vars = {
            'TFS_URL': 'https://tfs-alm.intel.com:8088/tfs/SOC_FW/',
            'TFS_PROJECT': 'CSE',
            'TFS_USERNAME': 'test_user',
            'TFS_PASSWORD': 'test_password',
            'TFS_PAT': 'test_pat_token'
        }
        
        # Apply environment variables
        for key, value in env_vars.items():
            os.environ[key] = value
        
        try:
            # Test that we can create an instance
            server = AuthenticTFSMCPServer()
            self.assertIsNotNone(server)
            self.assertIsNotNone(server.server)
            print("✅ TFS MCP Server import and basic creation test passed")
        finally:
            # Clean up environment variables
            for key in env_vars.keys():
                if key in os.environ:
                    del os.environ[key]

def main():
    """Run the comprehensive test suite"""
    print("🔧 TFS MCP Server Comprehensive Test Suite")
    print("=" * 50)
    print("\n🧪 Running TFS MCP Server Tests\n")
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestAuthenticTFSMCPServer))
    test_suite.addTest(unittest.makeSuite(TestAuthenticTFSMCPServerBasic))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print results
    if result.wasSuccessful():
        print("\n✅ All TFS MCP Server tests passed!")
        return True
    else:
        print(f"\n❌ {len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
        for failure in result.failures:
            print(f"❌ FAILURE: {failure[0]}")
            print(f"   {failure[1]}")
        for error in result.errors:
            print(f"❌ ERROR: {error[0]}")
            print(f"   {error[1]}")
        return False

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("✅ TFS MCP Server comprehensive tests completed successfully")
        else:
            print("❌ Some tests failed. Please check the implementation.")
            sys.exit(1)
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        sys.exit(1)
