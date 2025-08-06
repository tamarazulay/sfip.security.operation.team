# MCP Tools Directory

This directory contains all Model Context Protocol (MCP) tools for the AI agent system.

## Directory Structure

```
mcp_tools/
├── servers/           # MCP server implementations
│   ├── hsd_mcp_server.py     # HSDes integration server
│   └── cve_mcp_server.py     # CVE database integration server
├── configs/           # Configuration files
│   └── hsd_mcp_config.json   # HSD MCP server configuration
├── tests/             # Test files for MCP tools
│   ├── test_hsd_mcp_tool.py  # HSD tool tests
│   └── test_*.py             # Other test files
└── docs/              # Documentation
    ├── HSDES_TOKEN_SETUP.md  # Authentication setup guide
    ├── plan.md               # Development plan
    └── installation_and_requirements.md
```

## Available MCP Servers

### 1. HSD MCP Server (`servers/hsd_mcp_server.py`)
- **Purpose**: HSDes (Hardware Silicon Debug and Security) integration
- **Tools Available**:
  - `get_hsd_summary`: Get detailed summary of specific HSD
  - `search_hsds`: Search HSDs by various criteria
  - `get_hsd_security_analysis`: Security analysis of HSDs
  - `generate_hsd_report`: Generate comprehensive reports
  - `get_hsd_direct_link`: Get direct links to HSDs
  - `get_related_hsds`: Find related HSDs
- **Status**: ✅ Fully implemented and tested

### 2. CVE MCP Server (`servers/cve_mcp_server.py`)
- **Purpose**: CVE (Common Vulnerabilities and Exposures) database integration
- **Status**: ✅ Available for security analysis

## Quick Start

1. **Environment Setup**:
   ```bash
   export HSD_TOKEN="your_token_here"
   export HSD_USER="your_username_here"
   ```

2. **Run HSD MCP Server**:
   ```bash
   python servers/hsd_mcp_server.py
   ```

3. **Test the tools**:
   ```bash
   python tests/test_hsd_mcp_tool.py
   ```

## MCP Tools Manager Usage

Use the central management tool for easier operations:

```bash
# List all available MCP servers
python mcp_tools/mcp_tools_manager.py list

# Run the HSD MCP server
python mcp_tools/mcp_tools_manager.py run hsd

# Run all tests
python mcp_tools/mcp_tools_manager.py test

# Run specific test
python mcp_tools/mcp_tools_manager.py test hsd_mcp_tool
```

## Authentication

See `docs/HSDES_TOKEN_SETUP.md` for detailed authentication setup instructions.

## Configuration

Server configurations are stored in the `configs/` directory. Modify these files to customize server behavior.

## Development

All tests are located in the `tests/` directory. Run tests before deploying any changes to production.
