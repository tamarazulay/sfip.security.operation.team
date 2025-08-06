#!/usr/bin/env python3
"""
Real vs Mock Data Status Check for HSD 1309021481
Shows exactly what's real data and what's mock data
"""

import json
import sys
import os
from datetime import datetime

# Add parent directories to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from servers.hsd_mcp_server import HSDMCPServer
from servers.tfs_mcp_server_authentic_only import AuthenticTFSMCPServer

def print_section_header(title, char="="):
    """Print a formatted section header"""
    print(f"\n{char * 80}")
    print(f"{title:^80}")
    print(f"{char * 80}")

async def analyze_data_sources():
    """Analyze what data sources are real vs mock"""
    
    print_section_header("📊 DATA SOURCE ANALYSIS FOR HSD 1309021481")
    print(f"⏰ Analysis Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    hsd_id = "1309021481"
    
    # Test HSD Server
    print_section_header("🔍 HSD SERVER ANALYSIS", "-")
    hsd_server = HSDMCPServer()
    
    try:
        print(f"📋 Testing HSD access for {hsd_id}...")
        hsd_result = await hsd_server.get_hsd_summary(hsd_id, True, True)
        
        if hasattr(hsd_result, 'content'):
            hsd_text = hsd_result.content[0].text
        elif isinstance(hsd_result, list):
            hsd_text = hsd_result[0].text if hasattr(hsd_result[0], 'text') else str(hsd_result[0])
        else:
            hsd_text = str(hsd_result)
        
        # Analyze if it's real or mock
        is_mock = any(keyword in hsd_text.lower() for keyword in ['mock', 'demo', 'sample', 'test data'])
        
        print(f"📄 Response Length: {len(hsd_text)} characters")
        print(f"🎯 Data Type: {'🔴 MOCK DATA' if is_mock else '✅ REAL DATA'}")
        print(f"📋 HSD ID Found: {'✅' if hsd_id in hsd_text else '❌'}")
        print(f"📝 Contains Security Info: {'✅' if 'security' in hsd_text.lower() else '❌'}")
        
        # Show key fields
        print("\n📊 Key Information Extracted:")
        lines = hsd_text.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['title:', 'priority:', 'severity:', 'risk score:']):
                print(f"   {line.strip()}")
        
        hsd_status = "REAL" if not is_mock else "MOCK"
        
    except Exception as e:
        print(f"❌ HSD Error: {str(e)}")
        hsd_status = "ERROR"
        hsd_text = str(e)
    
    # Test TFS Server
    print_section_header("🔍 TFS SERVER ANALYSIS", "-")
    tfs_server = AuthenticTFSMCPServer()
    
    try:
        print("📋 Testing TFS project summary...")
        tfs_result = await tfs_server.get_tfs_project_summary("CSE")
        
        if hasattr(tfs_result, 'content'):
            tfs_text = tfs_result.content[0].text
        elif isinstance(tfs_result, list):
            tfs_text = tfs_result[0].text if hasattr(tfs_result[0], 'text') else str(tfs_result[0])
        else:
            tfs_text = str(tfs_result)
        
        # Analyze if it's real or mock
        is_mock = any(keyword in tfs_text.lower() for keyword in ['mock mode', 'mock', 'demo', 'not configured'])
        
        print(f"📄 Response Length: {len(tfs_text)} characters")
        print(f"🎯 Data Type: {'🔴 MOCK DATA' if is_mock else '✅ REAL DATA'}")
        print(f"📋 TFS URL Found: {'✅' if 'tfs-alm.intel.com' in tfs_text else '❌'}")
        print(f"📝 Connection Status: {'❌ Mock Mode' if 'mock mode' in tfs_text.lower() else '✅ Connected'}")
        
        # Show connection status
        print("\n📊 TFS Connection Information:")
        lines = tfs_text.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['client:', 'authentication:', 'connection:', 'url:']):
                print(f"   {line.strip()}")
        
        tfs_status = "REAL" if not is_mock else "MOCK"
        
    except Exception as e:
        print(f"❌ TFS Error: {str(e)}")
        tfs_status = "ERROR"
        tfs_text = str(e)
    
    # Overall Summary
    print_section_header("📋 OVERALL DATA STATUS SUMMARY")
    
    print(f"🎯 HSD 1309021481: {hsd_status}")
    print(f"🎯 TFS CSE Project: {tfs_status}")
    
    if hsd_status == "REAL" and tfs_status == "REAL":
        print("\n🎉 SUCCESS: Both systems providing REAL DATA!")
        print("✅ Ready for authentic cross-system analysis")
        
    elif hsd_status == "REAL" and tfs_status == "MOCK":
        print("\n⚠️ PARTIAL SUCCESS: HSD real, TFS mock")
        print("✅ HSD: Authentic security data available")
        print("❌ TFS: Need authentication credentials for real TFS data")
        print("\n🔧 To get real TFS data:")
        print("1. Generate a Personal Access Token (PAT) in TFS web interface")
        print("2. Add TFS_PAT=your_token_here to .env file")
        print("3. Restart the TFS MCP server")
        
    elif hsd_status == "MOCK" and tfs_status == "REAL":
        print("\n⚠️ PARTIAL SUCCESS: TFS real, HSD mock")
        print("❌ HSD: Need authentication credentials for real HSD data")
        print("✅ TFS: Authentic development data available")
        
    else:
        print("\n❌ MOCK MODE: Both systems using mock data")
        print("🔧 Need to configure authentication for both systems")
    
    print_section_header("🎯 NEXT STEPS FOR REAL DATA")
    
    if hsd_status == "REAL":
        print("✅ HSD: Already working with real data")
    else:
        print("🔧 HSD: Set HSD_API_KEY or HSDES_API_KEY in environment")
    
    if tfs_status == "REAL":
        print("✅ TFS: Already working with real data")
    else:
        print("🔧 TFS: Steps to get real TFS data:")
        print("   1. Go to https://tfs-alm.intel.com:8088/tfs/SOC_FW/")
        print("   2. User Settings → Personal Access Tokens")
        print("   3. Create new token with 'Read & write' scope")
        print("   4. Add to .env file: TFS_PAT=your_new_token")
        print("   5. Restart TFS MCP server")
    
    return hsd_status, tfs_status

def main():
    """Main function"""
    import asyncio
    
    try:
        hsd_status, tfs_status = asyncio.run(analyze_data_sources())
        
        print(f"\n📊 Final Status: HSD={hsd_status}, TFS={tfs_status}")
        
        if hsd_status == "REAL" and tfs_status == "REAL":
            print("🎉 You're working with 100% REAL DATA!")
            return 0
        elif hsd_status == "REAL" or tfs_status == "REAL":
            print("⚠️ You're working with PARTIAL real data")
            return 0
        else:
            print("❌ You're working with MOCK DATA only")
            return 1
            
    except KeyboardInterrupt:
        print("\n⚠️ Analysis interrupted")
        return 1
    except Exception as e:
        print(f"\n💥 Error: {str(e)}")
        return 1

if __name__ == "__main__":
    exit(main())
