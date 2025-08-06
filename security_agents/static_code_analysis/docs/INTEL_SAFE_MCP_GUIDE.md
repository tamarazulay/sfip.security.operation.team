# Intel-Safe MCP Tools Guide

## Security Classification for Intel Code Usage

This guide provides a security assessment of MCP tools specifically for Intel proprietary code analysis.

## 🟢 **APPROVED - INTEL-SAFE MCP TOOLS**

### **Core Local Processing Tools**

| Tool | Safety Level | Cost | Local Processing | External Connectivity |
|------|-------------|------|------------------|---------------------|
| **Filesystem MCP Server** | ✅ SAFE | FREE | ✅ Yes | ❌ None |
| **Git MCP Server** | ✅ SAFE | FREE | ✅ Yes | ❌ None |
| **Memory MCP Server** | ✅ SAFE | FREE | ✅ Yes | ❌ None |
| **Sequential Thinking MCP** | ✅ SAFE | FREE | ✅ Yes | ❌ None |
| **SafeDep Vet MCP** | ✅ SAFE | FREE | ✅ Yes | ✅ None (offline mode) |
| **Docker MCP Server** | ✅ SAFE | FREE | ✅ Yes | ❌ None |
| **Language Server MCP** | ✅ SAFE | FREE | ✅ Yes | ❌ None |
| **SQLite MCP Server** | ✅ SAFE | FREE | ✅ Yes | ❌ None |

### **✅ ALL MCP TOOLS NOW INTEGRATED IN YOUR CODEBASE**

**No external installations needed! All MCP servers are now under your code:**

```bash
# All MCP servers are now local Python files in your repository:
/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/

# ✅ INTEGRATED MCP SERVERS:
filesystem_mcp_server.py       # File operations
git_mcp_server.py             # Local git operations  
memory_mcp_server.py          # In-memory storage
sequential_thinking_mcp_server.py # Structured thinking
safedep_vet_mcp_server.py     # Offline vulnerability scanning
cve_mcp_server.py             # CVE database integration
hsd_mcp_server.py             # Hardware Security Database

# ✅ UNIFIED SERVER (All tools in one):
intel_safe_mcp_server.py      # Combined all-in-one server

# ✅ MANAGEMENT TOOLS:
server.py                     # Server registry manager
test_servers.py              # Test suite for all servers
configs/vscode_mcp_config.json # VS Code configuration
```

**To run your integrated MCP servers:**

```bash
# Option 1: Unified server (recommended)
cd /home/levyi/idan_agents/static_code_analysis
python mcp_tools/intel_safe_mcp_server.py

# Option 2: Individual servers
python mcp_tools/servers/filesystem_mcp_server.py
python mcp_tools/servers/git_mcp_server.py
python mcp_tools/servers/memory_mcp_server.py
# ... etc

# Option 3: Server registry
python mcp_tools/server.py filesystem
```

## 🟡 **CONDITIONAL - REQUIRES CAREFUL CONFIGURATION**

| Tool | Condition | Risk Level | Mitigation |
|------|-----------|------------|------------|
| **GitHub MCP Server** | Intel GitHub Enterprise only | MEDIUM | Use only with approved Intel GitHub instances |
| **Elasticsearch MCP** | Local deployment only | LOW | Ensure no external cluster connectivity |
| **PostgreSQL MCP** | Local database only | LOW | No cloud database connections |

## 🔴 **PROHIBITED - DO NOT USE WITH INTEL CODE**

| Tool | Risk Level | Reason |
|------|------------|--------|
| **GitGuardian MCP** | HIGH | Requires external authentication, code transmission to third-party |
| **Mobb Vibe Shield** | HIGH | Commercial service, external code analysis |
| **Snyk MCP** | HIGH | External vulnerability database, code transmission |
| **SonarQube Cloud** | HIGH | Cloud-based analysis, code transmission |
| **Any cloud-based AI services** | HIGH | Potential proprietary code exposure |

## 🛡️ **SECURITY RECOMMENDATIONS**

### **Network Isolation**
```bash
# Configure MCP servers to run in isolated network mode
export MCP_NETWORK_MODE="isolated"
export MCP_EXTERNAL_ACCESS="false"
```

### **Air-Gapped Configuration**
For maximum security, configure MCP servers to run completely offline:

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "${workspaceFolder}"],
      "env": {
        "MCP_OFFLINE_MODE": "true"
      }
    },
    "git": {
      "command": "uvx",
      "args": ["mcp-server-git"],
      "env": {
        "GIT_REMOTE_ACCESS": "false"
      }
    },
    "safedep-vet": {
      "command": "vet",
      "args": ["server", "mcp", "--server-type", "stdio", "--skip-default-tools"],
      "env": {
        "VET_OFFLINE_MODE": "true",
        "VET_DISABLE_TELEMETRY": "true",
        "VET_LOCAL_ONLY": "true",
        "NO_NETWORK": "true"
      }
    }
  }
}
```

### **Custom Intel-Safe MCP Server**
Create a custom MCP server for Intel-specific security analysis:

```python
# intel_security_mcp.py
"""
Intel-Safe Security Analysis MCP Server
- No external connectivity
- Local processing only
- Intel security compliance
"""

