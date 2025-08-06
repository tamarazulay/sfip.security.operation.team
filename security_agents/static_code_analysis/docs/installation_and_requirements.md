# Installation and Requirements - Security Vulnerability Detector Agent

## Overview

This document outlines the essential MCP (Model Context Protocol) tools and installation requirements for implementing the intelligent Security Vulnerability Detector Agent. The agent requires a comprehensive toolkit to perform autonomous code exploration, vulnerability detection, and intelligent analysis.

## Essential MCP Tools for Your Security Vulnerability Detector Agent

Based on your comprehensive plan and the available MCP ecosystem, here are the **must-have tools** organized by category with **Intel-Safe** recommendations:

### **🔍 Core Security & Vulnerability Detection**

**1. GitGuardian MCP Server** ⚠️ **REQUIRES LOGIN - NOT RECOMMENDED FOR INTEL CODE**
- **Purpose**: Secret scanning, credential detection, incident management
- **Security Concern**: Requires external authentication, sends code to third-party service
- **Intel Risk**: HIGH - Code would be transmitted to external GitGuardian servers
- **Alternative**: Use local secret scanning tools like `truffleHog` or `gitleaks`

**2. SafeDep `vet` MCP Server** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Software composition analysis, malicious package detection
- **Features**: Real-time malware detection, policy-as-code, vulnerability scanning
- **Installation**: Built-in MCP server mode in SafeDep `vet`
- **Command**: `vet server mcp --server-type sse`
- **Intel Safety**: ✅ Runs locally, no external data transmission required
- **Cost**: FREE

**3. Mobb Vibe Shield MCP** ❌ **COMMERCIAL - NOT RECOMMENDED**
- **Purpose**: Vulnerability identification and automated remediation
- **Security Concern**: Commercial service requiring authentication and external code analysis
- **Intel Risk**: HIGH - Proprietary code exposure to third-party service

### **🗃️ File System & Code Access**

**4. Filesystem MCP Server** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Secure file operations with access controls
- **Features**: Read/write files, directory operations, search capabilities, dynamic directory access control
- **Installation**: `@modelcontextprotocol/server-filesystem`
- **Intel Safety**: ✅ Completely local file operations, no external connectivity
- **Cost**: FREE - Official Microsoft/OpenAI MCP server

**5. Git MCP Server** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Git repository interaction and automation
- **Features**: Status, diff, commit operations, branch management
- **Installation**: `uvx mcp-server-git`
- **Intel Safety**: ✅ Local git operations only, no external git service connectivity required
- **Cost**: FREE

### **🤖 AI & Analysis Enhancement**

**6. Memory MCP Server** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Knowledge graph-based persistent memory
- **Features**: Stores and recalls analysis context across sessions
- **Installation**: `@modelcontextprotocol/server-memory`
- **Intel Safety**: ✅ Local memory storage, no external transmission
- **Cost**: FREE - Official Microsoft/OpenAI MCP server

**7. Sequential Thinking MCP Server** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Dynamic problem-solving through thought sequences
- **Features**: Enhanced reasoning capabilities for complex security analysis
- **Installation**: `@modelcontextprotocol/server-sequential-thinking`
- **Intel Safety**: ✅ Local processing only, no external AI service calls
- **Cost**: FREE - Official Microsoft/OpenAI MCP server

### **🔧 Development & Integration Tools**

**8. GitHub MCP Server** ⚠️ **REQUIRES GITHUB ACCESS - CONDITIONAL INTEL SAFETY**
- **Purpose**: Official GitHub integration
- **Features**: Repository management, issue tracking, PR analysis
- **Installation**: Official GitHub MCP server
- **Intel Safety**: ⚠️ Safe only for public repositories or approved GitHub Enterprise instances
- **Cost**: FREE (with GitHub account)
- **Recommendation**: Use only with Intel-approved GitHub Enterprise or public repos

**9. Docker MCP Server** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Container analysis and management
- **Features**: Container scanning, image analysis
- **Intel Safety**: ✅ Local Docker operations, no external registry required
- **Cost**: FREE

### **📊 Data & Reporting**

**10. Database MCP Servers** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Store analysis results, vulnerability data, patterns
- **Features**: Query historical data, store learning outcomes
- **Options**: PostgreSQL, SQLite, MySQL
- **Intel Safety**: ✅ Local database instances, no external cloud database required
- **Cost**: FREE (open-source databases)
- **Recommendation**: Use SQLite for single-user or PostgreSQL for team environments

**11. Elasticsearch MCP Server** ⚠️ **COMPLEX SETUP - LOCAL DEPLOYMENT SAFE**
- **Purpose**: Log analysis and search capabilities
- **Features**: Parse CI/CD logs, search vulnerability patterns
- **Intel Safety**: ⚠️ Safe only with local Elasticsearch deployment
- **Cost**: FREE (open-source version)
- **Note**: Requires proper configuration to prevent external data transmission

