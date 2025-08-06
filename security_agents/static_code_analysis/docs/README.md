# CVE MCP Server Test Suite

This directory contains comprehensive tests for the CVE MCP Server functionality.

## Test Files

### 1. `test_mcp_basic.py`
- **Purpose**: Basic functionality testing of the CVE MCP Server
- **Tests**: Protocol communication, tool registration, error handling
- **Usage**: `python test_mcp_basic.py`

### 2. `test_mcp_client.py`
- **Purpose**: Simple MCP client test for basic server validation
- **Tests**: Connection, tool listing, basic tool calls
- **Usage**: `python test_mcp_client.py`

### 3. `test_mcp_cve_detailed.py`
- **Purpose**: Detailed testing with known CVEs and comprehensive functionality
- **Tests**: Known CVE queries, search functionality, all tool validation
- **Usage**: `python test_mcp_cve_detailed.py`

### 4. `test_results_summary.py`
- **Purpose**: Display comprehensive test results summary
- **Tests**: Summary of all test outcomes and system status
- **Usage**: `python test_results_summary.py`

## Running Tests

### From the test directory:
```bash
cd static_code_analysis/test

# Run basic functionality tests
../../.venv/bin/python test_mcp_basic.py

# Run detailed CVE tests
../../.venv/bin/python test_mcp_cve_detailed.py

# View test results summary
../../.venv/bin/python test_results_summary.py
```

### Prerequisites
- Virtual environment activated (../../.venv/bin/python)
- MCP dependencies installed
- CVE MCP Server (../../cve_mcp_server.py) available
- Network access for full functionality testing

## Test Results Status
✅ **All tests passing**
✅ **MCP protocol working correctly**
✅ **CVE data retrieval functional**
✅ **Error handling robust**
✅ **Ready for production deployment**

## Notes
- Tests use relative paths (../../cve_mcp_server.py) to locate the MCP server
- Network timeouts are expected without proper proxy configuration
- CLI version tests can be run from the parent directory to verify network functionality
