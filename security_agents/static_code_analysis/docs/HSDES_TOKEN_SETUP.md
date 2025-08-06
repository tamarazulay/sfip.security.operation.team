# HSDes Token Setup Guide

## How to Get Your HSDes Authentication Token

To access HSDes (Hardware Silicon Debug and Security) system and use the HSDes Agent Tools, you need to obtain proper authentication credentials. Here are the different methods available:

## HSDes URL Endpoints

HSDes uses different URLs for different purposes:

1. **API Endpoint**: `https://hsdes-api.intel.com`
   - Used for programmatic access (REST API calls)
   - Authentication required for all requests
   - Used by HSDes Agent Tools for data retrieval

2. **Web Interface**: `https://hsdes.intel.com`
   - Main web portal for users
   - Used to generate API keys
   - Access user settings and configuration

3. **AppStore Interface**: `https://hsdes.intel.com/appstore/article/#/`
   - Used for RCR (Root Cause Repository) queries
   - Direct links to specific HSD articles
   - Example usage in code:
   ```python
   base_hsd_url = "https://hsdes.intel.com/appstore/article/#/"
   rcr_query_url = f"{base_hsd_url}{hsd_id}"
   ```

## Option 1: API Key Authentication (Recommended for Development)

### Steps to Get API Key:

1. **Access HSDes Portal**
   - Go to: `https://hsdes.intel.com` (Web Interface)
   - Alternative: `https://hsdes.intel.com/appstore/article/#/` (AppStore Interface)
   - Log in with your Intel credentials

2. **Navigate to API Settings**
   - Click on your profile/settings (usually top-right corner)
   - Look for "API Access" or "Developer Settings"
   - Select "Generate API Key" or "Create New Token"

