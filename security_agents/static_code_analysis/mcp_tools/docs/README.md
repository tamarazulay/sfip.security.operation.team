# 🚀 Intel-Safe MCP Server Documentation

## 📋 **Overview**

This documentation covers the complete Intel-Safe MCP (Model Context Protocol) server implementation, including GitHub integration for secure code access from Intel-restricted repositories.

## 🏗️ **Architecture**

```
mcp_tools/
├── servers/
│   ├── filesystem_mcp_server.py  # File operations
│   ├── memory_mcp_server.py      # Memory management
│   ├── sequential_thinking_mcp_server.py  # Chain-of-thought reasoning
│   ├── github_mcp_server.py      # GitHub API access (Intel firmware)
│   ├── safedep_vet_mcp_server.py # Dependency security scanning
│   ├── cve_mcp_server.py         # CVE vulnerability database
│   └── hsd_mcp_server.py         # Hardware security modules
├── intel_safe_mcp_server.py   # Unified server (all tools)
├── configs/                   # Configuration files
├── tests/                     # Test suite
└── docs/                      # Documentation
```

## 🔧 **Available MCP Tools**

### **1. GitHub Tools** 🌐
- **`github_get_file`** - Fetch specific files from repositories
- **`github_list_files`** - Browse directory structures
- **`github_search_code`** - Search for code patterns
- **`github_download_file`** - Download files to workspace

**Target Repository**: `intel-restricted/firmware.security.ese.core`

### **2. Git Tools** 📂
- **`git_status`** - Repository status
- **`git_log`** - Commit history
- **`git_diff`** - Show differences
- **`git_branch`** - List branches
- **`git_add`** - Stage files
- **`git_commit`** - Commit changes

### **3. Filesystem Tools** 📁
- **`read_file`** - Read file contents
- **`write_file`** - Write to files
- **`list_directory`** - List directory contents
- **`search_files`** - Search for files

### **4. Memory Tools** 🧠
- **`store_memory`** - Store key-value pairs
- **`retrieve_memory`** - Retrieve stored data
- **`search_memory`** - Search stored data
- **`list_memory`** - List all keys
- **`delete_memory`** - Delete entries
- **`clear_memory`** - Clear all data

### **5. Thinking Tools** 🤔
- **`start_thinking`** - Begin analysis session
- **`add_thought`** - Add structured thoughts
- **`analyze_problem`** - Problem analysis
- **`create_step_plan`** - Create action plans
- **`evaluate_options`** - Option evaluation
- **`get_thinking_summary`** - Session summary

### **6. Security Tools** 🔒
- **`scan_dependencies`** - Dependency vulnerability scan
- **`search_cves`** - CVE database search
- **`check_package`** - Package security check
- **`generate_report`** - Security reports
- **`policy_check`** - Policy validation

## 🔐 **Intel Security Configuration**

### **GitHub Access Control**
```json
{
  "authorized_repositories": [
    "intel-restricted/firmware.security.ese.core",
    "intel/*",
    "intel-restricted/*"
  ],
  "security_level": "intel-restricted",
  "read_only": true
}
```

### **Proxy Configuration**
```json
{
  "proxy_settings": {
    "http_proxy": "http://proxy-dmz.intel.com:912",
    "https_proxy": "http://proxy-dmz.intel.com:912", 
    "pac_url": "http://autoproxy.iglb.intel.com/wpad.dat",
    "no_proxy": "intel.com,.intel.com,10.0.0.0/8,192.168.0.0/16,localhost,.local,127.0.0.0/8,172.16.0.0/12,134.134.0.0/16"
  }
}
```

## 🚀 **Usage Examples**

### **Quick Start - Unified Server**
```bash
# Set GitHub token
export GITHUB_TOKEN="your_github_token"

# Run unified server with all tools
cd /home/levyi/idan_agents/static_code_analysis
python mcp_tools/intel_safe_mcp_server.py
```

### **GitHub Integration Examples**

#### **1. Get Intel Firmware File**
```python
from mcp_tools.intel_safe_mcp_server import IntelSafeMCPServer

server = IntelSafeMCPServer(github_token=os.getenv("GITHUB_TOKEN"))
result = await server.github_get_file(
    "intel-restricted/firmware.security.ese.core",
    "fw/src/modules/crypto/include/crypto/aes.h"
)
print(result[0].text)
```

#### **2. Search for Security Functions**
```python
result = await server.github_search_code(
    "intel-restricted/firmware.security.ese.core",
    "aes_encrypt",
    "c"
)
```

