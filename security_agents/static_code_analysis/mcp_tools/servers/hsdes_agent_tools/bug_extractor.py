#!/usr/bin/env python3
"""
Bug Data Extractor for Intel HSDES
Analyzes and extracts relevant information from HSD data with security focus
"""
import re
import logging
from typing import Dict, List, Any, Optional, Set
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class BugDataExtractor:
    """
    Extracts and analyzes security-relevant data from Intel HSDs
    Focuses on security patterns, CVE correlations, and risk assessment
    """
    
    def __init__(self, hsdes_client, config: Dict[str, Any]):
        """
        Initialize bug data extractor
        
        Args:
            hsdes_client: HSDES client instance
            config: Configuration for extraction and analysis
        """
        self.hsdes_client = hsdes_client
        self.config = config
        
        # Security patterns
        self.security_keywords = config.get('security_patterns', [
            'vulnerability', 'exploit', 'security', 'cve', 'attack', 'bypass',
            'injection', 'overflow', 'underflow', 'escalation', 'privilege',
            'authentication', 'authorization', 'crypto', 'encryption',
            'malware', 'virus', 'backdoor', 'trojan', 'rootkit'
        ])
        
        # Intel-specific security patterns
        self.intel_security_patterns = [
            'firmware', 'bios', 'uefi', 'microcode', 'sgx', 'txt', 'tpm',
            'secure boot', 'measured boot', 'silicon', 'hardware',
            'side channel', 'spectre', 'meltdown', 'cache', 'timing'
        ]
        
        # Severity indicators
        self.high_severity_indicators = [
            'critical', 'high', 'severe', 'urgent', 'immediate',
            'remote code execution', 'privilege escalation', 'bypass',
            'zero day', 'exploit', 'poc', 'proof of concept'
        ]
        
        # Component risk mapping
        self.component_risk_mapping = {
            'firmware': 9,
            'bios': 9,
            'uefi': 9,
            'microcode': 8,
            'sgx': 8,
            'txt': 7,
            'authentication': 8,
            'crypto': 7,
            'network': 6,
            'usb': 6,
            'pci': 6
        }
        
        # CVE pattern
        self.cve_pattern = re.compile(r'CVE-\d{4}-\d{4,}', re.IGNORECASE)
        
        logger.info("Bug data extractor initialized")
    
    async def extract_security_data(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract comprehensive security data from HSD
        
        Args:
            hsd_data: Raw HSD data from API
            
        Returns:
            Dictionary with extracted security information
        """
        try:
            security_analysis = {
                'hsd_id': hsd_data.get('id'),
                'security_score': 0.0,
                'risk_level': 'UNKNOWN',
                'security_patterns': [],
                'cve_references': [],
                'threat_categories': [],
                'impact_assessment': '',
                'remediation_priority': 'MEDIUM',
                'component_risk': 0,
                'intel_specific_risks': [],
                'keywords_found': [],
                'severity_indicators': [],
                'extraction_timestamp': datetime.now().isoformat()
            }
            
            # Extract text fields for analysis
            text_fields = self._extract_text_content(hsd_data)
            
            # Analyze security patterns
            security_analysis.update(await self._analyze_security_patterns(text_fields))
            
            # Extract CVE references
            security_analysis['cve_references'] = self._extract_cve_references(text_fields)
            
            # Calculate security score
            security_analysis['security_score'] = await self._calculate_security_score(
                hsd_data, security_analysis
            )
            
            # Determine risk level
            security_analysis['risk_level'] = self._determine_risk_level(
                security_analysis['security_score']
            )
            
            # Generate impact assessment
            security_analysis['impact_assessment'] = await self._generate_impact_assessment(
                hsd_data, security_analysis
            )
            
            # Determine remediation priority
            security_analysis['remediation_priority'] = self._determine_remediation_priority(
                security_analysis['security_score'], hsd_data
            )
            
            logger.info(f"Security analysis completed for HSD {hsd_data.get('id')}")
            return security_analysis
            
        except Exception as e:
            logger.error(f"Error extracting security data: {e}")
            return await self._create_error_analysis(hsd_data.get('id'), str(e))
    
    def _extract_text_content(self, hsd_data: Dict[str, Any]) -> str:
        """Extract all text content from HSD for analysis"""
        text_parts = []
        
        # Basic fields
        text_parts.append(hsd_data.get('title', ''))
        text_parts.append(hsd_data.get('description', ''))
        
        # Comments
        comments = hsd_data.get('comments', [])
        for comment in comments:
            if isinstance(comment, dict):
                text_parts.append(comment.get('text', ''))
            elif isinstance(comment, str):
                text_parts.append(comment)
        
        # Tags and labels
        tags = hsd_data.get('tags', [])
        labels = hsd_data.get('labels', [])
        text_parts.extend(tags)
        text_parts.extend(labels)
        
        # Intel-specific fields
        intel_fields = ['platform', 'ip', 'family', 'project', 'root_cause']
        for field in intel_fields:
            if field in hsd_data:
                text_parts.append(str(hsd_data[field]))
        
        return ' '.join(text_parts).lower()
    
    async def _analyze_security_patterns(self, text_content: str) -> Dict[str, Any]:
        """Analyze text content for security patterns"""
        patterns_found = []
        intel_risks = []
        keywords_found = []
        severity_indicators = []
        threat_categories = set()
        
        # Check security keywords
        for keyword in self.security_keywords:
            if keyword.lower() in text_content:
                patterns_found.append(keyword)
                keywords_found.append(keyword)
                
                # Categorize threats
                if keyword in ['vulnerability', 'exploit', 'attack']:
                    threat_categories.add('Vulnerability')
                elif keyword in ['authentication', 'authorization']:
                    threat_categories.add('Access Control')
                elif keyword in ['crypto', 'encryption']:
                    threat_categories.add('Cryptographic')
                elif keyword in ['injection', 'overflow']:
                    threat_categories.add('Input Validation')
        
        # Check Intel-specific patterns
        for pattern in self.intel_security_patterns:
            if pattern.lower() in text_content:
                intel_risks.append(pattern)
                patterns_found.append(pattern)
                
                # Intel-specific threat categories
                if pattern in ['firmware', 'bios', 'uefi']:
                    threat_categories.add('Firmware Security')
                elif pattern in ['sgx', 'txt', 'tpm']:
                    threat_categories.add('Hardware Security')
                elif pattern in ['side channel', 'spectre', 'meltdown']:
                    threat_categories.add('Side Channel Attack')
        
        # Check severity indicators
        for indicator in self.high_severity_indicators:
            if indicator.lower() in text_content:
                severity_indicators.append(indicator)
        
        return {
            'security_patterns': list(set(patterns_found)),
            'intel_specific_risks': intel_risks,
            'keywords_found': keywords_found,
            'severity_indicators': severity_indicators,
            'threat_categories': list(threat_categories)
        }
    
    def _extract_cve_references(self, text_content: str) -> List[str]:
        """Extract CVE references from text"""
        cve_matches = self.cve_pattern.findall(text_content)
        return list(set(cve_matches))  # Remove duplicates
    
    async def _calculate_security_score(self, hsd_data: Dict[str, Any], 
                                       security_analysis: Dict[str, Any]) -> float:
        """Calculate overall security score (0-10)"""
        base_score = 3.0  # Base score
        
        # Security patterns weight
        pattern_count = len(security_analysis.get('security_patterns', []))
        pattern_score = min(pattern_count * 0.5, 3.0)
        
        # Severity indicators weight
        severity_count = len(security_analysis.get('severity_indicators', []))
        severity_score = min(severity_count * 0.8, 2.5)
        
        # CVE references weight
        cve_count = len(security_analysis.get('cve_references', []))
        cve_score = min(cve_count * 1.0, 2.0)
        
        # Component risk weight
        component = hsd_data.get('component', '').lower()
        component_score = 0
        for comp, risk in self.component_risk_mapping.items():
            if comp in component:
                component_score = max(component_score, risk * 0.3)
        
        # Priority/Severity weight from HSD metadata
        priority_score = 0
        priority = hsd_data.get('priority', '').lower()
        if 'p1' in priority or 'critical' in priority:
            priority_score = 1.5
        elif 'p2' in priority or 'high' in priority:
            priority_score = 1.0
        elif 'p3' in priority or 'medium' in priority:
            priority_score = 0.5
        
        severity_score_meta = 0
        severity = hsd_data.get('severity', '').lower()
        if 'critical' in severity:
            severity_score_meta = 1.5
        elif 'high' in severity:
            severity_score_meta = 1.0
        elif 'medium' in severity:
            severity_score_meta = 0.5
        
        # Intel-specific risks weight
        intel_risk_count = len(security_analysis.get('intel_specific_risks', []))
        intel_score = min(intel_risk_count * 0.7, 2.0)
        
        # Calculate total score
        total_score = (base_score + pattern_score + severity_score + 
                      cve_score + component_score + priority_score + 
                      severity_score_meta + intel_score)
        
        return min(total_score, 10.0)
    
    def _determine_risk_level(self, security_score: float) -> str:
        """Determine risk level based on security score"""
        if security_score >= 8.0:
            return 'CRITICAL'
        elif security_score >= 6.0:
            return 'HIGH'
        elif security_score >= 4.0:
            return 'MEDIUM'
        elif security_score >= 2.0:
            return 'LOW'
        else:
            return 'MINIMAL'
    
    async def _generate_impact_assessment(self, hsd_data: Dict[str, Any], 
                                         security_analysis: Dict[str, Any]) -> str:
        """Generate human-readable impact assessment"""
        impact_parts = []
        
        risk_level = security_analysis.get('risk_level', 'UNKNOWN')
        score = security_analysis.get('security_score', 0)
        
        # Base impact
        impact_parts.append(f"Risk Level: {risk_level} (Score: {score:.1f}/10)")
        
        # Security patterns impact
        patterns = security_analysis.get('security_patterns', [])
        if patterns:
            impact_parts.append(f"Security concerns identified: {', '.join(patterns[:3])}")
        
        # CVE correlation impact
        cves = security_analysis.get('cve_references', [])
        if cves:
            impact_parts.append(f"Related to known CVEs: {', '.join(cves[:2])}")
        
        # Component-specific impact
        component = hsd_data.get('component', '')
        if component:
            impact_parts.append(f"Affects {component} component")
        
        # Intel-specific impact
        intel_risks = security_analysis.get('intel_specific_risks', [])
        if intel_risks:
            impact_parts.append(f"Intel-specific risks: {', '.join(intel_risks[:2])}")
        
        # Threat categories impact
        threats = security_analysis.get('threat_categories', [])
        if threats:
            impact_parts.append(f"Threat types: {', '.join(threats[:2])}")
        
        return '. '.join(impact_parts)
    
    def _determine_remediation_priority(self, security_score: float, 
                                      hsd_data: Dict[str, Any]) -> str:
        """Determine remediation priority"""
        # Base on security score
        if security_score >= 8.0:
            return 'IMMEDIATE'
        elif security_score >= 6.0:
            return 'HIGH'
        elif security_score >= 4.0:
            return 'MEDIUM'
        elif security_score >= 2.0:
            return 'LOW'
        
        # Consider HSD metadata
        priority = hsd_data.get('priority', '').lower()
        if 'p1' in priority:
            return 'IMMEDIATE'
        elif 'p2' in priority:
            return 'HIGH'
        
        severity = hsd_data.get('severity', '').lower()
        if 'critical' in severity:
            return 'IMMEDIATE'
        elif 'high' in severity:
            return 'HIGH'
        
        return 'MEDIUM'
    
    async def extract_related_bugs(self, hsd_data: Dict[str, Any], 
                                  similarity_threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Find related bugs based on content similarity"""
        try:
            # Extract keywords from current HSD
            text_content = self._extract_text_content(hsd_data)
            keywords = self._extract_keywords(text_content)
            
            # Search for similar HSDs
            search_params = {
                'keyword': ' OR '.join(keywords[:5]),  # Use top 5 keywords
                'limit': 10
            }
            
            search_results = await self.hsdes_client.search_bugs(search_params)
            related_bugs = []
            
            for result in search_results.get('results', []):
                if result.get('id') != hsd_data.get('id'):  # Exclude self
                    similarity = self._calculate_similarity(hsd_data, result)
                    if similarity >= similarity_threshold:
                        related_bugs.append({
                            'id': result.get('id'),
                            'title': result.get('title'),
                            'similarity': similarity,
                            'common_keywords': keywords[:3]
                        })
            
            # Sort by similarity
            related_bugs.sort(key=lambda x: x['similarity'], reverse=True)
            return related_bugs[:5]  # Return top 5 matches
            
        except Exception as e:
            logger.error(f"Error finding related bugs: {e}")
            return []
    
    def _extract_keywords(self, text_content: str) -> List[str]:
        """Extract important keywords from text"""
        # Simple keyword extraction (can be enhanced with NLP)
        words = re.findall(r'\b\w{4,}\b', text_content.lower())
        
        # Filter common words
        common_words = {'this', 'that', 'with', 'have', 'will', 'from', 'they', 'been', 'have', 'were', 'been', 'their'}
        keywords = [word for word in words if word not in common_words]
        
        # Count frequency and return most common
        from collections import Counter
        word_counts = Counter(keywords)
        return [word for word, count in word_counts.most_common(10)]
    
    def _calculate_similarity(self, hsd1: Dict[str, Any], hsd2: Dict[str, Any]) -> float:
        """Calculate similarity between two HSDs"""
        # Simple similarity based on common keywords
        text1 = self._extract_text_content(hsd1)
        text2 = self._extract_text_content(hsd2)
        
        keywords1 = set(self._extract_keywords(text1))
        keywords2 = set(self._extract_keywords(text2))
        
        if not keywords1 or not keywords2:
            return 0.0
        
        intersection = keywords1.intersection(keywords2)
        union = keywords1.union(keywords2)
        
        jaccard_similarity = len(intersection) / len(union) if union else 0.0
        
        # Boost similarity for same component
        if hsd1.get('component') == hsd2.get('component'):
            jaccard_similarity += 0.2
        
        # Boost similarity for same priority/severity
        if hsd1.get('priority') == hsd2.get('priority'):
            jaccard_similarity += 0.1
        
        return min(jaccard_similarity, 1.0)
    
    async def _create_error_analysis(self, hsd_id: str, error_msg: str) -> Dict[str, Any]:
        """Create error response for security analysis"""
        return {
            'hsd_id': hsd_id,
            'security_score': 0.0,
            'risk_level': 'UNKNOWN',
            'security_patterns': [],
            'cve_references': [],
            'threat_categories': [],
            'impact_assessment': f'Error during analysis: {error_msg}',
            'remediation_priority': 'UNKNOWN',
            'component_risk': 0,
            'intel_specific_risks': [],
            'keywords_found': [],
            'severity_indicators': [],
            'error': 'ANALYSIS_ERROR',
            'error_message': error_msg,
            'extraction_timestamp': datetime.now().isoformat()
        }
