# HSD Agent Tool Integration Guide

## Overview

The HSD (Hardware Silicon Debug and Security) tool has been integrated as an MCP server for your AI agent. This tool provides comprehensive access to HSDes system data with the following capabilities:

## Available Tools

### 1. `get_hsd_summary`
Get comprehensive summary of a specific HSD
- **Input**: HSD ID (e.g., "1308958891")
- **Features**: Basic info, security analysis, metadata enrichment
- **Output**: Formatted markdown summary with direct links

### 2. `search_hsds`
Search for HSDs based on criteria
- **Input**: Query, status, priority, severity, component filters
- **Features**: Date range filtering, result limiting
- **Output**: List of matching HSDs with links

### 3. `get_hsd_security_analysis`
Perform detailed security analysis on an HSD
- **Input**: HSD ID
- **Features**: Risk scoring, CVE correlation, threat categorization
- **Output**: Detailed security assessment report

### 4. `generate_hsd_report`
Generate comprehensive reports for multiple HSDs
- **Input**: List of HSD IDs, report type, format
- **Features**: Multiple report types, various output formats
- **Output**: Comprehensive analysis report

### 5. `get_hsd_direct_link`
Generate direct web links to HSDs
- **Input**: HSD ID
- **Features**: AppStore interface links, web interface access
- **Output**: Clickable links for browser viewing

### 6. `get_related_hsds`
Find HSDs related to a specific HSD
- **Input**: HSD ID, similarity threshold
- **Features**: Similarity analysis, pattern matching
- **Output**: List of related HSDs with similarity scores

## Environment Variables Setup

Your environment already includes the necessary variables:

```yaml
environment: Test
env:
  HSD_TOKEN: '${{ secrets.HSD_TOKEN }}'        # Your HSDes API token
  HSD_USER: '${{ secrets.HSD_USER }}'          # Your HSDes username
  # ... other variables
```

Additional optional variables you can set:

```bash
export HSDES_BASE_URL="https://hsdes-api.intel.com"
export HSDES_WEB_URL="https://hsdes.intel.com"
export HSDES_APPSTORE_URL="https://hsdes.intel.com/appstore/article/#/"
```

## Integration with Your Agent

### 1. MCP Server Configuration

Add to your agent's MCP configuration:

```json
{
  "servers": {
    "hsd-agent-tool": {
      "command": "python",
      "args": ["/path/to/hsd_mcp_server.py"],
      "env": {
        "HSD_TOKEN": "${HSD_TOKEN}",
        "HSD_USER": "${HSD_USER}"
      }
    }
  }
}
```

### 2. Usage Examples

#### Get HSD Summary
```python
# In your agent code
result = await mcp_client.call_tool("get_hsd_summary", {
    "hsd_id": "1308958891",
    "include_security_analysis": True,
    "include_metadata": True
})
```

#### Search for HSDs
```python
result = await mcp_client.call_tool("search_hsds", {
    "query": "authentication vulnerability",
    "severity": "Critical",
    "status": "Open",
    "days_back": 30,
    "limit": 10
})
```

#### Security Analysis
```python
result = await mcp_client.call_tool("get_hsd_security_analysis", {
    "hsd_id": "1308958891",
    "include_cve_correlation": True
})
```

#### Generate Report
```python
result = await mcp_client.call_tool("generate_hsd_report", {
    "hsd_ids": ["1308958891", "1308958892", "1308958893"],
    "report_type": "security_summary",
    "format": "markdown"
})
```

## Features

### 🔍 Comprehensive Analysis
- Detailed HSD information retrieval
- Security risk assessment and scoring
- CVE correlation and threat analysis
- Metadata enrichment with context

### 🔗 Direct Integration
- Direct links to HSDes web interface
- AppStore article links for easy access
- Web and API endpoint management

### 📊 Advanced Search
- Multi-criteria search capabilities
- Date range filtering
- Priority and severity filtering
- Component-based filtering

### 📋 Reporting
- Multiple report formats (Markdown, JSON, HTML)
- Security summary reports
- Trend analysis capabilities
- Component health assessments

### 🚨 Security Focus
- Security pattern detection
- Risk scoring algorithms
- CVE reference correlation
- Threat categorization

## Authentication

The tool automatically uses your environment variables:
- `HSD_TOKEN`: Your HSDes API token
- `HSD_USER`: Your HSDes username

Make sure these are properly set in your GitHub secrets or environment.

## Error Handling

The tool includes comprehensive error handling:
- Graceful fallback to mock data if API unavailable
- Detailed error messages for troubleshooting
- Logging for debugging and monitoring

## Testing

Test the tool with the provided test script:

```bash
cd /home/levyi/idan_agents/static_code_analysis/test/hsd
python test_hsd_summary.py
```

## Integration Benefits

1. **Seamless HSD Access**: Direct integration with your agent workflow
2. **Security-Focused**: Built-in security analysis and risk assessment
3. **Comprehensive Reporting**: Multiple report types and formats
4. **Link Generation**: Direct web links for human review
5. **Search Capabilities**: Advanced filtering and search options
6. **Mock Mode**: Works offline for development and testing

## Next Steps

1. **Configure MCP**: Add the HSD tool to your MCP server configuration
2. **Test Integration**: Use the test scripts to verify functionality
3. **Customize Queries**: Adapt search parameters for your use cases
4. **Monitor Usage**: Set up logging and monitoring for the tool
5. **Extend Functionality**: Add custom analysis or reporting features

The HSD tool is now ready to be used by your AI agent for comprehensive HSDes system analysis and reporting.
