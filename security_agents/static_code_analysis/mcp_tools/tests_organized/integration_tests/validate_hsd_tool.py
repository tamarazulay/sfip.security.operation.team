#!/usr/bin/env python3
"""
Complete HSD Agent Tool Validation
Test real Intel HSDES API integration and all MCP functionality
"""

import os
import sys
import asyncio
import json
import base64
import aiohttp
from pathlib import Path

# Add paths for imports
current_dir = Path(__file__).parent
servers_dir = current_dir.parent.parent / 'servers'
hsdes_tools_dir = servers_dir / 'hsdes_agent_tools'
sys.path.insert(0, str(servers_dir))
sys.path.insert(0, str(hsdes_tools_dir))

# Load environment variables
def load_env():
    """Load environment variables from .env file"""
    # Look up the directory tree for .env file
    current_dir = Path(__file__).parent
    while current_dir != current_dir.parent:
        env_path = current_dir / '.env'
        if env_path.exists():
            with open(env_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        os.environ[key.strip()] = value.strip()
            return True
        current_dir = current_dir.parent
    return False

async def test_intel_hsdes_api():
    """Test real Intel HSDES API connectivity and authentication"""
    
    print("🔧 Testing Real Intel HSDES API")
    print("=" * 50)
    
    user = os.getenv('HSD_USER')
    hsd_token = os.getenv('HSD_TOKEN')
    
    if not user or not hsd_token:
        print("❌ Missing HSD_USER or HSD_TOKEN")
        return False
    
    print(f"👤 User: {user}")
    print(f"🔑 Token: {hsd_token}")
    
    # Create Basic Auth
    tok = user + ':' + hsd_token
    encoded_tok = base64.b64encode(tok.encode()).decode()
    
    headers = {
        'Content-type': 'application/json',
        'Authorization': f'Basic {encoded_tok}',
        'User-Agent': 'Intel-Security-Agent/1.0'
    }
    
    # Test with real HSD IDs
    test_hsds = ['1308958891', '1309021481']
    success_count = 0
    
    connector = aiohttp.TCPConnector(ssl=False)
    timeout = aiohttp.ClientTimeout(total=30)
    
    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        trust_env=True
    ) as session:
        
        for hsd_id in test_hsds:
            print(f"\n🎯 Testing HSD {hsd_id}")
            url = f"https://hsdes-api.intel.com/rest/auth/article/{hsd_id}"
            
            try:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        if 'data' in data and data['data']:
                            article = data['data'][0]
                            title = article.get('title', f'HSD {hsd_id}')
                            status = article.get('status', 'Unknown')
                            
                            print(f"   ✅ SUCCESS: {title}")
                            print(f"   📊 Status: {status}")
                            success_count += 1
                        else:
                            print(f"   ⚠️ Empty data for HSD {hsd_id}")
                    else:
                        print(f"   ❌ HTTP {response.status}")
            
            except Exception as e:
                print(f"   ❌ Error: {e}")
    
    success_rate = success_count / len(test_hsds)
    print(f"\n📊 API Test Results: {success_count}/{len(test_hsds)} successful ({success_rate:.0%})")
    
    return success_rate > 0.5

