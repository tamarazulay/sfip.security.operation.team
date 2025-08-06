#!/usr/bin/env python3
"""
Reporting Engine for Intel HSDES
Generates comprehensive reports from HSD data and analysis
"""
import json
import logging
from enum import Enum
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class ReportType(Enum):
    """Available report types"""
    SECURITY_SUMMARY = "security_summary"
    TREND_ANALYSIS = "trend_analysis"
    COMPONENT_HEALTH = "component_health"
    CVE_CORRELATION = "cve_correlation"
    RISK_ASSESSMENT = "risk_assessment"

class ReportFormat(Enum):
    """Available report formats"""
    MARKDOWN = "markdown"
    JSON = "json"
    HTML = "html"
    PDF = "pdf"

class ReportingEngine:
    """
    Generates various types of reports from HSD data and analysis
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize reporting engine"""
        self.config = config or {}
        self.default_template = config.get('default_template', 'security_summary')
        self.include_charts = config.get('include_charts', True)
        
        logger.info("Reporting engine initialized")
    
    async def generate_report(self, report_type: str, hsd_data_list: List[Dict[str, Any]], 
                            format_type: str = "markdown", **kwargs) -> str:
        """
        Generate report based on type and format
        
        Args:
            report_type: Type of report to generate
            hsd_data_list: List of HSD data with analysis
            format_type: Output format
            **kwargs: Additional parameters
            
        Returns:
            Generated report as string
        """
        try:
            # Validate inputs
            if not hsd_data_list:
                return self._generate_empty_report(report_type, format_type)
            
            # Generate based on type
            if report_type == ReportType.SECURITY_SUMMARY.value:
                content = await self._generate_security_summary(hsd_data_list, **kwargs)
            elif report_type == ReportType.TREND_ANALYSIS.value:
                content = await self._generate_trend_analysis(hsd_data_list, **kwargs)
            elif report_type == ReportType.COMPONENT_HEALTH.value:
                content = await self._generate_component_health(hsd_data_list, **kwargs)
            elif report_type == ReportType.CVE_CORRELATION.value:
                content = await self._generate_cve_correlation(hsd_data_list, **kwargs)
            elif report_type == ReportType.RISK_ASSESSMENT.value:
                content = await self._generate_risk_assessment(hsd_data_list, **kwargs)
            else:
                content = await self._generate_security_summary(hsd_data_list, **kwargs)
            
            # Format output
            if format_type == ReportFormat.MARKDOWN.value:
                return content  # Already in markdown
            elif format_type == ReportFormat.JSON.value:
                return self._format_as_json(content, report_type, hsd_data_list)
            elif format_type == ReportFormat.HTML.value:
                return self._format_as_html(content, report_type)
            else:
                return content
                
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return f"# Report Generation Error\n\nError: {str(e)}"
    
    async def _generate_security_summary(self, hsd_data_list: List[Dict[str, Any]], **kwargs) -> str:
        """Generate security summary report"""
        report = f"# Security Summary Report\n\n"
        report += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**HSDs Analyzed:** {len(hsd_data_list)}\n\n"
        
        # Risk distribution
        risk_levels = {}
        security_scores = []
        critical_issues = []
        
        for hsd_data in hsd_data_list:
            # Get security analysis if available
            security_analysis = hsd_data.get('security_analysis', {})
            risk_level = security_analysis.get('risk_level', 'UNKNOWN')
            security_score = security_analysis.get('security_score', 0)
            
            risk_levels[risk_level] = risk_levels.get(risk_level, 0) + 1
            security_scores.append(security_score)
            
            # Collect critical issues
            if risk_level in ['CRITICAL', 'HIGH'] or security_score >= 7.0:
                critical_issues.append({
                    'id': hsd_data.get('id'),
                    'title': hsd_data.get('title', 'N/A'),
                    'risk_level': risk_level,
                    'security_score': security_score
                })
        
        # Risk distribution section
        report += f"## Risk Distribution\n\n"
        for level, count in sorted(risk_levels.items()):
            percentage = (count / len(hsd_data_list)) * 100
            report += f"- **{level}:** {count} issues ({percentage:.1f}%)\n"
        report += "\n"
        
        # Security metrics
        if security_scores:
            avg_score = sum(security_scores) / len(security_scores)
            max_score = max(security_scores)
            report += f"## Security Metrics\n\n"
            report += f"- **Average Security Score:** {avg_score:.2f}/10\n"
            report += f"- **Highest Security Score:** {max_score:.2f}/10\n"
            report += f"- **Issues Above 7.0:** {sum(1 for s in security_scores if s >= 7.0)}\n\n"
        
        # Critical issues
        if critical_issues:
            report += f"## Critical Security Issues ({len(critical_issues)})\n\n"
            for issue in critical_issues[:10]:  # Top 10
                report += f"### [{issue['id']}] {issue['title']}\n"
                report += f"- **Risk Level:** {issue['risk_level']}\n"
                report += f"- **Security Score:** {issue['security_score']:.1f}/10\n\n"
        
        # Security patterns analysis
        all_patterns = []
        cve_references = []
        
        for hsd_data in hsd_data_list:
            security_analysis = hsd_data.get('security_analysis', {})
            patterns = security_analysis.get('security_patterns', [])
            cves = security_analysis.get('cve_references', [])
            all_patterns.extend(patterns)
            cve_references.extend(cves)
        
        if all_patterns:
            from collections import Counter
            pattern_counts = Counter(all_patterns)
            
            report += f"## Top Security Patterns\n\n"
            for pattern, count in pattern_counts.most_common(10):
                report += f"- **{pattern}:** {count} occurrences\n"
            report += "\n"
        
        if cve_references:
            unique_cves = list(set(cve_references))
            report += f"## CVE References\n\n"
            report += f"- **Total CVE References:** {len(cve_references)}\n"
            report += f"- **Unique CVEs:** {len(unique_cves)}\n"
            for cve in unique_cves[:10]:
                report += f"- {cve}\n"
            report += "\n"
        
        # Recommendations
        report += f"## Recommendations\n\n"
        high_risk_count = risk_levels.get('CRITICAL', 0) + risk_levels.get('HIGH', 0)
        
        if high_risk_count > 0:
            report += f"1. **Immediate Action Required:** {high_risk_count} high-risk issues need immediate attention\n"
        
        if avg_score > 6.0:
            report += f"2. **Security Review:** Average security score ({avg_score:.1f}) indicates significant security concerns\n"
        
        if len(unique_cves) > 0:
            report += f"3. **CVE Monitoring:** {len(unique_cves)} known CVEs referenced - monitor for patches\n"
        
        report += f"4. **Regular Assessment:** Continue monitoring and analysis of security patterns\n"
        
        return report
    
    async def _generate_trend_analysis(self, hsd_data_list: List[Dict[str, Any]], **kwargs) -> str:
        """Generate trend analysis report"""
        report = f"# Trend Analysis Report\n\n"
        report += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**HSDs Analyzed:** {len(hsd_data_list)}\n\n"
        
        # Analyze trends by date
        date_counts = {}
        component_counts = {}
        severity_trends = {}
        
        for hsd_data in hsd_data_list:
            # Date analysis
            created_date = hsd_data.get('created_date', '')
            if created_date:
                try:
                    date_obj = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                    month_key = date_obj.strftime('%Y-%m')
                    date_counts[month_key] = date_counts.get(month_key, 0) + 1
                except:
                    pass
            
            # Component analysis
            component = hsd_data.get('component', 'Unknown')
            component_counts[component] = component_counts.get(component, 0) + 1
            
            # Severity trends
            severity = hsd_data.get('severity', 'Unknown')
            severity_trends[severity] = severity_trends.get(severity, 0) + 1
        
        # Monthly trends
        if date_counts:
            report += f"## Monthly Creation Trends\n\n"
            for month, count in sorted(date_counts.items())[-12:]:  # Last 12 months
                report += f"- **{month}:** {count} HSDs\n"
            report += "\n"
        
        # Component trends
        if component_counts:
            report += f"## Component Distribution\n\n"
            total_hsds = sum(component_counts.values())
            for component, count in sorted(component_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
                percentage = (count / total_hsds) * 100
                report += f"- **{component}:** {count} HSDs ({percentage:.1f}%)\n"
            report += "\n"
        
        # Severity trends
        if severity_trends:
            report += f"## Severity Distribution\n\n"
            for severity, count in sorted(severity_trends.items(), key=lambda x: x[1], reverse=True):
                percentage = (count / len(hsd_data_list)) * 100
                report += f"- **{severity}:** {count} HSDs ({percentage:.1f}%)\n"
            report += "\n"
        
        return report
    
    async def _generate_component_health(self, hsd_data_list: List[Dict[str, Any]], **kwargs) -> str:
        """Generate component health report"""
        report = f"# Component Health Report\n\n"
        report += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**HSDs Analyzed:** {len(hsd_data_list)}\n\n"
        
        # Analyze by component
        component_analysis = {}
        
        for hsd_data in hsd_data_list:
            component = hsd_data.get('component', 'Unknown')
            
            if component not in component_analysis:
                component_analysis[component] = {
                    'total_count': 0,
                    'critical_count': 0,
                    'high_count': 0,
                    'security_scores': [],
                    'open_count': 0,
                    'avg_age_days': 0
                }
            
            comp_data = component_analysis[component]
            comp_data['total_count'] += 1
            
            # Severity analysis
            severity = hsd_data.get('severity', '').lower()
            if 'critical' in severity:
                comp_data['critical_count'] += 1
            elif 'high' in severity:
                comp_data['high_count'] += 1
            
            # Security score
            security_analysis = hsd_data.get('security_analysis', {})
            security_score = security_analysis.get('security_score', 0)
            comp_data['security_scores'].append(security_score)
            
            # Status
            status = hsd_data.get('status', '').lower()
            if 'open' in status:
                comp_data['open_count'] += 1
            
            # Age calculation
            created_date = hsd_data.get('created_date', '')
            if created_date:
                try:
                    created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                    age_days = (datetime.now() - created.replace(tzinfo=None)).days
                    comp_data['avg_age_days'] += age_days
                except:
                    pass
        
        # Calculate averages and health scores
        for component, data in component_analysis.items():
            if data['security_scores']:
                data['avg_security_score'] = sum(data['security_scores']) / len(data['security_scores'])
            else:
                data['avg_security_score'] = 0
            
            if data['total_count'] > 0:
                data['avg_age_days'] = data['avg_age_days'] / data['total_count']
                data['critical_percentage'] = (data['critical_count'] / data['total_count']) * 100
                data['open_percentage'] = (data['open_count'] / data['total_count']) * 100
            
            # Calculate health score (0-100, higher is worse)
            health_score = 0
            health_score += min(data['critical_percentage'] * 2, 40)  # Critical issues
            health_score += min(data['avg_security_score'] * 5, 30)   # Security score
            health_score += min(data['open_percentage'], 20)          # Open issues
            health_score += min(data['avg_age_days'] / 10, 10)        # Age factor
            
            data['health_score'] = min(health_score, 100)
            
            # Health status
            if health_score >= 70:
                data['health_status'] = 'POOR'
            elif health_score >= 40:
                data['health_status'] = 'MODERATE'
            else:
                data['health_status'] = 'GOOD'
        
        # Generate report
        report += f"## Component Health Summary\n\n"
        
        # Sort by health score (worst first)
        sorted_components = sorted(component_analysis.items(), 
                                 key=lambda x: x[1]['health_score'], reverse=True)
        
        for component, data in sorted_components:
            report += f"### {component}\n"
            report += f"- **Health Status:** {data['health_status']} (Score: {data['health_score']:.1f}/100)\n"
            report += f"- **Total HSDs:** {data['total_count']}\n"
            report += f"- **Critical Issues:** {data['critical_count']} ({data['critical_percentage']:.1f}%)\n"
            report += f"- **Open Issues:** {data['open_count']} ({data['open_percentage']:.1f}%)\n"
            report += f"- **Avg Security Score:** {data['avg_security_score']:.2f}/10\n"
            report += f"- **Avg Age:** {data['avg_age_days']:.1f} days\n\n"
        
        return report
    
    async def _generate_cve_correlation(self, hsd_data_list: List[Dict[str, Any]], **kwargs) -> str:
        """Generate CVE correlation report"""
        report = f"# CVE Correlation Report\n\n"
        report += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**HSDs Analyzed:** {len(hsd_data_list)}\n\n"
        
        # Collect all CVE data
        cve_data = {}
        hsds_with_cves = []
        
        for hsd_data in hsd_data_list:
            security_analysis = hsd_data.get('security_analysis', {})
            cve_references = security_analysis.get('cve_references', [])
            
            if cve_references:
                hsds_with_cves.append({
                    'id': hsd_data.get('id'),
                    'title': hsd_data.get('title'),
                    'cves': cve_references
                })
                
                for cve in cve_references:
                    if cve not in cve_data:
                        cve_data[cve] = {
                            'count': 0,
                            'related_hsds': []
                        }
                    cve_data[cve]['count'] += 1
                    cve_data[cve]['related_hsds'].append(hsd_data.get('id'))
        
        # Summary statistics
        report += f"## CVE Correlation Summary\n\n"
        report += f"- **HSDs with CVE References:** {len(hsds_with_cves)} ({(len(hsds_with_cves)/len(hsd_data_list)*100):.1f}%)\n"
        report += f"- **Unique CVEs Referenced:** {len(cve_data)}\n"
        report += f"- **Total CVE References:** {sum(data['count'] for data in cve_data.values())}\n\n"
        
        # Most referenced CVEs
        if cve_data:
            report += f"## Most Referenced CVEs\n\n"
            sorted_cves = sorted(cve_data.items(), key=lambda x: x[1]['count'], reverse=True)
            
            for cve, data in sorted_cves[:10]:
                report += f"### {cve}\n"
                report += f"- **References:** {data['count']} HSDs\n"
                report += f"- **Related HSDs:** {', '.join(data['related_hsds'])}\n\n"
        
        # HSDs with CVE references
        if hsds_with_cves:
            report += f"## HSDs with CVE References\n\n"
            for hsd in hsds_with_cves:
                report += f"### [{hsd['id']}] {hsd['title']}\n"
                report += f"- **CVEs:** {', '.join(hsd['cves'])}\n\n"
        
        return report
    
    async def _generate_risk_assessment(self, hsd_data_list: List[Dict[str, Any]], **kwargs) -> str:
        """Generate risk assessment report"""
        report = f"# Risk Assessment Report\n\n"
        report += f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"**HSDs Analyzed:** {len(hsd_data_list)}\n\n"
        
        # Risk analysis
        risk_levels = {'CRITICAL': [], 'HIGH': [], 'MEDIUM': [], 'LOW': [], 'MINIMAL': []}
        security_scores = []
        
        for hsd_data in hsd_data_list:
            security_analysis = hsd_data.get('security_analysis', {})
            risk_level = security_analysis.get('risk_level', 'UNKNOWN')
            security_score = security_analysis.get('security_score', 0)
            
            if risk_level in risk_levels:
                risk_levels[risk_level].append({
                    'id': hsd_data.get('id'),
                    'title': hsd_data.get('title'),
                    'score': security_score,
                    'component': hsd_data.get('component', 'Unknown')
                })
            
            security_scores.append(security_score)
        
        # Risk distribution
        report += f"## Risk Level Distribution\n\n"
        total_hsds = len(hsd_data_list)
        
        for level, hsds in risk_levels.items():
            count = len(hsds)
            percentage = (count / total_hsds) * 100 if total_hsds > 0 else 0
            report += f"- **{level}:** {count} HSDs ({percentage:.1f}%)\n"
        report += "\n"
        
        # High-risk issues detail
        high_risk_hsds = risk_levels['CRITICAL'] + risk_levels['HIGH']
        if high_risk_hsds:
            report += f"## High-Risk Issues ({len(high_risk_hsds)})\n\n"
            
            # Sort by security score
            high_risk_hsds.sort(key=lambda x: x['score'], reverse=True)
            
            for hsd in high_risk_hsds[:20]:  # Top 20
                report += f"### [{hsd['id']}] {hsd['title']}\n"
                report += f"- **Security Score:** {hsd['score']:.1f}/10\n"
                report += f"- **Component:** {hsd['component']}\n\n"
        
        # Risk metrics
        if security_scores:
            avg_score = sum(security_scores) / len(security_scores)
            high_risk_count = sum(1 for score in security_scores if score >= 7.0)
            
            report += f"## Risk Metrics\n\n"
            report += f"- **Average Security Score:** {avg_score:.2f}/10\n"
            report += f"- **High-Risk Issues (≥7.0):** {high_risk_count}\n"
            report += f"- **Risk Ratio:** {(high_risk_count/len(security_scores)*100):.1f}%\n\n"
        
        return report
    
    def _generate_empty_report(self, report_type: str, format_type: str) -> str:
        """Generate empty report when no data available"""
        return f"""# {report_type.replace('_', ' ').title()} Report

**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**Status:** No data available

## Summary
No HSD data was provided for analysis.
"""
    
    def _format_as_json(self, content: str, report_type: str, hsd_data_list: List[Dict[str, Any]]) -> str:
        """Format report as JSON"""
        report_data = {
            'report_type': report_type,
            'generated_at': datetime.now().isoformat(),
            'hsd_count': len(hsd_data_list),
            'content': content,
            'metadata': {
                'format': 'json',
                'generator': 'hsdes_reporting_engine'
            }
        }
        return json.dumps(report_data, indent=2)
    
    def _format_as_html(self, content: str, report_type: str) -> str:
        """Format report as HTML"""
        # Simple markdown to HTML conversion
        html_content = content.replace('\n', '<br>\n')
        html_content = html_content.replace('# ', '<h1>').replace('\n', '</h1>\n', 1)
        html_content = html_content.replace('## ', '<h2>').replace('\n', '</h2>\n')
        html_content = html_content.replace('### ', '<h3>').replace('\n', '</h3>\n')
        html_content = html_content.replace('**', '<b>', 1).replace('**', '</b>', 1)
        
        return f"""<!DOCTYPE html>
<html>
<head>
    <title>{report_type.replace('_', ' ').title()} Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #2c3e50; }}
        h2 {{ color: #34495e; border-bottom: 1px solid #bdc3c7; }}
        h3 {{ color: #7f8c8d; }}
        code {{ background-color: #f8f9fa; padding: 2px 4px; }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>"""