### **🔍 Static Analysis & Code Quality**

**12. Language Server MCP** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Semantic code analysis and navigation
- **Features**: Go-to-definition, references, diagnostics
- **Intel Safety**: ✅ Local language server protocol, no external connectivity
- **Cost**: FREE
- **Examples**: TypeScript Language Server, Python Language Server, Go Language Server

**13. Code Context Provider MCP** ✅ **INTEL-SAFE - FREE & LOCAL**
- **Purpose**: Code analysis and symbol extraction
- **Features**: Directory structure analysis, code symbol extraction
- **Intel Safety**: ✅ Local code analysis only
- **Cost**: FREE

## 🟢 **RECOMMENDED INTEL-SAFE MCP STACK**

### **Tier 1: Core Safe Tools (Immediate Implementation)**
1. **Filesystem MCP Server** - Local file operations
2. **Git MCP Server** - Local git operations
3. **Memory MCP Server** - Local context storage
4. **Sequential Thinking MCP Server** - Local reasoning enhancement
5. **SafeDep Vet MCP Server** - Local dependency analysis

### **Tier 2: Extended Safe Tools (Phase 2)**
6. **Docker MCP Server** - Local container analysis
7. **Language Server MCP** - Local semantic analysis
8. **SQLite/PostgreSQL MCP** - Local data storage
9. **Code Context Provider MCP** - Local code analysis

### **🔴 AVOID FOR INTEL CODE**
- **GitGuardian MCP** - Requires external authentication and code transmission
- **Mobb Vibe Shield** - Commercial service with external code analysis
- **Any cloud-based vulnerability scanners** - External code transmission
- **Third-party AI services** - Potential code exposure

## Installation Guide

### Prerequisites

Before installing the MCP servers, ensure you have the following prerequisites:

1. **uv**: Package installation and dependency management
   - Install: `curl -LsSf https://astral.sh/uv/install.sh | sh`
   - Documentation: https://docs.astral.sh/uv/getting-started/installation/

2. **Node.js and npm**: For Node.js-based MCP servers
   - Install: https://nodejs.org/

3. **Python 3.8+**: For Python-based MCP servers

4. **Docker**: For containerized MCP servers (optional)

### Phase 1: Core Foundation (Immediate Implementation)

Create your MCP configuration file (e.g., `~/.cursor/mcp.json` for Cursor or `claude_desktop_config.json` for Claude Desktop):

```json
{
  "mcpServers": {
    "gitguardian": {
      "command": "uvx",
      "args": [
        "--from", 
        "git+https://github.com/GitGuardian/gg-mcp.git", 
        "developer-mcp-server"
      ],
      "env": {
        "GITGUARDIAN_URL": "https://dashboard.gitguardian.com"
      }
    },
    "filesystem": {
      "command": "npx",
      "args": [
        "-y", 
        "@modelcontextprotocol/server-filesystem", 
        "${workspaceFolder}"
      ]
    },
    "git": {
      "command": "uvx",
      "args": ["mcp-server-git"]
    },
    "safedep-vet": {
      "command": "vet",
      "args": ["server", "mcp", "--server-type", "sse"]
    }
  }
}
```

### Phase 2: Intelligence Enhancement

Add these servers to enhance your agent's capabilities:

```json
{
  "mcpServers": {
    "memory": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-memory"]
    },
    "sequential-thinking": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"]
    },
    "github": {
      "command": "npx",
      "args": ["-y", "@github/github-mcp-server"]
    }
  }
}
```

### Phase 3: Advanced Analysis

Add specialized analysis tools:

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": ["-y", "mcp-server-postgres"],
      "env": {
        "DATABASE_URL": "postgresql://user:password@localhost:5432/security_db"
      }
    },
    "elasticsearch": {
      "command": "npx",
      "args": ["-y", "elasticsearch-mcp-server"],
      "env": {
        "ELASTICSEARCH_URL": "http://localhost:9200"
      }
    }
  }
}
```

## Environment Setup

### 1. GitGuardian Configuration

Set up GitGuardian authentication:

```bash
# Set environment variables
export GITGUARDIAN_URL="https://dashboard.gitguardian.com"
export GITGUARDIAN_CLIENT_ID="ggshield_oauth"

# For EU instance
export GITGUARDIAN_URL="https://dashboard.eu1.gitguardian.com"

# For self-hosted
export GITGUARDIAN_URL="https://dashboard.gitguardian.mycorp.local"
```

### 2. SafeDep Vet Setup

Install and configure SafeDep vet:

```bash
# Install via Homebrew (macOS/Linux)
brew install safedep/tap/vet

# Or download binary from releases
# https://github.com/safedep/vet/releases

# Set up API key for malicious package detection (optional)
vet cloud quickstart

# Start MCP server
vet server mcp --server-type sse
```

### 3. Database Setup

Set up PostgreSQL for persistent storage:

```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib  # Ubuntu/Debian
brew install postgresql  # macOS

