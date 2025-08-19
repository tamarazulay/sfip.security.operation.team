# cve_mcp_server.py
import asyncio
import json
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
import aiohttp
from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    CallToolRequest,
    CallToolResult,
    ListToolsRequest,
    ListToolsResult,
)

class CVEMCPServer:
    def __init__(self):
        self.server = Server("cve-database")
        self.nvd_api = "https://services.nvd.nist.gov/rest/json/cves/2.0"
        self.session = None
        
        # Register tools
        self.setup_tools()
    
    def setup_tools(self):
        """Register all CVE-related tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            """List available CVE tools"""
            return [
                Tool(
                    name="search_cves",
                    description="Search CVE database for vulnerabilities by keyword",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "keyword": {
                                "type": "string",
                                "description": "Keyword to search for in CVE descriptions"
                            },
                            "severity": {
                                "type": "string",
                                "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                                "description": "Filter by CVSS severity level"
                            },
                            "start_date": {
                                "type": "string",
                                "description": "Start date for CVE search (YYYY-MM-DD format)"
                            },
                            "end_date": {
                                "type": "string",
                                "description": "End date for CVE search (YYYY-MM-DD format)"
                            },
                            "results_per_page": {
                                "type": "integer",
                                "default": 20,
                                "description": "Number of results per page (max 2000)"
                            }
                        },
                        "required": ["keyword"]
                    }
                ),
                Tool(
                    name="get_cve_details",
                    description="Get detailed information about a specific CVE",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "cve_id": {
                                "type": "string",
                                "description": "CVE identifier (e.g., CVE-2023-1234)"
                            }
                        },
                        "required": ["cve_id"]
                    }
                ),
                Tool(
                    name="get_recent_cves",
                    description="Get recently published CVEs",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "days": {
                                "type": "integer",
                                "default": 7,
                                "description": "Number of days back to search for recent CVEs"
                            },
                            "severity": {
                                "type": "string",
                                "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                                "description": "Filter by CVSS severity level"
                            }
                        }
                    }
                ),
                Tool(
                    name="search_cves_by_vendor",
                    description="Search CVEs by vendor/product",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "vendor": {
                                "type": "string",
                                "description": "Vendor name (e.g., microsoft, apple, google)"
                            },
                            "product": {
                                "type": "string",
                                "description": "Product name (optional)"
                            },
                            "severity": {
                                "type": "string",
                                "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"],
                                "description": "Filter by CVSS severity level"
                            }
                        },
                        "required": ["vendor"]
                    }
                ),
                Tool(
                    name="analyze_cve_trends",
                    description="Analyze CVE trends over time",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "keyword": {
                                "type": "string",
                                "description": "Keyword to analyze trends for"
                            },
                            "months": {
                                "type": "integer",
                                "default": 12,
                                "description": "Number of months to analyze"
                            }
                        },
                        "required": ["keyword"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "search_cves":
                    return await self.search_cves(**arguments)
                elif name == "get_cve_details":
                    return await self.get_cve_details(**arguments)
                elif name == "get_recent_cves":
                    return await self.get_recent_cves(**arguments)
                elif name == "search_cves_by_vendor":
                    return await self.search_cves_by_vendor(**arguments)
                elif name == "analyze_cve_trends":
                    return await self.analyze_cve_trends(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    async def get_session(self):
        """Get or create aiohttp session with Intel proxy support"""
        if self.session is None:
            import os
            
            # Get Intel proxy settings from environment
            http_proxy = os.getenv('HTTP_PROXY') or os.getenv('http_proxy')
            https_proxy = os.getenv('HTTPS_PROXY') or os.getenv('https_proxy')
            
            # Create connector with proxy settings
            connector = aiohttp.TCPConnector(
                ssl=False,  # For corporate proxy
                use_dns_cache=False,
                enable_cleanup_closed=True
            )
            
            # Configure timeout
            timeout = aiohttp.ClientTimeout(total=30)
            
            # Session configuration with Intel proxy
            session_kwargs = {
                'connector': connector,
                'timeout': timeout,
                'trust_env': True,  # Use proxy settings from environment
                'headers': {
                    'User-Agent': 'Intel-CVE-MCP-Server/1.0',
                    'Accept': 'application/json'
                }
            }
            
            self.session = aiohttp.ClientSession(**session_kwargs)
            
        return self.session
    
    async def make_nvd_request(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Make request to NVD API with proper error handling"""
        session = await self.get_session()
        
        try:
            # Add User-Agent header for enterprise networks
            headers = {
                'User-Agent': 'Intel-Security-CVE-Scanner/1.0',
                'Accept': 'application/json'
            }
            
            async with session.get(self.nvd_api, params=params, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                elif response.status == 403:
                    raise Exception(f"NVD API Access Forbidden (403) - Check proxy/firewall settings")
                elif response.status == 404:
                    raise Exception(f"NVD API endpoint not found (404)")
                else:
                    error_text = await response.text()
                    raise Exception(f"NVD API error: {response.status} - {error_text}")
        except aiohttp.ClientConnectorError as e:
            raise Exception(f"Network connection error: Check proxy settings - {str(e)}")
        except aiohttp.ClientTimeout as e:
            raise Exception(f"Network timeout: Check proxy/network connectivity - {str(e)}")
        except aiohttp.ClientError as e:
            raise Exception(f"Network error: {str(e)}")
        except Exception as e:
            if "proxy" in str(e).lower() or "connection" in str(e).lower():
                raise Exception(f"Proxy/Network error: {str(e)}")
            raise
    
    async def search_cves(self, keyword: str, severity: Optional[str] = None, 
                         start_date: Optional[str] = None, end_date: Optional[str] = None,
                         results_per_page: int = 20) -> list[types.TextContent]:
        """Search CVE database for vulnerabilities"""
        params = {
            "keywordSearch": keyword,
            "resultsPerPage": min(results_per_page, 2000)
        }
        
        if start_date:
            params["pubStartDate"] = f"{start_date}T00:00:00.000"
        if end_date:
            params["pubEndDate"] = f"{end_date}T23:59:59.999"
        
        data = await self.make_nvd_request(params)
        
        cves = data.get("vulnerabilities", [])
        total_results = data.get("totalResults", 0)
        
        # Filter by severity if specified
        if severity:
            filtered_cves = []
            for cve_item in cves:
                cve = cve_item.get("cve", {})
                metrics = cve.get("metrics", {})
                
                # Check CVSS v3.1 or v3.0 scores
                cvss_found = False
                for cvss_version in ["cvssMetricV31", "cvssMetricV30"]:
                    if cvss_version in metrics:
                        for metric in metrics[cvss_version]:
                            cvss_data = metric.get("cvssData", {})
                            base_severity = cvss_data.get("baseSeverity", "").upper()
                            if base_severity == severity:
                                filtered_cves.append(cve_item)
                                cvss_found = True
                                break
                        if cvss_found:
                            break
            cves = filtered_cves
        
        # Format results
        result_text = f"# CVE Search Results\n\n"
        result_text += f"**Search Query:** {keyword}\n"
        result_text += f"**Total Results:** {total_results}\n"
        result_text += f"**Showing:** {len(cves)} CVEs\n\n"
        
        if severity:
            result_text += f"**Filtered by Severity:** {severity}\n\n"
        
        for i, cve_item in enumerate(cves[:results_per_page], 1):
            cve = cve_item.get("cve", {})
            cve_id = cve.get("id", "Unknown")
            
            # Get description
            descriptions = cve.get("descriptions", [])
            description = "No description available"
            for desc in descriptions:
                if desc.get("lang") == "en":
                    description = desc.get("value", "No description available")
                    break
            
            # Get CVSS score and severity
            cvss_info = self.extract_cvss_info(cve)
            
            # Get published date
            published = cve.get("published", "Unknown")
            if published != "Unknown":
                try:
                    pub_date = datetime.fromisoformat(published.replace("Z", "+00:00"))
                    published = pub_date.strftime("%Y-%m-%d")
                except Exception:
                    pass
            
            result_text += f"## {i}. {cve_id}\n"
            result_text += f"**Published:** {published}\n"
            result_text += f"**CVSS Score:** {cvss_info['score']} ({cvss_info['severity']})\n"
            result_text += f"**Description:** {description[:200]}{'...' if len(description) > 200 else ''}\n\n"
        
        return [types.TextContent(type="text", text=result_text)]
    
    async def get_cve_details(self, cve_id: str) -> list[types.TextContent]:
        """Get detailed information about a specific CVE"""
        params = {
            "cveId": cve_id
        }
        
        try:
            data = await self.make_nvd_request(params)
            vulnerabilities = data.get("vulnerabilities", [])
            
            if not vulnerabilities:
                return [types.TextContent(type="text", text=f"CVE {cve_id} not found")]
            
            cve_item = vulnerabilities[0]
            cve = cve_item.get("cve", {})
            
            # Basic information
            result_text = f"# {cve_id} - Detailed Information\n\n"
            
            # Descriptions
            descriptions = cve.get("descriptions", [])
            for desc in descriptions:
                if desc.get("lang") == "en":
                    result_text += f"## Description\n{desc.get('value', 'No description available')}\n\n"
                    break
            
            # CVSS Information
            cvss_info = self.extract_cvss_info(cve)
            result_text += f"## CVSS Information\n"
            result_text += f"**Score:** {cvss_info['score']}\n"
            result_text += f"**Severity:** {cvss_info['severity']}\n"
            result_text += f"**Vector:** {cvss_info['vector']}\n\n"
            
            # Timestamps
            published = cve.get("published", "Unknown")
            modified = cve.get("lastModified", "Unknown")
            
            if published != "Unknown":
                try:
                    pub_date = datetime.fromisoformat(published.replace("Z", "+00:00"))
                    published = pub_date.strftime("%Y-%m-%d %H:%M:%S UTC")
                except Exception:
                    pass
            
            if modified != "Unknown":
                try:
                    mod_date = datetime.fromisoformat(modified.replace("Z", "+00:00"))
                    modified = mod_date.strftime("%Y-%m-%d %H:%M:%S UTC")
                except Exception:
                    pass
            
            result_text += f"## Timeline\n"
            result_text += f"**Published:** {published}\n"
            result_text += f"**Last Modified:** {modified}\n\n"
            
            # Affected configurations
            configurations = cve.get("configurations", [])
            if configurations:
                result_text += f"## Affected Configurations\n"
                for config in configurations:
                    nodes = config.get("nodes", [])
                    for node in nodes:
                        cpe_matches = node.get("cpeMatch", [])
                        for match in cpe_matches:
                            cpe_name = match.get("criteria", "")
                            vulnerable = match.get("vulnerable", False)
                            if vulnerable and cpe_name:
                                result_text += f"- {cpe_name}\n"
                result_text += "\n"
            
            # References
            references = cve.get("references", [])
            if references:
                result_text += f"## References\n"
                for ref in references[:10]:  # Limit to first 10 references
                    url = ref.get("url", "")
                    tags = ref.get("tags", [])
                    if url:
                        tag_str = f" ({', '.join(tags)})" if tags else ""
                        result_text += f"- [{url}]({url}){tag_str}\n"
                result_text += "\n"
            
            # Weaknesses (CWE)
            weaknesses = cve.get("weaknesses", [])
            if weaknesses:
                result_text += f"## Weaknesses (CWE)\n"
                for weakness in weaknesses:
                    descriptions = weakness.get("description", [])
                    for desc in descriptions:
                        if desc.get("lang") == "en":
                            result_text += f"- {desc.get('value', 'Unknown')}\n"
                result_text += "\n"
            
            return [types.TextContent(type="text", text=result_text)]
            
        except Exception as e:
            return [types.TextContent(type="text", text=f"Error retrieving CVE details: {str(e)}")]
    
    async def get_recent_cves(self, days: int = 7, severity: Optional[str] = None) -> list[types.TextContent]:
        """Get recently published CVEs"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        params = {
            "pubStartDate": start_date.strftime("%Y-%m-%dT00:00:00.000"),
            "pubEndDate": end_date.strftime("%Y-%m-%dT23:59:59.999"),
            "resultsPerPage": 100
        }
        
        data = await self.make_nvd_request(params)
        cves = data.get("vulnerabilities", [])
        
        # Filter by severity if specified
        if severity:
            filtered_cves = []
            for cve_item in cves:
                cve = cve_item.get("cve", {})
                cvss_info = self.extract_cvss_info(cve)
                if cvss_info['severity'].upper() == severity:
                    filtered_cves.append(cve_item)
            cves = filtered_cves
        
        result_text = f"# Recent CVEs ({days} days)\n\n"
        result_text += f"**Period:** {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n"
        result_text += f"**Found:** {len(cves)} CVEs\n\n"
        
        if severity:
            result_text += f"**Filtered by Severity:** {severity}\n\n"
        
        # Sort by CVSS score (highest first)
        sorted_cves = sorted(cves, key=lambda x: self.extract_cvss_info(x.get("cve", {}))["numeric_score"], reverse=True)
        
        for i, cve_item in enumerate(sorted_cves[:20], 1):  # Show top 20
            cve = cve_item.get("cve", {})
            cve_id = cve.get("id", "Unknown")
            
            # Get description
            descriptions = cve.get("descriptions", [])
            description = "No description available"
            for desc in descriptions:
                if desc.get("lang") == "en":
                    description = desc.get("value", "No description available")
                    break
            
            cvss_info = self.extract_cvss_info(cve)
            
            result_text += f"## {i}. {cve_id}\n"
            result_text += f"**CVSS:** {cvss_info['score']} ({cvss_info['severity']})\n"
            result_text += f"**Description:** {description[:150]}{'...' if len(description) > 150 else ''}\n\n"
        
        return [types.TextContent(type="text", text=result_text)]
    
    async def search_cves_by_vendor(self, vendor: str, product: Optional[str] = None, 
                                   severity: Optional[str] = None) -> list[types.TextContent]:
        """Search CVEs by vendor/product"""
        search_term = vendor
        if product:
            search_term += f" {product}"
        
        params = {
            "keywordSearch": search_term,
            "resultsPerPage": 50
        }
        
        data = await self.make_nvd_request(params)
        cves = data.get("vulnerabilities", [])
        
        # Filter by severity if specified
        if severity:
            filtered_cves = []
            for cve_item in cves:
                cve = cve_item.get("cve", {})
                cvss_info = self.extract_cvss_info(cve)
                if cvss_info['severity'].upper() == severity:
                    filtered_cves.append(cve_item)
            cves = filtered_cves
        
        result_text = f"# CVEs for {vendor}"
        if product:
            result_text += f" {product}"
        result_text += "\n\n"
        
        result_text += f"**Found:** {len(cves)} CVEs\n\n"
        
        if severity:
            result_text += f"**Filtered by Severity:** {severity}\n\n"
        
        # Group by severity
        severity_groups = {"CRITICAL": [], "HIGH": [], "MEDIUM": [], "LOW": [], "UNKNOWN": []}
        
        for cve_item in cves:
            cve = cve_item.get("cve", {})
            cvss_info = self.extract_cvss_info(cve)
            severity_level = cvss_info['severity'].upper()
            if severity_level not in severity_groups:
                severity_level = "UNKNOWN"
            severity_groups[severity_level].append(cve_item)
        
        for sev_level, sev_cves in severity_groups.items():
            if sev_cves:
                result_text += f"## {sev_level} Severity ({len(sev_cves)} CVEs)\n\n"
                for cve_item in sev_cves[:10]:  # Show top 10 per severity
                    cve = cve_item.get("cve", {})
                    cve_id = cve.get("id", "Unknown")
                    cvss_info = self.extract_cvss_info(cve)
                    
                    # Get brief description
                    descriptions = cve.get("descriptions", [])
                    description = "No description"
                    for desc in descriptions:
                        if desc.get("lang") == "en":
                            description = desc.get("value", "No description")[:100]
                            break
                    
                    result_text += f"- **{cve_id}** (CVSS: {cvss_info['score']}) - {description}...\n"
                result_text += "\n"
        
        return [types.TextContent(type="text", text=result_text)]
    
    async def analyze_cve_trends(self, keyword: str, months: int = 12) -> list[types.TextContent]:
        """Analyze CVE trends over time"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=months * 30)
        
        params = {
            "keywordSearch": keyword,
            "pubStartDate": start_date.strftime("%Y-%m-%dT00:00:00.000"),
            "pubEndDate": end_date.strftime("%Y-%m-%dT23:59:59.999"),
            "resultsPerPage": 2000
        }
        
        data = await self.make_nvd_request(params)
        cves = data.get("vulnerabilities", [])
        
        # Analyze trends by month
        monthly_counts = {}
        severity_trends = {"CRITICAL": {}, "HIGH": {}, "MEDIUM": {}, "LOW": {}}
        
        for cve_item in cves:
            cve = cve_item.get("cve", {})
            published = cve.get("published", "")
            
            try:
                pub_date = datetime.fromisoformat(published.replace("Z", "+00:00"))
                month_key = pub_date.strftime("%Y-%m")
                
                # Count total CVEs per month
                monthly_counts[month_key] = monthly_counts.get(month_key, 0) + 1
                
                # Count by severity
                cvss_info = self.extract_cvss_info(cve)
                severity = cvss_info['severity'].upper()
                if severity in severity_trends:
                    severity_trends[severity][month_key] = severity_trends[severity].get(month_key, 0) + 1
            except Exception:
                continue
        
        result_text = f"# CVE Trends Analysis: {keyword}\n\n"
        result_text += f"**Analysis Period:** {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n"
        result_text += f"**Total CVEs Found:** {len(cves)}\n\n"
        
        # Monthly trend
        result_text += "## Monthly CVE Count\n\n"
        sorted_months = sorted(monthly_counts.keys())
        for month in sorted_months:
            result_text += f"- **{month}:** {monthly_counts[month]} CVEs\n"
        result_text += "\n"
        
        # Severity trends
        result_text += "## Severity Distribution\n\n"
        total_by_severity = {}
        for severity, monthly_data in severity_trends.items():
            total = sum(monthly_data.values())
            if total > 0:
                total_by_severity[severity] = total
                percentage = (total / len(cves)) * 100
                result_text += f"- **{severity}:** {total} CVEs ({percentage:.1f}%)\n"
        result_text += "\n"
        
        # Recent trend analysis
        if len(sorted_months) >= 2:
            recent_month = sorted_months[-1]
            previous_month = sorted_months[-2]
            recent_count = monthly_counts.get(recent_month, 0)
            previous_count = monthly_counts.get(previous_month, 0)
            
            if previous_count > 0:
                trend_change = ((recent_count - previous_count) / previous_count) * 100
                trend_direction = "increased" if trend_change > 0 else "decreased"
                result_text += f"## Recent Trend\n\n"
                result_text += f"CVE count {trend_direction} by {abs(trend_change):.1f}% from {previous_month} to {recent_month} "
                result_text += f"({previous_count} → {recent_count})\n\n"
        
        return [types.TextContent(type="text", text=result_text)]
    
    def extract_cvss_info(self, cve: Dict[str, Any]) -> Dict[str, Any]:
        """Extract CVSS information from CVE data"""
        metrics = cve.get("metrics", {})
        
        # Try CVSS v3.1 first, then v3.0, then v2.0
        for cvss_version in ["cvssMetricV31", "cvssMetricV30", "cvssMetricV2"]:
            if cvss_version in metrics and metrics[cvss_version]:
                metric = metrics[cvss_version][0]  # Take first metric
                cvss_data = metric.get("cvssData", {})
                
                if cvss_version.startswith("cvssMetricV3"):
                    return {
                        "score": cvss_data.get("baseScore", "N/A"),
                        "numeric_score": cvss_data.get("baseScore", 0.0),
                        "severity": cvss_data.get("baseSeverity", "UNKNOWN"),
                        "vector": cvss_data.get("vectorString", "N/A")
                    }
                else:  # CVSS v2
                    score = cvss_data.get("baseScore", 0.0)
                    if score >= 7.0:
                        severity = "HIGH"
                    elif score >= 4.0:
                        severity = "MEDIUM"
                    else:
                        severity = "LOW"
                    
                    return {
                        "score": score,
                        "numeric_score": score,
                        "severity": severity,
                        "vector": cvss_data.get("vectorString", "N/A")
                    }
        
        return {
            "score": "N/A",
            "numeric_score": 0.0,
            "severity": "UNKNOWN",
            "vector": "N/A"
        }
    
    async def run(self):
        """Run the MCP server"""
        from mcp.server.stdio import stdio_server
        
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="cve-database",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )
    
    async def cleanup(self):
        """Cleanup resources"""
        if self.session:
            await self.session.close()

async def main():
    """Main entry point"""
    server = CVEMCPServer()
    try:
        await server.run()
    finally:
        await server.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
