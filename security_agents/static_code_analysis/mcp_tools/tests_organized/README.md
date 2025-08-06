# MCP Tools Organized Test Suite

Beautiful, organized test structure for Intel MCP (Model Context Protocol) security agents ecosystem.

## 📁 Test Structure

```
tests_organized/
├── unit_tests/                    # Individual MCP server testing
│   ├── test_cve_mcp_server.py    # CVE vulnerability database tests
│   ├── test_hsd_mcp_server.py    # Intel Hardware Security Database tests
│   └── test_safedep_vet_mcp_server.py  # Dependency vulnerability scanner tests
├── integration_tests/             # Multi-server integration testing
│   └── test_github_vet_integration.py  # GitHub + SafeDep Vet workflow tests
├── security_analysis/             # Real-world security analysis scenarios
│   ├── test_s3m_security_analysis.py   # S3M firmware security analysis
│   └── test_cse_security_analysis.py   # CSE repository security analysis
├── comprehensive/                 # Full ecosystem validation
│   └── test_all_mcp_servers.py   # Complete MCP ecosystem tests
└── run_all_tests.py              # Master test runner
```

## 🎯 Test Categories

### 🔧 Unit Tests
Individual MCP server functionality testing:
- **CVE MCP Server**: Vulnerability database lookups, CVE details, security searches
- **HSD MCP Server**: Intel Hardware Security Database integration, issue tracking
- **SafeDep Vet MCP Server**: Dependency vulnerability analysis, code snippet scanning

### 🔗 Integration Tests
Multi-server workflow validation:
- **GitHub + SafeDep Vet**: Repository analysis pipeline, file content security scanning
- **Cross-server data flow**: Memory storage, sequential analysis workflows

### 🔒 Security Analysis
Real-world security scenarios:
- **S3M Firmware Analysis**: Intel S3M repository security validation
- **CSE Repository Analysis**: Comprehensive security analysis of Intel CSE codebase
- **Vulnerability Assessment**: End-to-end security analysis workflows

### 🏆 Comprehensive Tests
Complete ecosystem validation:
- **All MCP Servers**: Import testing, instantiation, basic functionality
- **Error Handling**: Edge cases, invalid input handling
- **Integration Scenarios**: Cross-server communication and data flow

## 🚀 Running Tests

### Run All Tests
```bash
# Execute complete test suite
cd /home/levyi/security_agents/static_code_analysis/mcp_tools/tests_organized
/home/levyi/security_agents/.venv/bin/python run_all_tests.py
```

### Run Individual Test Categories
```bash
# Unit tests only
/home/levyi/security_agents/.venv/bin/python unit_tests/test_cve_mcp_server.py

# Integration tests
/home/levyi/security_agents/.venv/bin/python integration_tests/test_github_vet_integration.py

# Security analysis
/home/levyi/security_agents/.venv/bin/python security_analysis/test_s3m_security_analysis.py

# Comprehensive tests
/home/levyi/security_agents/.venv/bin/python comprehensive/test_all_mcp_servers.py
```

## 📊 Test Results

Test execution generates detailed results:
- **JSON Report**: `test_execution_results.json` - Detailed test results and metrics
- **Console Output**: Real-time test progress with ✅/❌ status indicators
- **Category Breakdown**: Pass/fail rates by test category
- **Error Details**: Specific failure information for debugging

## 🔧 Test Configuration

### Environment Requirements
- **Python Environment**: `/home/levyi/security_agents/.venv/bin/python`
- **API Keys**: Azure OpenAI and GitHub tokens configured in `.env`
- **Network Access**: Intel corporate network for HSD/GitHub access
- **Dependencies**: All MCP servers properly installed and configured

### Test Timeouts
- Individual tests: 5 minutes maximum
- Comprehensive suite: ~15-20 minutes total execution time

## 📈 Success Metrics

- **Unit Tests**: 100% pass rate for individual server functionality
- **Integration Tests**: Successful cross-server communication
- **Security Analysis**: Real vulnerability detection in test scenarios
- **Comprehensive Tests**: Complete ecosystem validation

## 🛠️ Test Development

### Adding New Tests
1. Choose appropriate category (unit/integration/security/comprehensive)
2. Follow existing test patterns and naming conventions
3. Include proper error handling and success/failure logging
4. Update `run_all_tests.py` to include new test files

### Test Best Practices
- Clear test names describing functionality being tested
- Proper setup/teardown of test environments
- Meaningful success/failure criteria
- Detailed error reporting for debugging
- Timeout handling for long-running operations

## 🔍 Troubleshooting

### Common Issues
- **Import Errors**: Verify MCP server paths and Python environment
- **API Authentication**: Check Azure OpenAI and GitHub token configuration
- **Network Timeouts**: Ensure Intel corporate network connectivity
- **File Permissions**: Verify test file execution permissions

### Debug Mode
Individual test files can be run directly for detailed debugging:
```bash
cd tests_organized/unit_tests
/home/levyi/security_agents/.venv/bin/python test_cve_mcp_server.py
```

## 🎉 Success Criteria

The test suite is successful when:
- All MCP servers import and instantiate correctly
- Basic functionality tests pass for each server
- Integration workflows complete successfully
- Security analysis identifies real vulnerabilities
- No critical errors in comprehensive validation

---

**Created**: December 2024  
**Purpose**: Organized validation of Intel MCP security agents ecosystem  
**Maintainer**: Security Agents Team
