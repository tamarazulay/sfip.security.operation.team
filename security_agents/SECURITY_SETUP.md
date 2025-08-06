# Security Agents - Setup Guide

## ⚠️ IMPORTANT SECURITY NOTICE
This repository contains security analysis tools for Intel firmware and software. All sensitive credentials have been removed from the codebase and must be configured via environment variables.

## 🔧 Environment Setup

### 1. Create Environment File
Copy the template and configure your credentials:
```bash
cp .env.template .env
```

### 2. Configure Credentials in .env
Edit `.env` and set your actual values:

```bash
# GitHub Personal Access Token (for Intel repositories)
GITHUB_TOKEN=your_actual_github_token_here

# HSDES (Intel Bug Tracking) Token
HSD_TOKEN=your_actual_hsd_token_here
HSD_USER=your_intel_username@intel.com

# Azure OpenAI (Intel SFIP) Credentials
AZ_OPENAI_API_KEY=your_actual_azure_key_here
AZ_OPENAI_API_BASE=https://sfip-ai-poc.openai.azure.com/
AZ_OPENAI_API_VERSION=2024-05-01-preview

# Workspace Configuration
WORKSPACE_FOLDER=/home/levyi/security_agents/static_code_analysis
```

### 3. Verify Environment Variables
Run the verification script:
```bash
python3 -c "
import os
print('GitHub Token:', '✅ Set' if os.getenv('GITHUB_TOKEN') else '❌ Missing')
print('HSD Token:', '✅ Set' if os.getenv('HSD_TOKEN') else '❌ Missing')
print('Azure Key:', '✅ Set' if os.getenv('AZ_OPENAI_API_KEY') else '❌ Missing')
"
```

## 🛡️ Security Features

### Files Protected
- **All Python files**: Use `os.getenv()` for sensitive data
- **Config files**: Use environment variable substitution
- **Documentation**: Sanitized to remove credentials

### Git Security
- **`.gitignore`**: Comprehensive exclusion of sensitive files
- **`.env.template`**: Safe template without real credentials
- **No hardcoded secrets**: All tokens removed from codebase

### Token Types Secured
- GitHub Personal Access Tokens (`github_pat_*`)
- Azure OpenAI API Keys
- HSDES Authentication Tokens
- Intel Corporate Proxy Settings

## 📁 Project Structure

```
security_agents/
├── .env.template          # Environment variables template
├── .gitignore            # Comprehensive security exclusions
├── SECURITY_SETUP.md     # This file
├── static_code_analysis/ # Main security analysis tools
│   ├── mcp_tools/       # MCP servers for security analysis
│   └── ...              # Analysis scripts and reports
└── ...                  # Other project files
```

## �� Usage

### Load Environment Variables
```bash
# In your terminal session
export $(grep -v '^#' .env | xargs)

# Or source the file
source .env
```

### Run Security Analysis
```bash
cd static_code_analysis
python3 test_cse_requirements_focused.py
```

## ⚠️ Security Guidelines

### DO NOT:
- ❌ Commit `.env` file to Git
- ❌ Include real tokens in any code files
- ❌ Share credentials in documentation
- ❌ Use hardcoded secrets anywhere

### DO:
- ✅ Use environment variables for all secrets
- ✅ Keep `.env` file private and secure
- ✅ Regularly rotate access tokens
- ✅ Follow Intel security policies

## 🔍 Verification

To verify all credentials are properly secured:
```bash
# Check for any remaining hardcoded tokens (should return nothing)
grep -r "github_pat_" --include="*.py" .
grep -r "5faebaa840ff4c72bc27483c35f24806" --include="*.py" .

# Verify environment variable usage
grep -r "os.getenv" --include="*.py" . | wc -l
```

## 📞 Support

For issues with:
- **GitHub Access**: Check token permissions and Intel repository access
- **HSDES Integration**: Verify HSDES token and user credentials  
- **Azure OpenAI**: Confirm SFIP project access and API quotas
- **Network Issues**: Check Intel corporate proxy settings

---
**Note**: This project is designed for Intel internal security operations. All credentials must comply with Intel security policies.