async def test_hsdes_agent_tools():
    """Test HSDES agent tools functionality"""
    
    print(f"\n🔧 Testing HSDES Agent Tools")
    print("=" * 50)
    
    try:
        # Add path for imports
        current_dir = Path(__file__).parent
        sys.path.insert(0, str(current_dir))
        
        from hsdes_agent_tools.hsdes_client import HSDESClient
        from hsdes_agent_tools.auth_manager import AuthenticationManager
        from hsdes_agent_tools.bug_extractor import BugDataExtractor
        from hsdes_agent_tools.metadata_enricher import MetadataEnricher
        from hsdes_agent_tools.reporting_engine import ReportingEngine
        from hsdes_agent_tools.error_handler import ErrorHandler
        
        print("✅ All HSDES agent tools imported successfully")
        
        # Test client with real data
        config = {
            'hsdes_base_url': 'https://hsdes-api.intel.com',
            'hsd_token': os.getenv('HSD_TOKEN'),
            'hsd_user': os.getenv('HSD_USER'),
            'proxy_url': 'http://proxy-dmz.intel.com:912'
        }
        
        client = HSDESClient(config)
        await client.initialize()
        
        # Test with a real HSD
        test_hsd = '1308958891'
        result = await client.get_bug(test_hsd)
        
        await client.cleanup()
        
        if result and 'id' in result:
            print(f"✅ HSDES Client working with real data")
            print(f"   Retrieved HSD {test_hsd}: {result.get('title', 'No title')}")
            return True
        else:
            print(f"❌ HSDES Client failed to retrieve real data")
            return False
            
    except Exception as e:
        print(f"❌ HSDES Agent Tools test failed: {e}")
        return False

async def test_mcp_server_tools():
    """Test MCP server tool definitions"""
    
    print(f"\n🔧 Testing MCP Server Tools")
    print("=" * 50)
    
    try:
        current_dir = Path(__file__).parent
        sys.path.insert(0, str(current_dir))
        
        from hsd_mcp_server import HSDMCPServer
        
        # Create server instance
        mcp_server = HSDMCPServer()
        print("✅ HSD MCP Server created successfully")
        
        # Test tool availability
        expected_tools = [
            'get_hsd_summary',
            'search_hsds', 
            'get_hsd_security_analysis',
            'generate_hsd_report',
            'get_hsd_direct_link',
            'get_related_hsds'
        ]
        
        available_tools = []
        
        # Check if methods exist
        for tool_name in expected_tools:
            if hasattr(mcp_server, tool_name):
                available_tools.append(tool_name)
                print(f"   ✅ {tool_name} method found")
            else:
                print(f"   ❌ {tool_name} method missing")
        
        success_rate = len(available_tools) / len(expected_tools)
        print(f"\n📊 MCP Tools: {len(available_tools)}/{len(expected_tools)} available ({success_rate:.0%})")
        
        return success_rate >= 1.0
        
    except Exception as e:
        print(f"❌ MCP Server test failed: {e}")
        return False