3. **Generate API Key**
   - Choose appropriate permissions (read/write access)
   - Set expiration time (recommended: 1 year)
   - Copy the generated API key immediately (it won't be shown again)

4. **Configure Your Environment**
   ```bash
   # Set environment variable
   export HSDES_API_KEY="your_api_key_here"
   
   # Or create a config file
   echo '{"api_key": "your_api_key_here"}' > ~/.hsdes_config.json
   ```

5. **Test Your API Key**
   ```python
   # Test script
   config = {
       'auth_method': 'api_key',
       'api_key': 'your_api_key_here'
   }
   ```

## Option 2: OAuth2 Authentication (Production)

### Prerequisites:
- Client ID and Client Secret from Intel IT
- Appropriate HSDes OAuth2 permissions

### Steps:

1. **Request OAuth2 Credentials**
   - Contact Intel IT or HSDes administrators
   - Request OAuth2 client registration for HSDes API access
   - Specify required scopes: `hsdes:read hsdes:write`

2. **Receive Credentials**
   - You'll get: `client_id` and `client_secret`
   - Note the authorization URLs provided

3. **Configure OAuth2**
   ```python
   config = {
       'auth_method': 'oauth2',
       'client_id': 'your_client_id',
       'client_secret': 'your_client_secret',
       'username': 'your_username',  # Optional
       'password': 'your_password'   # Optional
   }
   ```

## Option 3: Intel SSO Authentication

### Steps:

1. **Use Intel SSO Credentials**
   ```python
   config = {
       'auth_method': 'sso',
       'username': 'your_intel_username',
       'password': 'your_intel_password'
   }
   ```

## Configuration Examples

### Environment Variables Method:
```bash
# Add to your ~/.bashrc or ~/.zshrc
export HSDES_API_KEY="your_api_key_here"
export HSDES_BASE_URL="https://hsdes-api.intel.com"  # API endpoint
export HSDES_WEB_URL="https://hsdes.intel.com"      # Web interface
export HSDES_APPSTORE_URL="https://hsdes.intel.com/appstore/article/#/"  # AppStore interface
export HSDES_AUTH_METHOD="api_key"
```

### Config File Method:
Create `~/.hsdes_config.json`:
```json
{
    "auth_method": "api_key",
    "api_key": "your_api_key_here",
    "base_url": "https://hsdes-api.intel.com",
    "web_url": "https://hsdes.intel.com",
    "appstore_url": "https://hsdes.intel.com/appstore/article/#/",
    "timeout": 30
}
```

### Python Code Configuration:
```python
# For API Key
config = {
    'auth_method': 'api_key',
    'api_key': os.getenv('HSDES_API_KEY'),
    'base_url': 'https://hsdes-api.intel.com',  # API calls
    'web_url': 'https://hsdes.intel.com',       # Web interface
    'appstore_url': 'https://hsdes.intel.com/appstore/article/#/'  # RCR queries
}

# For OAuth2
config = {
    'auth_method': 'oauth2',
    'client_id': os.getenv('HSDES_CLIENT_ID'),
    'client_secret': os.getenv('HSDES_CLIENT_SECRET'),
    'username': os.getenv('HSDES_USERNAME'),
    'password': os.getenv('HSDES_PASSWORD'),
    'base_url': 'https://hsdes-api.intel.com'
}

# Example: Generate HSD link for RCR query
def generate_hsd_link(hsd_id):
    """Generate direct link to HSD for RCR queries"""
    base_hsd_url = "https://hsdes.intel.com/appstore/article/#/"
    return f"{base_hsd_url}{hsd_id}"

# Usage
hsd_link = generate_hsd_link("1308958891")
print(f"Direct HSD link: {hsd_link}")
```

## Testing Your Setup

### Quick Test Script:
```python
#!/usr/bin/env python3
import asyncio
import os
import sys

# Add your hsdes tools path
sys.path.append('/path/to/hsdes_agent_tools')

from auth_manager import AuthenticationManager
from hsdes_client import HSDESClient

async def test_auth():
    config = {
        'auth_method': 'api_key',
        'api_key': os.getenv('HSDES_API_KEY'),
        'base_url': 'https://hsdes-api.intel.com'
    }
    
    auth_manager = AuthenticationManager(config)
    hsdes_client = HSDESClient(config, auth_manager)
    
    try:
        await hsdes_client.initialize()
        print("✅ Authentication successful!")
        
        # Test basic functionality
        # result = await hsdes_client.get_bug('test_id')
        
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
    finally:
        await hsdes_client.cleanup()

# Run test
asyncio.run(test_auth())
```

## Troubleshooting

### Common Issues:

1. **"No valid access token available"**
   - Check if API key is correct
   - Verify API key hasn't expired
   - Ensure proper permissions on the API key

2. **"OAuth2 authentication requires client_id and client_secret"**
   - Contact Intel IT for OAuth2 credentials
   - Use API key method instead for development

3. **"API key validation failed: 401"**
   - API key is invalid or expired
   - Generate a new API key from HSDes portal

4. **Network/Proxy Issues**
   - Configure proxy settings if behind corporate firewall
   - Check VPN connectivity to Intel network

### Getting Support:

1. **Intel Internal Users:**
   - Contact HSDes support team
   - Open ticket with Intel IT for API access

2. **External Partners:**
   - Contact your Intel liaison
   - Request HSDes API access through proper channels

## Security Best Practices

1. **Never commit credentials to code**
   - Use environment variables
   - Use secure credential storage
   - Add credentials files to `.gitignore`

2. **Rotate API keys regularly**
   - Generate new keys every 6-12 months
   - Deactivate unused keys

3. **Use appropriate permissions**
   - Request only necessary read/write permissions
   - Use read-only keys for analysis tasks

4. **Monitor API usage**
   - Check for unusual activity
   - Set up alerts for failed authentication attempts

## Next Steps

Once you have your token configured:

1. **Run the HSD Summary Test:**
   ```bash
   cd /home/levyi/idan_agents/static_code_analysis/test/hsd
   python test_hsd_summary.py
   ```

2. **Use with CVE MCP Server:**
   - Integrate HSDes data with CVE analysis
   - Create comprehensive security reports

3. **Set up Automation:**
   - Schedule regular HSD analysis
   - Create alerts for critical security issues

---

**Need immediate help?** Run the offline demo version first:
```bash
cd /home/levyi/idan_agents/static_code_analysis/test/hsd
python demo_working.py
```

This will show you the capabilities without requiring authentication.
