#!/usr/bin/env python3
"""
Main script using HSD and TFS utility APIs
Fetches data and saves to workspace folder
"""

import asyncio
import sys
import os
from pathlib import Path

# Add utility directory to Python path
utility_dir = Path(__file__).parent / "utility"
sys.path.insert(0, str(utility_dir))

# Add ai directory to Python path
ai_dir = Path(__file__).parent / "ai"
sys.path.insert(0, str(ai_dir))

# Import the utility functions
from hsd_usages import get_hsd_data
from tfs_usages import get_tfs_data

# Import LLM provider
from llm_provider import create_chat_model

# Workspace folder for output files
WORKSPACE_DIR = Path(__file__).parent / "workspace"


def ask_llm_question(question: str) -> str:
    """
    Ask a question to the LLM and get the answer
    
    Args:
        question: The question to ask
        
    Returns:
        The LLM's answer
    """
    print(f"🤖 Asking LLM: {question}")
    
    try:
        # Create chat model using the provider
        llm = create_chat_model(temperature=0.0)
        
        # Invoke the LLM with the question
        response = llm.invoke(question)
        
        # Extract the content from the response
        answer = response.content
        
        print(f"✅ LLM Response received")
        return answer
        
    except Exception as e:
        error_msg = f"❌ Error asking LLM: {str(e)}"
        print(error_msg)
        return error_msg


async def main():
    """Main entry point"""
    # HSD ID to fetch
    HSD_ID = "13013930923"
    
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                  Simple HSD & TFS Data Fetcher                             ║
║                  Saves data to workspace folder                            ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    print(f"📋 HSD ID: {HSD_ID}")
    print(f"📁 Output directory: {WORKSPACE_DIR}")
    print()
    
    # Check configuration
    print("🔍 Checking configuration...")
    hsd_token = os.getenv('HSD_TOKEN')
    hsd_user = os.getenv('HSD_USER')
    tfs_pat = os.getenv('TFS_PAT')
    tfs_user = os.getenv('TFS_USERNAME')
    
    has_hsd = hsd_token and hsd_user
    has_tfs = tfs_pat and tfs_user
    
    if has_hsd:
        print(f"✅ HSD credentials configured")
    else:
        print(f"⚠️  HSD credentials missing")
    
    if has_tfs:
        print(f"✅ TFS credentials configured")
    else:
        print(f"⚠️  TFS credentials missing")
    
    print()
    
    # Fetch HSD data
    if has_hsd:
        print("="*80)
        print("STEP 1: Fetching HSD Data")
        print("="*80)
        hsd_file = await get_hsd_data(HSD_ID)
        print()
    else:
        print("⚠️  Skipping HSD fetch (credentials not configured)")
        print()
    
    # Fetch TFS data
    if has_tfs:
        print("="*80)
        print("STEP 2: Fetching TFS Data")
        print("="*80)
        tfs_file = await get_tfs_data(HSD_ID)
        print()
    else:
        print("⚠️  Skipping TFS fetch (credentials not configured)")
        print()
    
    # Ask LLM a question
    print("="*80)
    print("STEP 3: Testing LLM Integration")
    print("="*80)
    question = "What are the top 3 security best practices for firmware development?"
    answer = ask_llm_question(question)
    print()
    print("💬 LLM Answer:")
    print("-" * 80)
    print(answer)
    print("-" * 80)
    print()
    
    # Summary
    print("="*80)
    print("SUMMARY")
    print("="*80)
    if has_hsd:
        print(f"📄 HSD data: {WORKSPACE_DIR}/hsd_{HSD_ID}.txt")
    if has_tfs:
        print(f"📄 TFS data: {WORKSPACE_DIR}/tfs_{HSD_ID}.txt")
    print()
    print("✅ Done!")


if __name__ == "__main__":
    print("""
╔════════════════════════════════════════════════════════════════════════════╗
║                  HSD & TFS Data Fetcher                                    ║
║            Intel HSDES & TFS Integration                                   ║
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    asyncio.run(main())