# Create database
createdb security_analysis_db

# Set environment variable
export DATABASE_URL="postgresql://user:password@localhost:5432/security_analysis_db"
```

## Custom MCP Server Development

Based on your plan, you should also develop these **custom MCP servers**:

### 1. HSDes Integration MCP Server

```python
# hsdes_mcp_server.py
from mcp import MCPServer, Tool
import asyncio

class HSDESMCPServer(MCPServer):
    def __init__(self):
        super().__init__("hsdes-integration")
        self.hsdes_client = HSDESClient()
    
    @Tool("fetch_bug_data")
    async def fetch_bug_data(self, bug_id: str):
        """Fetch bug details from HSDes"""
        return await self.hsdes_client.get_bug(bug_id)
    
    @Tool("analyze_affected_files")
    async def analyze_affected_files(self, bug_data: dict):
        """Extract and analyze files affected by bug"""
        # Implementation here
        pass
```

### 2. CVE Database MCP Server

```python
# cve_mcp_server.py
from mcp import MCPServer, Tool
import requests

class CVEMCPServer(MCPServer):
    def __init__(self):
        super().__init__("cve-database")
        self.nvd_api = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    
    @Tool("search_cves")
    async def search_cves(self, keyword: str, severity: str = None):
        """Search CVE database for vulnerabilities"""
        # Implementation here
        pass
    
    @Tool("get_cve_details")
    async def get_cve_details(self, cve_id: str):
        """Get detailed information about a specific CVE"""
        # Implementation here
        pass
```

### 3. Firmware Analysis MCP Server

```python
# firmware_mcp_server.py
from mcp import MCPServer, Tool

class FirmwareMCPServer(MCPServer):
    def __init__(self):
        super().__init__("firmware-analysis")
    
    @Tool("analyze_hal_vulnerabilities")
    async def analyze_hal_vulnerabilities(self, file_path: str):
        """Analyze Hardware Abstraction Layer vulnerabilities"""
        # Implementation here
        pass
    
    @Tool("check_boot_sequence")
    async def check_boot_sequence(self, boot_files: list):
        """Check boot sequence for security flaws"""
        # Implementation here
        pass
```

## Verification and Testing

### 1. Verify MCP Server Installation

```bash
# Test GitGuardian MCP server
uvx --from git+https://github.com/GitGuardian/gg-mcp.git developer-mcp-server --help

# Test SafeDep vet
vet version

# Test filesystem server
npx @modelcontextprotocol/server-filesystem --help
```

### 2. Test MCP Integration

Use the MCP inspector to test your servers:

```bash
# Install MCP inspector
npm install -g @modelcontextprotocol/inspector

# Test GitGuardian server
npx @modelcontextprotocol/inspector uvx --from git+https://github.com/GitGuardian/gg-mcp.git developer-mcp-server

# Test filesystem server
npx @modelcontextprotocol/inspector npx -y @modelcontextprotocol/server-filesystem /path/to/workspace
```

## Security Considerations

### 1. Access Control

- Configure filesystem server with restricted directory access
- Use environment variables for sensitive credentials
- Implement proper authentication for database connections

### 2. Network Security

- Use HTTPS for all external API communications
- Configure firewall rules for database access
- Implement rate limiting for API calls

### 3. Data Protection

- Encrypt sensitive data at rest and in transit
- Implement proper logging and audit trails
- Regular security updates for all components

## Troubleshooting

### Common Issues

1. **MCP Server Not Starting**
   ```bash
   # Check logs
   tail -f ~/.cursor/logs/mcp*.log  # For Cursor
   tail -f ~/Library/Logs/Claude/mcp*.log  # For Claude Desktop
   ```

2. **Authentication Failures**
   - Verify environment variables are set correctly
   - Check API keys and tokens
   - Ensure proper permissions for file access

3. **Network Connectivity**
   - Test external API endpoints
   - Check firewall and proxy configurations
   - Verify DNS resolution

### Debugging Commands

```bash
# Debug GitGuardian
export GITGUARDIAN_DEBUG=true

# Debug SafeDep vet
export VET_DEBUG=true

# Test MCP connectivity
curl -X POST http://localhost:3000/mcp/test
```

## Performance Optimization

### 1. Resource Management

- Configure appropriate memory limits for MCP servers
- Implement connection pooling for database servers
- Use caching where appropriate

### 2. Scaling Considerations

- Consider containerizing MCP servers for scalability
- Implement load balancing for high-throughput scenarios
- Monitor resource usage and performance metrics

## Conclusion

This installation and requirements guide provides everything needed to set up your intelligent security vulnerability detector agent with the essential MCP tools. The phased approach allows for gradual implementation while maintaining system stability and security.

The combination of existing MCP servers and custom implementations creates a powerful, extensible platform for autonomous security analysis that aligns perfectly with your architectural vision.

---

*Last updated: July 28, 2025*