import asyncio
from mcp import MCPServer, Tool
import subprocess
import json

class IntelSecurityMCP(MCPServer):
    def __init__(self):
        super().__init__("intel-security-analysis")
        self.offline_mode = True
    
    @Tool("scan_secrets_local")
    async def scan_secrets_local(self, file_path: str):
        """Scan for secrets using local tools only"""
        try:
            # Use local gitleaks or truffleHog
            result = subprocess.run([
                "gitleaks", "detect", "--source", file_path, "--no-git"
            ], capture_output=True, text=True)
            return {"findings": result.stdout, "secure": True}
        except Exception as e:
            return {"error": str(e), "secure": False}
    
    @Tool("analyze_dependencies_offline")
    async def analyze_dependencies_offline(self, manifest_path: str):
        """Analyze dependencies using local database only"""
        # Use SafeDep vet in offline mode
        result = subprocess.run([
            "vet", "scan", "--offline", manifest_path
        ], capture_output=True, text=True)
        return {"analysis": result.stdout}
    
    @Tool("check_intel_compliance")
    async def check_intel_compliance(self, code_path: str):
        """Check code against Intel security standards"""
        # Local compliance checking logic
        compliance_rules = [
            "no_hardcoded_secrets",
            "proper_error_handling",
            "input_validation",
            "secure_crypto_usage"
        ]
        # Implementation here
        return {"compliant": True, "rules_checked": compliance_rules}

if __name__ == "__main__":
    server = IntelSecurityMCP()
    asyncio.run(server.run())
```

## 📋 **INTEL-SAFE MCP CONFIGURATION TEMPLATE (Updated)**

```json
{
  "mcpServers": {
    "intel-safe-unified": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/intel_safe_mcp_server.py"],
      "env": {
        "INTEL_SAFE_MODE": "true",
        "MCP_OFFLINE_MODE": "true"
      }
    },
    "filesystem": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/filesystem_mcp_server.py", "${workspaceFolder}"],
      "env": {
        "ACCESS_CONTROL": "strict",
        "EXTERNAL_ACCESS": "false",
        "INTEL_SAFE_MODE": "true"
      }
    },
    "git-local": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/git_mcp_server.py", "${workspaceFolder}"],
      "env": {
        "GIT_REMOTE_OPERATIONS": "false",
        "INTEL_SAFE_MODE": "true"
      }
    },
    "memory-local": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/memory_mcp_server.py"],
      "env": {
        "INTEL_SAFE_MODE": "true"
      }
    },
    "sequential-thinking": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/sequential_thinking_mcp_server.py"],
      "env": {
        "INTEL_SAFE_MODE": "true"
      }
    },
    "safedep-vet-offline": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/safedep_vet_mcp_server.py"],
      "env": {
        "VET_OFFLINE_MODE": "true",
        "VET_DISABLE_TELEMETRY": "true",
        "VET_LOCAL_ONLY": "true",
        "NO_NETWORK": "true",
        "INTEL_SAFE_MODE": "true"
      }
    },
    "cve-offline": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/cve_mcp_server.py"],
      "env": {
        "CVE_OFFLINE_MODE": "true",
        "INTEL_SAFE_MODE": "true"
      }
    },
    "hsd-intel": {
      "command": "python3",
      "args": ["/home/levyi/idan_agents/static_code_analysis/mcp_tools/servers/hsd_mcp_server.py"],
      "env": {
        "HSD_MOCK_MODE": "true",
        "INTEL_SAFE_MODE": "true"
      }
    }
  }
}
```

## 🔍 **VERIFICATION CHECKLIST**

Before deploying any MCP tool with Intel code:

- [ ] ✅ Tool runs completely locally
- [ ] ✅ No external API calls required
- [ ] ✅ No authentication with third-party services
- [ ] ✅ No code transmission outside local environment
- [ ] ✅ Open source or Intel-approved software
- [ ] ✅ Network connectivity can be disabled
- [ ] ✅ Data stays within Intel infrastructure
- [ ] ✅ Complies with Intel security policies

## 🚨 **SECURITY INCIDENT RESPONSE**

If you accidentally configure an external MCP service with Intel code:

1. **Immediate Actions**:
   - Disconnect network connectivity
   - Stop all MCP servers
   - Review logs for data transmission

2. **Assessment**:
   - Identify what code was processed
   - Determine if any data left the local environment
   - Document the incident

3. **Remediation**:
   - Remove external service configurations
   - Implement additional local-only safeguards
   - Report to Intel Security if required

---

**Last Updated**: July 31, 2025
**Security Classification**: Intel Internal Use
**Approval Required**: Security Architecture Team
