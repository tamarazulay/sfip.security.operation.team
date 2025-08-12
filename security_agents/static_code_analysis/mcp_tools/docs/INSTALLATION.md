# 📦 MCP Server Installation & Setup Guide

## 🚀 **Quick Start**

### **Prerequisites**
- Python 3.10+
- Intel network access with proxy configuration
- GitHub token with intel-restricted repository access

### **Installation**
```bash
# 1. Install required packages
pip install mcp-python aiohttp

# 2. Set environment variables
export GITHUB_TOKEN="your_github_token_here"
export WORKSPACE_FOLDER="/home/levyi/idan_agents/static_code_analysis"

# 3. Verify proxy configuration
env | grep -i proxy
```

### **Quick Test**
```bash
cd /home/levyi/idan_agents/static_code_analysis
python mcp_tools/tests/comprehensive_mcp_tests.py
```

## 🔧 **Configuration**

### **GitHub Token Setup**
1. Generate token at: https://github.com/settings/tokens
2. Required scopes: `repo`, `read:org`, `user`, `workflow`
3. Ensure access to `intel-restricted` repositories
4. Set as environment variable: `export GITHUB_TOKEN="${GITHUB_TOKEN}"`

### **Proxy Configuration**
Intel proxy settings are automatically detected from environment:
- `HTTP_PROXY=http://proxy-dmz.intel.com:912`
- `HTTPS_PROXY=http://proxy-dmz.intel.com:912`
- `NO_PROXY=intel.com,.intel.com,10.0.0.0/8,192.168.0.0/16,localhost,.local,127.0.0.0/8,172.16.0.0/12,134.134.0.0/16`

## 🎯 **Usage Examples**

### **Basic GitHub Access**
```python
from mcp_tools.intel_safe_mcp_server import IntelSafeMCPServer

# Initialize server
server = IntelSafeMCPServer(github_token=os.getenv("GITHUB_TOKEN"))

# Get file from Intel firmware repo
result = await server.github_get_file(
    "intel-restricted/firmware.security.ese.core",
    "README.md"
)
print(result[0].text)
```

### **Search Security Code**
```python
# Search for encryption functions
result = await server.github_search_code(
    "intel-restricted/firmware.security.ese.core",
    "aes_encrypt",
    "c"
)
```

### **Download Files**
```python
# Download firmware file for analysis
result = await server.github_download_file(
    "intel-restricted/firmware.security.ese.core",
    "fw/src/modules/crypto/aes.c",
    "analysis/crypto/aes.c"
)
```

## 🧪 **Testing & Validation**

### **Run All Tests**
```bash
python mcp_tools/tests/comprehensive_mcp_tests.py
```

### **Expected Results**
- Import Tests: All servers should load successfully
- GitHub Tests: Intel firmware repository should be accessible
- Security Tests: Repository validation should work
- Success Rate: >90%

## 🔒 **Security Notes**

### **Repository Access**
- Only authorized Intel repositories are accessible
- Read-only operations enforced
- No external writes or pushes possible

### **Network Security**
- All traffic goes through Intel proxy
- Corporate firewall compatibility
- No unauthorized external access

## 📋 **Troubleshooting**

### **Common Issues**
1. **Token Authentication**: Verify token has intel-restricted access
2. **Proxy Connectivity**: Check Intel network configuration
3. **Import Errors**: Ensure mcp-python package installed
4. **Timeout Issues**: Corporate network may need longer timeouts

### **Debug Commands**
```bash
# Test GitHub API connectivity
curl -H "Authorization: token ${GITHUB_TOKEN}" https://api.github.com/repos/intel-restricted/firmware.security.ese.core

# Check proxy settings
env | grep -i proxy

# Verify Python packages
pip list | grep mcp
```

---

**✅ Your MCP server should now be ready for Intel firmware repository access!**
