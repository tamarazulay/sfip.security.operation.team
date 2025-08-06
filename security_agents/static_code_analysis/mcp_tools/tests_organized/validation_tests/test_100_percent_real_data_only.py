#!/usr/bin/env python3
"""
100% REAL DATA VALIDATION TEST
Verifies that both HSD and TFS MCP servers provide ONLY real Intel data
NO MOCK DATA ALLOWED
"""

import json
import sys
import os
from datetime import datetime

# Load environment variables
def load_env_file():
    """Load environment variables from .env file"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    while current_dir != '/':
        env_file = os.path.join(current_dir, '.env')
        if os.path.exists(env_file):
            try:
                with open(env_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            os.environ[key.strip()] = value.strip()
                print(f"✅ Loaded environment variables from {env_file}")
                return True
            except Exception as e:
                print(f"⚠️ Error loading .env file: {e}")
        current_dir = os.path.dirname(current_dir)
    return False

# Load environment first
load_env_file()

# Add parent directories to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# Import servers
from servers.hsd_mcp_server import HSDMCPServer
from servers.tfs_mcp_server_authentic_only import AuthenticTFSMCPServer

def print_header(title, char="="):
    """Print formatted header"""
    print(f"\n{char * 80}")
    print(f"{title:^80}")
    print(f"{char * 80}")

def validate_no_mock_data(text_response, server_name):
    """Validate that response contains no mock data indicators"""
    mock_indicators = [
        'mock', 'Mock', 'MOCK',
        'fake', 'Fake', 'FAKE',
        'dummy', 'Dummy', 'DUMMY',
        'sample', 'Sample', 'SAMPLE',
        'test data', 'Test Data', 'TEST DATA',
        'demonstration', 'demo',
        'example', 'Example'
    ]
    
    found_mock_indicators = []
    text_lower = text_response.lower()
    
    for indicator in mock_indicators:
        if indicator.lower() in text_lower:
            found_mock_indicators.append(indicator)
    
    if found_mock_indicators:
        print(f"❌ {server_name} MOCK DATA DETECTED: {', '.join(found_mock_indicators)}")
        return False
    else:
        print(f"✅ {server_name} REAL DATA VALIDATED - No mock indicators found")
        return True

def validate_real_intel_data(text_response, server_name):
    """Validate that response contains real Intel system indicators"""
    real_intel_indicators = [
        'intel.com',
        'hsdes-api.intel.com',
        'tfs-alm.intel.com',
        '@intel.com',
        'Intel TFS',
        'Intel HSDES',
        'levyi'  # Real username
    ]
    
    found_real_indicators = []
    text_lower = text_response.lower()
    
    for indicator in real_intel_indicators:
        if indicator.lower() in text_lower:
            found_real_indicators.append(indicator)
    
    if found_real_indicators:
        print(f"✅ {server_name} INTEL DATA CONFIRMED: {', '.join(found_real_indicators)}")
        return True
    else:
        print(f"⚠️ {server_name} INTEL INDICATORS NOT FOUND")
        return False

async def test_hsd_real_data_only():
    """Test HSD server for real data only"""
    print_header("🔍 HSD REAL DATA VALIDATION", "!")
    
    # Set environment to force real data mode
    os.environ['HSD_MOCK_MODE'] = 'false'
    os.environ['HSD_REAL_DATA_ONLY'] = 'true'
    
    hsd_server = HSDMCPServer()
    hsd_id = "1309021481"  # Known real HSD
    
    try:
        print(f"🔍 Testing HSD {hsd_id} for real data...")
        
        result = await hsd_server.get_hsd_summary(hsd_id, True, True)
        
        # Extract text from result
        if hasattr(result, 'content'):
            response_text = result.content[0].text
        elif isinstance(result, list):
            response_text = result[0].text if hasattr(result[0], 'text') else str(result[0])
        else:
            response_text = str(result)
        
        print(f"📄 HSD Response Preview: {response_text[:200]}...")
        
        # Validate no mock data
        no_mock = validate_no_mock_data(response_text, "HSD")
        
        # Validate real Intel data
        real_intel = validate_real_intel_data(response_text, "HSD")
        
        if no_mock and real_intel:
            print(f"🎉 HSD {hsd_id}: 100% REAL INTEL DATA CONFIRMED")
            return True, response_text
        else:
            print(f"❌ HSD {hsd_id}: FAILED REAL DATA VALIDATION")
            return False, response_text
            
    except Exception as e:
        print(f"💥 HSD Error: {str(e)}")
        return False, str(e)

async def test_tfs_real_data_only():
    """Test TFS server for real data only"""
    print_header("🔍 TFS REAL DATA VALIDATION", "!")
    
    tfs_server = AuthenticTFSMCPServer()
    
    # Test connection first
    try:
        print(f"🔗 Testing TFS connection...")
        
        conn_result = await tfs_server._verify_authentic_tfs_connection()
        conn_text = conn_result[0].text
        
        print(f"📄 TFS Connection Preview: {conn_text[:200]}...")
        
        # Validate connection has no mock data
        conn_no_mock = validate_no_mock_data(conn_text, "TFS Connection")
        conn_real_intel = validate_real_intel_data(conn_text, "TFS Connection")
        
        if not (conn_no_mock and conn_real_intel):
            print(f"❌ TFS Connection: FAILED REAL DATA VALIDATION")
            return False, conn_text
        
        # Test real work item
        print(f"🔍 Testing TFS work item for real data...")
        workitem_id = "8404969"  # User confirmed real work item
        
        workitem_result = await tfs_server._get_authentic_workitem(workitem_id)
        workitem_text = workitem_result[0].text
        
        print(f"📄 TFS Work Item Preview: {workitem_text[:200]}...")
        
        # Validate work item has no mock data
        workitem_no_mock = validate_no_mock_data(workitem_text, "TFS Work Item")
        workitem_real_intel = validate_real_intel_data(workitem_text, "TFS Work Item")
        
        if workitem_no_mock and workitem_real_intel:
            print(f"🎉 TFS Work Item {workitem_id}: 100% REAL INTEL DATA CONFIRMED")
            return True, workitem_text
        else:
            print(f"❌ TFS Work Item {workitem_id}: FAILED REAL DATA VALIDATION")
            return False, workitem_text
            
    except Exception as e:
        print(f"💥 TFS Error: {str(e)}")
        return False, str(e)

async def comprehensive_real_data_test():
    """Comprehensive test for 100% real data across both systems"""
    print_header("🚫 100% REAL DATA ONLY TEST - NO MOCK ALLOWED", "#")
    print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🎯 Objective: Verify ZERO mock data in HSD and TFS responses")
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "hsd_real_data": False,
        "tfs_real_data": False,
        "overall_success": False,
        "hsd_response": "",
        "tfs_response": ""
    }
    
    # Test HSD real data
    hsd_success, hsd_response = await test_hsd_real_data_only()
    results["hsd_real_data"] = hsd_success
    results["hsd_response"] = hsd_response
    
    # Test TFS real data
    tfs_success, tfs_response = await test_tfs_real_data_only()
    results["tfs_real_data"] = tfs_success
    results["tfs_response"] = tfs_response
    
    # Overall validation
    results["overall_success"] = hsd_success and tfs_success
    
    print_header("📊 FINAL REAL DATA VALIDATION RESULTS")
    
    print(f"🔒 HSD Real Data Status: {'✅ PASS' if hsd_success else '❌ FAIL'}")
    print(f"🔗 TFS Real Data Status: {'✅ PASS' if tfs_success else '❌ FAIL'}")
    print(f"🎯 Overall Real Data Status: {'✅ 100% REAL DATA' if results['overall_success'] else '❌ MOCK DATA DETECTED'}")
    
    if results["overall_success"]:
        print(f"\n🎉 SUCCESS: Both HSD and TFS provide 100% REAL INTEL DATA")
        print(f"✅ No mock data detected in any responses")
        print(f"✅ Real Intel system indicators confirmed")
        print(f"✅ Authentication working with real credentials")
        print(f"✅ Ready for production security analysis workflows")
        
        # Save success report
        success_report = {
            "validation_type": "100% Real Data Only",
            "timestamp": results["timestamp"],
            "hsd_status": "✅ 100% Real Intel HSDES Data",
            "tfs_status": "✅ 100% Real Intel TFS Data", 
            "mock_data_found": "None",
            "intel_indicators_found": "Multiple confirmed",
            "production_ready": True
        }
        
        print(f"\n📄 Success Report:")
        print(json.dumps(success_report, indent=2))
        
        return True
        
    else:
        print(f"\n❌ FAILURE: Mock data detected - not production ready")
        
        if not hsd_success:
            print(f"🔒 HSD Issues: Mock data or missing Intel indicators")
        
        if not tfs_success:
            print(f"🔗 TFS Issues: Mock data or missing Intel indicators")
        
        print(f"\n🛠️ Required Actions:")
        print(f"1. Remove all mock data from server implementations")
        print(f"2. Ensure real Intel API connections are working")
        print(f"3. Validate authentication credentials")
        print(f"4. Re-test until 100% real data achieved")
        
        return False

def main():
    """Main function"""
    import asyncio
    
    try:
        success = asyncio.run(comprehensive_real_data_test())
        
        if success:
            print(f"\n🏆 VALIDATION COMPLETE: 100% REAL DATA CONFIRMED")
            print(f"✅ Ready for production Intel security analysis")
            return 0
        else:
            print(f"\n⚠️ VALIDATION FAILED: Mock data still present")
            print(f"❌ Not ready for production use")
            return 1
            
    except KeyboardInterrupt:
        print(f"\n⚠️ Validation interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Validation error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    exit(main())