#### **3. Download for Analysis**
```python
result = await server.github_download_file(
    "intel-restricted/firmware.security.ese.core",
    "fw/src/modules/sec_flow/sec_flow.c",
    "analysis/security/sec_flow.c"
)
```

### **Individual Server Usage**
```bash
# Run individual servers (examples)
python mcp_tools/servers/github_mcp_server.py
python mcp_tools/servers/filesystem_mcp_server.py
```

## 🧪 **Testing**

### **Run Comprehensive Tests**
```bash
cd /home/levyi/idan_agents/static_code_analysis
python mcp_tools/tests/comprehensive_mcp_tests.py
```

### **Test Results**
- **Import Tests**: Verify all servers load correctly
- **Instantiation Tests**: Confirm servers initialize properly  
- **Functionality Tests**: Validate core operations
- **Security Tests**: Ensure security controls work
- **GitHub Tests**: Verify Intel repository access

## 🔒 **Security Features**

### **Repository Validation**
✅ Only authorized Intel repositories accessible  
✅ Unauthorized repositories automatically blocked  
✅ Read-only operations enforced  

### **Network Security**  
✅ Intel proxy configuration integrated  
✅ Corporate firewall compatibility  
✅ No external connectivity for sensitive operations  

### **Access Control**
✅ GitHub token-based authentication  
✅ Workspace-only file operations  
✅ Path validation for downloads  

## 📊 **Intel Firmware Repository**

### **Repository Structure**
```
intel-restricted/firmware.security.ese.core/
├── fw/                    # 🎯 Firmware source code
│   ├── src/modules/      # Core modules
│   │   ├── crypto/       # Cryptographic functions
│   │   ├── ocs/          # OCS security module  
│   │   ├── sec_flow/     # Security flow control
│   │   └── sys_info/     # System information
│   └── ult/              # Unit tests
├── docs/                 # Documentation
├── debug/                # Debug utilities
└── docker/               # Container files
```

### **Key Security Modules**
- **AES Encryption**: `fw/src/modules/crypto/include/crypto/aes.h`
- **RSA Functions**: `fw/src/modules/ocs/include/ocs/ocs_rsa.h`  
- **Security Flow**: `fw/src/modules/sec_flow/include/sec_flow/sec_flow.h`
- **Runtime Policy**: `fw/src/modules/sys_info/include/sys_info/runtime_policy.h`

## 🔧 **Configuration Files**

### **GitHub Configuration**
- **Location**: `mcp_tools/configs/github_config.json`
- **Contains**: Token, proxy settings, authorized repos

### **VS Code Integration**  
- **Location**: `mcp_tools/configs/vscode_mcp_config.json`
- **Purpose**: IDE integration configuration

## 📋 **Troubleshooting**

### **Common Issues**

#### **Network Connectivity**
```bash
# Test proxy connectivity
curl -x http://proxy-dmz.intel.com:912 https://api.github.com

# Verify environment variables
env | grep -i proxy
```

#### **GitHub Authentication**
```bash
# Test token validity
curl -H "Authorization: token ${GITHUB_TOKEN}" https://api.github.com/user
```

#### **Repository Access**
- Ensure token has access to `intel-restricted` repositories
- Verify repository name is exact: `intel-restricted/firmware.security.ese.core`
- Check Intel firewall allows GitHub API access

### **Debug Mode**
Set environment variable for detailed logging:
```bash
export MCP_DEBUG=1
python mcp_tools/intel_safe_mcp_server.py
```

## 📈 **Performance**

### **Rate Limits**
- **GitHub API**: 5000 requests/hour (authenticated)
- **Proxy Timeout**: 60 seconds for corporate networks
- **Connection Pooling**: Optimized for Intel infrastructure

### **Optimization Tips**
1. **Batch Operations**: Group multiple file requests
2. **Local Caching**: Download frequently accessed files
3. **Targeted Searches**: Use specific file extensions and paths

## 🚀 **Future Enhancements**

### **Planned Features**
- Branch comparison tools
- Commit analysis functions  
- Security vulnerability scanning integration
- Automated firmware analysis workflows

### **Integration Opportunities**
- VS Code extension development
- CI/CD pipeline integration
- Security scanning automation
- Code review assistance

## 📞 **Support**

For issues or questions:
1. Check test results: `mcp_tools/tests/comprehensive_test_results.json`
2. Review logs for error details
3. Verify proxy and authentication configuration
4. Ensure Intel network connectivity

---

**🎯 Your MCP server provides secure, Intel-compliant access to firmware repositories with comprehensive tooling for analysis and development workflows.**
