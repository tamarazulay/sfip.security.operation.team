# TFS MCP Server Documentation

## Overview

The TFS MCP Server provides AI agents with comprehensive access to Team Foundation Server (TFS) functionality through the Model Context Protocol (MCP). This server enables AI agents to retrieve work items, execute queries, search for items, and analyze project data from TFS systems.

## Features

### Core Capabilities
- **Work Item Management**: Retrieve detailed information about TFS work items
- **Query Execution**: Run custom WIQL (Work Item Query Language) queries
- **Advanced Search**: Search work items with multiple filters and criteria
- **Link Analysis**: Traverse and analyze work item relationships
- **Project Analytics**: Get project summaries and statistics
- **Change Tracking**: Access work item history and audit trails

### Authentication Methods
- **Personal Access Token (PAT)** - Recommended for security
- **NTLM Authentication** - Username/password authentication
- **SSO Integration** - Single sign-on support

### Mock Mode
- Automatically falls back to mock mode when TFS libraries are unavailable
- Provides realistic sample data for testing and development
- Maintains consistent API behavior regardless of connection status

## Installation

### Prerequisites
```bash
# Install required Python packages
pip install -r tfs_requirements.txt
```

### Required Dependencies
```
tfs==0.1.3
requests>=2.31.0
requests-ntlm>=1.1.0
mcp>=0.1.0
python-dateutil>=2.8.2
```

### Environment Configuration
Set up the following environment variables:

```bash
# Required
export TFS_URL="https://tfs-alm.intel.com:8088/tfs/SOC_FW/"
export TFS_PROJECT="CSE"

# Authentication (choose one method)
# Method 1: Personal Access Token (recommended)
export TFS_PAT="your_personal_access_token_here"

# Method 2: Username/Password
export TFS_USERNAME="your_username"
export TFS_PASSWORD="{TFS_PASSWORD}"
```

## Usage

### Starting the Server
```bash
cd /home/levyi/security_agents/static_code_analysis/mcp_tools/servers
python tfs_mcp_server.py
```

### Available Tools

#### 1. get_tfs_workitem
Get detailed information about a specific TFS work item.

**Parameters:**
- `workitem_id` (required): TFS work item ID
- `include_linked_items` (optional): Include linked work items (default: true)
- `link_type` (optional): Type of links to include (default: "*" for all)

**Example:**
```json
{
  "name": "get_tfs_workitem",
  "arguments": {
    "workitem_id": "12345",
    "include_linked_items": true,
    "link_type": "System.LinkTypes.Related"
  }
}
```

#### 2. run_tfs_query
Execute a custom TFS query using WIQL.

**Parameters:**
- `query` (required): WIQL query string
- `limit` (optional): Maximum number of results (default: 50)

**Example:**
```json
{
  "name": "run_tfs_query",
  "arguments": {
    "query": "SELECT [System.Id], [System.Title] FROM WorkItems WHERE [System.State] = 'Active'",
    "limit": 25
  }
}
```

#### 3. search_tfs_workitems
Search for TFS work items using keywords and filters.

**Parameters:**
- `keywords` (required): Search keywords
- `work_item_type` (optional): Filter by work item type
- `state` (optional): Filter by state
- `assigned_to` (optional): Filter by assignee
- `area_path` (optional): Filter by area path
- `iteration_path` (optional): Filter by iteration path
- `priority` (optional): Filter by priority
- `days_back` (optional): Search items from last N days (default: 30)
- `limit` (optional): Maximum results (default: 25)

**Example:**
```json
{
  "name": "search_tfs_workitems",
  "arguments": {
    "keywords": "security vulnerability",
    "work_item_type": "Bug",
    "state": "Active",
    "priority": "1",
    "days_back": 14
  }
}
```

#### 4. get_tfs_linked_workitems
Get all work items linked to a specific work item.

**Parameters:**
- `workitem_id` (required): Base work item ID
- `link_type` (optional): Type of links to include (default: "*")
- `max_depth` (optional): Maximum traversal depth (default: 2)

