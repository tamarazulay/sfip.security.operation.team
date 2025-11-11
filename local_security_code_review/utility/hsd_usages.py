#!/usr/bin/env python3
"""
HSD Data Fetcher API
Simple API to fetch HSD data and save to workspace folder
"""

import asyncio
import sys
import os
from pathlib import Path

# Add parent tools directory to Python path
parent_dir = Path(__file__).parent.parent
tools_dir = parent_dir / "tools"
sys.path.insert(0, str(tools_dir))

# Import the HSD MCP Server
from hsd_mcp_server import HSDMCPServer

# Workspace folder for output files
WORKSPACE_DIR = parent_dir / "workspace"


async def get_hsd_data(hsd_id: str) -> str:
    """
    Fetch HSD raw data and save to workspace folder
    
    Args:
        hsd_id: HSD identifier (e.g., "13013930923")
    
    Returns:
        Path to saved file or error message
    """
    print(f"📡 Fetching HSD data for ID: {hsd_id}...")
    
    # Create workspace directory if it doesn't exist
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create HSD server
    server = HSDMCPServer()
    
    try:
        # Initialize connection
        await server.initialize_clients()
        
        # Fetch data
        result = await server.get_hsd_raw_data(hsd_id=hsd_id)
        
        if result and len(result) > 0:
            raw_data = result[0].text
            
            # Save to file in workspace folder
            output_file = WORKSPACE_DIR / f"hsd_{hsd_id}.txt"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"HSD Data for ID: {hsd_id}\n")
                f.write(f"Fetched at: {asyncio.get_event_loop().time()}\n")
                f.write("="*80 + "\n\n")
                f.write(raw_data)
            
            print(f"✅ HSD data saved to: {output_file}")
            return str(output_file)
        else:
            error_msg = f"❌ No data returned for HSD {hsd_id}"
            print(error_msg)
            return error_msg
            
    except Exception as e:
        error_msg = f"❌ Error fetching HSD {hsd_id}: {str(e)}"
        print(error_msg)
        return error_msg
        
    finally:
        await server.cleanup()


# Example usage
if __name__ == "__main__":
    # Example: Fetch HSD data
    HSD_ID = "13013930923"
    
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                  HSD Data Fetcher API                                      ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    result = asyncio.run(get_hsd_data(HSD_ID))
    print(f"\n📄 Result: {result}")
