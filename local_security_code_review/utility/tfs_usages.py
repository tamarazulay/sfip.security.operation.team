#!/usr/bin/env python3
"""
TFS Data Fetcher API
Simple API to fetch TFS data and save to workspace folder
"""

import asyncio
import sys
import os
from pathlib import Path
import re

# Add parent tools directory to Python path
parent_dir = Path(__file__).parent.parent
tools_dir = parent_dir / "tools"
sys.path.insert(0, str(tools_dir))

# Import the TFS MCP Server
from tfs_mcp_server_authentic_only import AuthenticTFSMCPServer

# Workspace folder for output files
WORKSPACE_DIR = parent_dir / "workspace"


async def get_tfs_data(hsd_id: str) -> str:
    """
    Fetch TFS work items related to HSD ID and save to workspace folder
    
    Args:
        hsd_id: HSD identifier to search for in TFS Classification ID (e.g., "13013930923")
    
    Returns:
        Path to saved file or error message
    """
    print(f"📡 Fetching TFS data for Classification ID: {hsd_id}...")
    
    # Create workspace directory if it doesn't exist
    WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
    
    # Create TFS server
    server = AuthenticTFSMCPServer()
    
    try:
        # Build WIQL query to search for Code Submissions with this Classification ID
        wiql_query = f"""SELECT [System.Id], [System.Title], [System.State], 
                         [Intel.CI.CodeClassification], [Intel.SCM.ClassificationID], 
                         [Intel.CI.JobState], [Intel.CI.JobURL],
                         [Intel.SCM.GitMergeCommitId], [Intel.SCM.GitPullRequestNumber],
                         [Intel.SCM.GitPullRequestURL], [Intel.SCM.GitSourceBranch]
                         FROM WorkItems 
                         WHERE [System.WorkItemType] = 'Code Submission' 
                         AND [Intel.SCM.ClassificationID] = '{hsd_id}'
                         AND [System.TeamProject] = @project
                         ORDER BY [System.ChangedDate] DESC"""
        
        # Search for work items
        search_result = await server._search_authentic_workitems(wiql_query, limit=50)
        
        if not search_result or len(search_result) == 0:
            error_msg = f"❌ No TFS search results for Classification ID {hsd_id}"
            print(error_msg)
            return error_msg
        
        # Combine all search results (not just the first one)
        search_text = "\n\n".join([result.text for result in search_result])
        
        # Extract work item IDs and fetch details
        workitem_ids = re.findall(r'\*\*ID:\*\* (\d+)', search_text)
        
        # Build complete output
        output_lines = []
        output_lines.append(f"TFS Data for Classification ID: {hsd_id}")
        output_lines.append(f"Fetched at: {asyncio.get_event_loop().time()}")
        output_lines.append("="*80)
        output_lines.append("")
        output_lines.append("SEARCH RESULTS:")
        output_lines.append("="*80)
        output_lines.append(search_text)
        output_lines.append("")
        
        # Fetch detailed info for each work item
        if workitem_ids:
            output_lines.append("")
            output_lines.append("="*80)
            output_lines.append(f"DETAILED WORK ITEM INFORMATION ({len(workitem_ids)} items)")
            output_lines.append("="*80)
            output_lines.append("")
            
            for idx, wi_id in enumerate(workitem_ids[:20], 1):  # Limit to first 10
                print(f"  Fetching details for work item {wi_id}...")
                detail_result = await server._get_authentic_workitem(wi_id)
                
                if detail_result and len(detail_result) > 0:
                    output_lines.append(f"\n--- Work Item {idx}/{min(len(workitem_ids), 10)}: {wi_id} ---")
                    output_lines.append(detail_result[0].text)
                    output_lines.append("")
        
        # Save to file in workspace folder
        output_file = WORKSPACE_DIR / f"tfs_{hsd_id}.txt"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(output_lines))
        
        print(f"✅ TFS data saved to: {output_file}")
        return str(output_file)
        
    except Exception as e:
        error_msg = f"❌ Error fetching TFS data for {hsd_id}: {str(e)}"
        print(error_msg)
        return error_msg
        
    finally:
        await server.http_client.aclose()


# Example usage
if __name__ == "__main__":
    # Example: Fetch TFS data
    HSD_ID = "13013930923"
    
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                  TFS Data Fetcher API                                      ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    result = asyncio.run(get_tfs_data(HSD_ID))
    print(f"\n📄 Result: {result}")