#### 5. get_tfs_project_summary
Get summary information about the TFS project.

**Parameters:**
- `include_statistics` (optional): Include project statistics (default: true)
- `days_back` (optional): Period for statistics (default: 30)

#### 6. get_tfs_workitem_history
Get change history for a specific work item.

**Parameters:**
- `workitem_id` (required): Work item ID
- `limit` (optional): Maximum history entries (default: 20)

## Configuration

### Link Types
The server supports various TFS link types:
- `System.LinkTypes.Related`
- `System.LinkTypes.Hierarchy-Forward`
- `System.LinkTypes.Hierarchy-Reverse`
- `System.LinkTypes.Dependency-Forward`
- `System.LinkTypes.Dependency-Reverse`
- `Microsoft.VSTS.TestCase.SharedSteps`
- `Microsoft.VSTS.Common.TestedBy`

Use `"*"` to include all link types.

### Work Item Types
Supported work item types:
- Bug
- Task
- User Story
- Feature
- Epic
- Test Case
- Issue
- Requirement

### Work Item States
Common work item states:
- New
- Active
- Resolved
- Closed
- Removed
- In Progress
- Done

## Testing

### Running Tests
```bash
cd /home/levyi/security_agents/static_code_analysis/mcp_tools/tests_organized/comprehensive_tests
python test_tfs_mcp_comprehensive.py
```

### Test Coverage
- ✅ Server initialization
- ✅ Work item retrieval
- ✅ TFS query execution
- ✅ Work item search
- ✅ Linked items retrieval
- ✅ Project summary
- ✅ Work item history
- ✅ Mock data generation
- ✅ Error handling

## Security Considerations

### Authentication Security
- **Use PAT tokens** instead of username/password when possible
- Store credentials in environment variables, never in code
- Rotate PAT tokens regularly
- Use least privilege principles for TFS access

### Network Security
- Ensure TFS connection uses HTTPS
- Verify VPN connectivity for internal TFS servers
- Monitor for connection timeouts and retry limits

### Data Privacy
- Work item data may contain sensitive information
- Implement appropriate logging controls
- Consider data retention policies for cached results

## Troubleshooting

### Common Issues

#### Connection Problems
```
ERROR: cannot reach TFS, check your network and VPN connections
```
**Solution:** Verify VPN connection and TFS URL accessibility.

#### Authentication Failures
```
ERROR: HTTP error, check username, password, TFS URL and IDs
```
**Solution:** Verify credentials and ensure proper TFS permissions.

#### Import Errors
```
TFS tools not available: No module named 'tfs'
```
**Solution:** Install required dependencies with `pip install -r tfs_requirements.txt`

### Mock Mode Activation
If TFS libraries are unavailable or connection fails, the server automatically operates in mock mode:
- All tools remain functional with simulated data
- Consistent response format maintained
- Useful for development and testing

## API Integration

### MCP Protocol Compliance
- Implements full MCP server specification
- Supports tool listing and execution
- Provides structured error handling
- Returns formatted text responses

### Response Format
All tools return structured markdown responses including:
- Clear headers and sections
- Direct links to TFS work items
- Formatted data tables
- Action recommendations

## Performance Considerations

### Query Optimization
- Use specific WIQL queries to limit result sets
- Implement appropriate result limits
- Cache frequently accessed work items
- Monitor query execution times

### Rate Limiting
- Respect TFS API rate limits
- Implement retry logic with exponential backoff
- Monitor connection health
- Use connection pooling for efficiency

## Future Enhancements

### Planned Features
- Work item creation and modification
- Attachment handling
- Advanced analytics and reporting
- Integration with other Intel systems
- Real-time notifications
- Bulk operations support

### Extensibility
The server architecture supports easy extension with additional TFS functionality and integration with other systems.

---

## Support

For issues or questions:
- Check the troubleshooting section
- Review test results for configuration validation
- Contact the Intel Security Team for TFS access issues