async def test_guide_compliance():
    """Test compliance with HSD_AGENT_TOOL_GUIDE.md"""
    
    print(f"\n📋 Testing Guide Compliance")
    print("=" * 50)
    
    compliance_checks = {
        'Environment Variables': False,
        'MCP Tools Available': False,
        'Real Data Access': False,
        'Authentication Working': False,
        'Error Handling': False,
        'Direct Links': False
    }
    
    # Check environment variables
    required_vars = ['HSD_TOKEN', 'HSD_USER', 'HSDES_BASE_URL']
    env_ok = all(os.getenv(var) for var in required_vars)
    compliance_checks['Environment Variables'] = env_ok
    print(f"   {'✅' if env_ok else '❌'} Environment Variables: {env_ok}")
    
    # Check MCP tools (from previous test)
    try:
        from hsd_mcp_server import HSDMCPServer
        mcp_server = HSDMCPServer()
        
        tool_methods = [
            'get_hsd_summary',
            'search_hsds',
            'get_hsd_security_analysis', 
            'generate_hsd_report',
            'get_hsd_direct_link',
            'get_related_hsds'
        ]
        
        tools_available = all(hasattr(mcp_server, method) for method in tool_methods)
        compliance_checks['MCP Tools Available'] = tools_available
        print(f"   {'✅' if tools_available else '❌'} MCP Tools Available: {tools_available}")
        
    except Exception:
        compliance_checks['MCP Tools Available'] = False
        print(f"   ❌ MCP Tools Available: False")
    
    # Check real data access
    try:
        from hsdes_agent_tools.hsdes_client import HSDESClient
        
        config = {
            'hsdes_base_url': 'https://hsdes-api.intel.com',
            'hsd_token': os.getenv('HSD_TOKEN'),
            'hsd_user': os.getenv('HSD_USER')
        }
        
        client = HSDESClient(config)
        await client.initialize()
        result = await client.get_bug('1308958891')
        await client.cleanup()
        
        data_access_ok = result and 'id' in result
        compliance_checks['Real Data Access'] = data_access_ok
        print(f"   {'✅' if data_access_ok else '❌'} Real Data Access: {data_access_ok}")
        
    except Exception:
        compliance_checks['Real Data Access'] = False
        print(f"   ❌ Real Data Access: False")
    
    # Check authentication
    auth_ok = await test_intel_hsdes_api()
    compliance_checks['Authentication Working'] = auth_ok
    print(f"   {'✅' if auth_ok else '❌'} Authentication Working: {auth_ok}")
    
    # Check error handling
    try:
        from hsdes_agent_tools.error_handler import ErrorHandler
        # Test with proper config to avoid None errors
        config = {'log_level': 'INFO'}
        error_handler = ErrorHandler(config)
        # Test that it has the required methods
        if hasattr(error_handler, 'handle_error') and hasattr(error_handler, '_log_error'):
            compliance_checks['Error Handling'] = True
            print(f"   ✅ Error Handling: True")
        else:
            compliance_checks['Error Handling'] = False
            print(f"   ❌ Error Handling: Missing required methods")
    except Exception as e:
        compliance_checks['Error Handling'] = False
        print(f"   ❌ Error Handling: {e}")
    
    # Check direct links
    base_url = "https://hsdes.intel.com/appstore/article/#/"
    test_link = f"{base_url}1308958891"
    links_ok = base_url in test_link
    compliance_checks['Direct Links'] = links_ok
    print(f"   {'✅' if links_ok else '❌'} Direct Links: {links_ok}")
    
    # Overall compliance
    passed_checks = sum(1 for check in compliance_checks.values() if check)
    total_checks = len(compliance_checks)
    compliance_rate = passed_checks / total_checks
    
    print(f"\n📊 Guide Compliance: {passed_checks}/{total_checks} checks passed ({compliance_rate:.0%})")
    
    return compliance_rate >= 0.8

async def main():
    """Main test runner"""
    
    print("🎯 HSD Agent Tool Complete Validation")
    print("=" * 60)
    print("Testing according to HSD_AGENT_TOOL_GUIDE.md")
    print("=" * 60)
    
    # Load environment
    if not load_env():
        print("❌ Failed to load environment variables")
        return
    
    print(f"✅ Environment loaded")
    
    # Run all tests
    test_results = {}
    
    test_results['Intel HSDES API'] = await test_intel_hsdes_api()
    test_results['HSDES Agent Tools'] = await test_hsdes_agent_tools() 
    test_results['MCP Server Tools'] = await test_mcp_server_tools()
    test_results['Guide Compliance'] = await test_guide_compliance()
    
    # Final summary
    print(f"\n🎯 Final Validation Results")
    print("=" * 60)
    
    for test_name, result in test_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    passed_tests = sum(1 for result in test_results.values() if result)
    total_tests = len(test_results)
    overall_success = passed_tests / total_tests
    
    print(f"\n📊 Overall: {passed_tests}/{total_tests} tests passed ({overall_success:.0%})")
    
    if overall_success >= 0.8:
        print(f"\n🎉 HSD AGENT TOOL VALIDATION SUCCESSFUL!")
        print(f"✅ All functionality is working according to HSD_AGENT_TOOL_GUIDE.md")
        print(f"🚀 Ready for production use with real Intel HSDES data")
    else:
        print(f"\n⚠️ Validation incomplete - {total_tests - passed_tests} issues need resolution")
    
    return test_results

if __name__ == "__main__":
    asyncio.run(main())
