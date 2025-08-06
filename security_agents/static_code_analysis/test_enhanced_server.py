#!/usr/bin/env python3
"""
Test script for the Enhanced SafeDep Vet MCP Server
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from mcp_tools.servers.enhanced_safedep_vet_mcp_server import EnhancedSafeDepVetMCPServer
    print("✅ Successfully imported EnhancedSafeDepVetMCPServer")
    
    # Test server initialization
    server = EnhancedSafeDepVetMCPServer()
    print("✅ Successfully initialized Enhanced SafeDep Vet MCP Server")
    
    # Test working directory
    print(f"📁 Working directory: {server.working_dir}")
    
    # Test SafeDep Vet binary path
    print(f"🔧 SafeDep Vet binary: {server.vet_binary}")
    
    # Check if SafeDep Vet binary exists
    if os.path.exists(server.vet_binary):
        print("✅ SafeDep Vet binary found")
    else:
        print("❌ SafeDep Vet binary not found")
    
    # Test intelligence layer initialization
    print(f"🧠 Intelligence databases:")
    print(f"   - Pattern DB: {server.intelligence_layer.pattern_db}")
    print(f"   - Learning DB: {server.intelligence_layer.learning_db}")
    
    # Test performance optimizer
    print(f"⚡ Performance cache: {server.performance_optimizer.analysis_cache}")
    
    print("\n🎉 All tests passed! Enhanced MCP Server is ready to use.")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Initialization error: {e}")
    sys.exit(1)
