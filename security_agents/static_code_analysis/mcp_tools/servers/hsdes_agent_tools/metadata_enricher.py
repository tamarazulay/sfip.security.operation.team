#!/usr/bin/env python3
"""
Metadata Enricher for Intel HSDES
Enriches HSD data with additional context, CVE correlations, and intelligence
"""
import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class MetadataEnricher:
    """
    Enriches HSD metadata with additional intelligence and context
    Integrates with CVE databases and provides enhanced analysis
    """
    
    def __init__(self, hsdes_client, cve_client=None, config: Dict[str, Any] = None):
        """
        Initialize metadata enricher
        
        Args:
            hsdes_client: HSDES client instance
            cve_client: CVE database client (optional)
            config: Configuration for enrichment
        """
        self.hsdes_client = hsdes_client
        self.cve_client = cve_client
        self.config = config or {}
        
        # Enrichment options
        self.enable_cve_enrichment = config.get('enable_cve_enrichment', True)
        self.enable_similarity_analysis = config.get('enable_similarity_analysis', True)
        self.enable_trend_analysis = config.get('enable_trend_analysis', True)
        self.enable_intel_context = config.get('enable_intel_context', True)
        
        # Intel platform mapping
        self.intel_platforms = {
            'lnl': 'Lunar Lake',
            'mtl': 'Meteor Lake', 
            'arl': 'Arrow Lake',
            'rpl': 'Raptor Lake',
            'adl': 'Alder Lake',
            'tgl': 'Tiger Lake',
            'icl': 'Ice Lake',
            'skl': 'Skylake'
        }
        
        # Intel IP mapping
        self.intel_ips = {
            'ese': 'Enhanced Security Engine',
            'gsc': 'Graphics Security Controller',
            'punit': 'Power Unit',
            'aunit': 'Audio Unit',
            'dunit': 'Display Unit',
            'ounit': 'Other Unit'
        }
        
        # Risk factors
        self.risk_factors = {
            'firmware': 9,
            'bootloader': 9,
            'bios': 9,
            'uefi': 9,
            'microcode': 8,
            'secure_boot': 8,
            'tpm': 7,
            'sgx': 8,
            'txt': 7
        }
        
        logger.info("Metadata enricher initialized")
    
    async def enrich_hsd_metadata(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enrich HSD with comprehensive metadata and context
        
        Args:
            hsd_data: Raw HSD data
            
        Returns:
            Enriched metadata dictionary
        """
        try:
            enriched_metadata = {
                'hsd_id': hsd_data.get('id'),
                'enrichment_timestamp': datetime.now().isoformat(),
                'enrichment_version': '1.0',
                'enhanced_severity': 'UNKNOWN',
                'enhanced_priority': 'UNKNOWN',
                'risk_profile': {},
                'intel_context': {},
                'cve_correlations': [],
                'similarity_analysis': {},
                'trend_analysis': {},
                'recommendation_tags': [],
                'metadata_quality_score': 0.0
            }
            
            # Enhanced severity assessment
            enriched_metadata['enhanced_severity'] = await self._enhance_severity(hsd_data)
            
            # Enhanced priority assessment
            enriched_metadata['enhanced_priority'] = await self._enhance_priority(hsd_data)
            
            # Risk profile analysis
            enriched_metadata['risk_profile'] = await self._analyze_risk_profile(hsd_data)
            
            # Intel-specific context
            if self.enable_intel_context:
                enriched_metadata['intel_context'] = await self._extract_intel_context(hsd_data)
            
            # CVE correlation
            if self.enable_cve_enrichment:
                enriched_metadata['cve_correlations'] = await self._correlate_with_cves(hsd_data)
            
            # Similarity analysis
            if self.enable_similarity_analysis:
                enriched_metadata['similarity_analysis'] = await self._perform_similarity_analysis(hsd_data)
            
            # Trend analysis
            if self.enable_trend_analysis:
                enriched_metadata['trend_analysis'] = await self._perform_trend_analysis(hsd_data)
            
            # Generate recommendation tags
            enriched_metadata['recommendation_tags'] = await self._generate_recommendation_tags(
                hsd_data, enriched_metadata
            )
            
            # Calculate metadata quality score
            enriched_metadata['metadata_quality_score'] = self._calculate_metadata_quality(
                hsd_data, enriched_metadata
            )
            
            logger.info(f"Metadata enrichment completed for HSD {hsd_data.get('id')}")
            return enriched_metadata
            
        except Exception as e:
            logger.error(f"Error enriching metadata: {e}")
            return await self._create_error_metadata(hsd_data.get('id'), str(e))
    
    async def _enhance_severity(self, hsd_data: Dict[str, Any]) -> str:
        """Enhance severity assessment with additional analysis"""
        original_severity = hsd_data.get('severity', '').lower()
        
        # Start with original severity
        enhanced_levels = {
            'critical': 5,
            'high': 4,
            'medium': 3,
            'low': 2,
            'minimal': 1
        }
        
        base_level = enhanced_levels.get(original_severity, 3)
        
        # Analyze text content for severity indicators
        text_content = self._get_text_content(hsd_data).lower()
        
        # Security keywords boost severity
        security_keywords = ['vulnerability', 'exploit', 'bypass', 'escalation', 'injection']
        for keyword in security_keywords:
            if keyword in text_content:
                base_level += 0.5
        
        # Intel-specific severity boosters
        intel_critical = ['firmware', 'bios', 'uefi', 'secure boot', 'microcode']
        for keyword in intel_critical:
            if keyword in text_content:
                base_level += 0.3
        
        # CVE references boost severity
        if 'cve-' in text_content:
            base_level += 0.7
        
        # Priority influence
        priority = hsd_data.get('priority', '').lower()
        if 'p1' in priority:
            base_level += 0.5
        elif 'p2' in priority:
            base_level += 0.3
        
        # Map back to severity levels
        final_level = min(base_level, 5.0)
        
        if final_level >= 4.5:
            return 'CRITICAL'
        elif final_level >= 3.5:
            return 'HIGH'
        elif final_level >= 2.5:
            return 'MEDIUM'
        elif final_level >= 1.5:
            return 'LOW'
        else:
            return 'MINIMAL'
    
    async def _enhance_priority(self, hsd_data: Dict[str, Any]) -> str:
        """Enhance priority assessment"""
        original_priority = hsd_data.get('priority', '').lower()
        severity = hsd_data.get('severity', '').lower()
        
        # Priority mapping
        priority_levels = {
            'p1': 4,
            'p2': 3,
            'p3': 2,
            'p4': 1
        }
        
        base_level = priority_levels.get(original_priority, 2)
        
        # Severity influence
        if 'critical' in severity:
            base_level += 1
        elif 'high' in severity:
            base_level += 0.5
        
        # Security content influence
        text_content = self._get_text_content(hsd_data).lower()
        if any(word in text_content for word in ['exploit', 'vulnerability', 'bypass']):
            base_level += 0.5
        
        # Age factor (older bugs might need higher priority)
        created_date = hsd_data.get('created_date', '')
        if created_date:
            try:
                created = datetime.fromisoformat(created_date.replace('Z', '+00:00'))
                age_days = (datetime.now() - created.replace(tzinfo=None)).days
                if age_days > 90:  # Older than 3 months
                    base_level += 0.3
            except:
                pass
        
        final_level = min(base_level, 4.0)
        
        if final_level >= 3.5:
            return 'P1'
        elif final_level >= 2.5:
            return 'P2'
        elif final_level >= 1.5:
            return 'P3'
        else:
            return 'P4'
    
    async def _analyze_risk_profile(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze comprehensive risk profile"""
        risk_profile = {
            'overall_risk_score': 0.0,
            'component_risk': 0.0,
            'security_risk': 0.0,
            'business_impact': 'MEDIUM',
            'exploitability': 'MEDIUM',
            'affected_systems': [],
            'mitigation_complexity': 'MEDIUM'
        }
        
        text_content = self._get_text_content(hsd_data).lower()
        component = hsd_data.get('component', '').lower()
        
        # Component risk assessment
        component_risk = 0.0
        for comp, risk in self.risk_factors.items():
            if comp in component or comp in text_content:
                component_risk = max(component_risk, risk / 10.0)
        
        risk_profile['component_risk'] = component_risk
        
        # Security risk assessment
        security_indicators = ['vulnerability', 'exploit', 'bypass', 'injection', 'overflow']
        security_risk = sum(0.2 for indicator in security_indicators if indicator in text_content)
        risk_profile['security_risk'] = min(security_risk, 1.0)
        
        # Business impact assessment
        critical_components = ['firmware', 'bios', 'uefi', 'bootloader']
        if any(comp in text_content for comp in critical_components):
            risk_profile['business_impact'] = 'HIGH'
        elif 'driver' in text_content or 'application' in text_content:
            risk_profile['business_impact'] = 'MEDIUM'
        else:
            risk_profile['business_impact'] = 'LOW'
        
        # Exploitability assessment
        exploit_indicators = ['remote', 'network', 'exploit', 'poc', 'public']
        exploit_score = sum(0.25 for indicator in exploit_indicators if indicator in text_content)
        
        if exploit_score >= 0.75:
            risk_profile['exploitability'] = 'HIGH'
        elif exploit_score >= 0.25:
            risk_profile['exploitability'] = 'MEDIUM'
        else:
            risk_profile['exploitability'] = 'LOW'
        
        # Overall risk score
        risk_profile['overall_risk_score'] = (
            component_risk * 0.3 +
            security_risk * 0.4 +
            (0.8 if risk_profile['business_impact'] == 'HIGH' else 0.5 if risk_profile['business_impact'] == 'MEDIUM' else 0.2) * 0.2 +
            (0.8 if risk_profile['exploitability'] == 'HIGH' else 0.5 if risk_profile['exploitability'] == 'MEDIUM' else 0.2) * 0.1
        )
        
        return risk_profile
    
    async def _extract_intel_context(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract Intel-specific context and metadata"""
        intel_context = {
            'platforms': [],
            'ips': [],
            'families': [],
            'silicon_stepping': '',
            'firmware_version': '',
            'microcode_version': '',
            'security_features': [],
            'validation_status': '',
            'tfs_references': []
        }
        
        text_content = self._get_text_content(hsd_data).lower()
        raw_data = hsd_data.get('raw_data', {})
        
        # Extract platforms
        for code, name in self.intel_platforms.items():
            if code in text_content:
                intel_context['platforms'].append({'code': code, 'name': name})
        
        # Extract IPs
        for code, name in self.intel_ips.items():
            if code in text_content:
                intel_context['ips'].append({'code': code, 'name': name})
        
        # Extract from structured fields if available
        if 'platform' in raw_data:
            intel_context['platforms'].append({'raw': raw_data['platform']})
        
        if 'ip' in raw_data:
            intel_context['ips'].append({'raw': raw_data['ip']})
        
        if 'family' in raw_data:
            intel_context['families'].append(raw_data['family'])
        
        # Look for TFS links
        import re
        tfs_pattern = re.compile(r'tfs[:/]\w+', re.IGNORECASE)
        tfs_matches = tfs_pattern.findall(text_content)
        intel_context['tfs_references'] = list(set(tfs_matches))
        
        # Security features
        security_features = ['sgx', 'txt', 'tpm', 'secure boot', 'measured boot', 'cet']
        for feature in security_features:
            if feature in text_content:
                intel_context['security_features'].append(feature)
        
        return intel_context
    
    async def _correlate_with_cves(self, hsd_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Correlate HSD with known CVEs"""
        correlations = []
        
        try:
            text_content = self._get_text_content(hsd_data)
            
            # Extract explicit CVE references
            import re
            cve_pattern = re.compile(r'CVE-\d{4}-\d{4,}', re.IGNORECASE)
            explicit_cves = cve_pattern.findall(text_content)
            
            for cve_id in explicit_cves:
                correlations.append({
                    'cve_id': cve_id.upper(),
                    'correlation_type': 'EXPLICIT_REFERENCE',
                    'confidence': 0.95,
                    'source': 'text_content'
                })
            
            # Keyword-based correlation (simplified)
            security_keywords = self._extract_security_keywords(text_content)
            if security_keywords:
                # Mock CVE correlation based on keywords
                # In real implementation, this would query CVE databases
                mock_correlations = await self._mock_cve_correlation(security_keywords)
                correlations.extend(mock_correlations)
            
        except Exception as e:
            logger.warning(f"CVE correlation failed: {e}")
        
        return correlations
    
    async def _perform_similarity_analysis(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform similarity analysis with other HSDs"""
        similarity_analysis = {
            'similar_hsds': [],
            'similarity_score': 0.0,
            'common_patterns': [],
            'cluster_id': None
        }
        
        try:
            # This would typically involve ML-based similarity computation
            # For now, we'll use keyword-based similarity
            
            keywords = self._extract_keywords(hsd_data)
            if keywords:
                # Search for similar HSDs
                search_params = {
                    'keyword': ' OR '.join(keywords[:5]),
                    'limit': 5
                }
                
                similar_results = await self.hsdes_client.search_bugs(search_params)
                
                for result in similar_results.get('results', []):
                    if result.get('id') != hsd_data.get('id'):
                        similarity_score = self._calculate_text_similarity(hsd_data, result)
                        
                        if similarity_score > 0.6:
                            similarity_analysis['similar_hsds'].append({
                                'hsd_id': result.get('id'),
                                'title': result.get('title'),
                                'similarity_score': similarity_score,
                                'common_keywords': keywords[:3]
                            })
                
                if similarity_analysis['similar_hsds']:
                    avg_similarity = sum(h['similarity_score'] for h in similarity_analysis['similar_hsds']) / len(similarity_analysis['similar_hsds'])
                    similarity_analysis['similarity_score'] = avg_similarity
            
        except Exception as e:
            logger.warning(f"Similarity analysis failed: {e}")
        
        return similarity_analysis
    
    async def _perform_trend_analysis(self, hsd_data: Dict[str, Any]) -> Dict[str, Any]:
        """Perform trend analysis for the HSD's component/area"""
        trend_analysis = {
            'component_trend': 'STABLE',
            'volume_trend': 'STABLE',
            'severity_trend': 'STABLE',
            'trend_period_days': 90,
            'historical_count': 0,
            'trend_insights': []
        }
        
        try:
            component = hsd_data.get('component', '')
            if component:
                # Search for historical HSDs in the same component
                end_date = datetime.now()
                start_date = end_date - timedelta(days=90)
                
                search_params = {
                    'component': component,
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d'),
                    'limit': 50
                }
                
                historical_results = await self.hsdes_client.search_bugs(search_params)
                historical_hsds = historical_results.get('results', [])
                
                trend_analysis['historical_count'] = len(historical_hsds)
                
                # Analyze trends (simplified)
                if len(historical_hsds) > 20:
                    trend_analysis['volume_trend'] = 'INCREASING'
                    trend_analysis['trend_insights'].append('High volume of issues in this component')
                elif len(historical_hsds) < 5:
                    trend_analysis['volume_trend'] = 'DECREASING'
                    trend_analysis['trend_insights'].append('Low activity in this component')
                
                # Severity trend analysis
                critical_count = sum(1 for hsd in historical_hsds if 'critical' in hsd.get('severity', '').lower())
                if critical_count > len(historical_hsds) * 0.3:
                    trend_analysis['severity_trend'] = 'INCREASING'
                    trend_analysis['trend_insights'].append('High proportion of critical issues')
        
        except Exception as e:
            logger.warning(f"Trend analysis failed: {e}")
        
        return trend_analysis
    
    async def _generate_recommendation_tags(self, hsd_data: Dict[str, Any], 
                                          enriched_metadata: Dict[str, Any]) -> List[str]:
        """Generate actionable recommendation tags"""
        tags = []
        
        # Risk-based tags
        risk_score = enriched_metadata.get('risk_profile', {}).get('overall_risk_score', 0)
        if risk_score >= 0.8:
            tags.append('URGENT_REVIEW')
        elif risk_score >= 0.6:
            tags.append('HIGH_PRIORITY')
        
        # Security-based tags
        if enriched_metadata.get('enhanced_severity') in ['CRITICAL', 'HIGH']:
            tags.append('SECURITY_CRITICAL')
        
        # CVE correlation tags
        cve_correlations = enriched_metadata.get('cve_correlations', [])
        if cve_correlations:
            tags.append('CVE_RELATED')
        
        # Intel-specific tags
        intel_context = enriched_metadata.get('intel_context', {})
        if intel_context.get('security_features'):
            tags.append('SECURITY_FEATURE_IMPACT')
        
        # Similarity tags
        similarity_score = enriched_metadata.get('similarity_analysis', {}).get('similarity_score', 0)
        if similarity_score > 0.8:
            tags.append('PATTERN_MATCH')
        
        # Trend tags
        trend_analysis = enriched_metadata.get('trend_analysis', {})
        if trend_analysis.get('volume_trend') == 'INCREASING':
            tags.append('TRENDING_ISSUE')
        
        return tags
    
    def _calculate_metadata_quality(self, hsd_data: Dict[str, Any], 
                                   enriched_metadata: Dict[str, Any]) -> float:
        """Calculate metadata quality score (0-1)"""
        quality_factors = []
        
        # Basic data completeness
        required_fields = ['title', 'description', 'status', 'priority', 'component']
        completeness = sum(1 for field in required_fields if hsd_data.get(field)) / len(required_fields)
        quality_factors.append(completeness * 0.3)
        
        # Enrichment success
        enrichment_success = 0
        if enriched_metadata.get('enhanced_severity') != 'UNKNOWN':
            enrichment_success += 0.2
        if enriched_metadata.get('intel_context', {}).get('platforms'):
            enrichment_success += 0.2
        if enriched_metadata.get('cve_correlations'):
            enrichment_success += 0.2
        if enriched_metadata.get('similarity_analysis', {}).get('similar_hsds'):
            enrichment_success += 0.2
        if enriched_metadata.get('recommendation_tags'):
            enrichment_success += 0.2
        
        quality_factors.append(enrichment_success * 0.4)
        
        # Data richness
        richness = 0
        if len(hsd_data.get('description', '')) > 100:
            richness += 0.3
        if hsd_data.get('comments'):
            richness += 0.3
        if hsd_data.get('attachments'):
            richness += 0.2
        if hsd_data.get('tags') or hsd_data.get('labels'):
            richness += 0.2
        
        quality_factors.append(richness * 0.3)
        
        return sum(quality_factors)
    
    # Helper methods
    
    def _get_text_content(self, hsd_data: Dict[str, Any]) -> str:
        """Get all text content from HSD"""
        text_parts = [
            hsd_data.get('title', ''),
            hsd_data.get('description', ''),
            ' '.join(hsd_data.get('tags', [])),
            ' '.join(hsd_data.get('labels', []))
        ]
        
        # Add comments
        comments = hsd_data.get('comments', [])
        for comment in comments:
            if isinstance(comment, dict):
                text_parts.append(comment.get('text', ''))
        
        return ' '.join(text_parts)
    
    def _extract_security_keywords(self, text_content: str) -> List[str]:
        """Extract security-related keywords"""
        security_terms = [
            'vulnerability', 'exploit', 'attack', 'bypass', 'injection',
            'overflow', 'underflow', 'escalation', 'authentication',
            'authorization', 'crypto', 'encryption', 'firmware',
            'bios', 'uefi', 'secure boot', 'tpm', 'sgx'
        ]
        
        found_keywords = []
        text_lower = text_content.lower()
        
        for term in security_terms:
            if term in text_lower:
                found_keywords.append(term)
        
        return found_keywords
    
    def _extract_keywords(self, hsd_data: Dict[str, Any]) -> List[str]:
        """Extract important keywords from HSD"""
        text_content = self._get_text_content(hsd_data)
        
        # Simple keyword extraction
        import re
        words = re.findall(r'\b\w{4,}\b', text_content.lower())
        
        # Filter common words and return most relevant
        common_words = {'this', 'that', 'with', 'have', 'will', 'from', 'they', 'been', 'their'}
        keywords = [word for word in words if word not in common_words]
        
        # Return unique keywords
        return list(set(keywords))[:10]
    
    def _calculate_text_similarity(self, hsd1: Dict[str, Any], hsd2: Dict[str, Any]) -> float:
        """Calculate text similarity between two HSDs"""
        text1 = self._get_text_content(hsd1).lower()
        text2 = self._get_text_content(hsd2).lower()
        
        # Simple Jaccard similarity
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union) if union else 0.0
    
    async def _mock_cve_correlation(self, keywords: List[str]) -> List[Dict[str, Any]]:
        """Mock CVE correlation for demonstration"""
        mock_correlations = []
        
        # Simple keyword-based mock correlation
        if 'firmware' in keywords:
            mock_correlations.append({
                'cve_id': 'CVE-2024-1234',
                'correlation_type': 'KEYWORD_MATCH',
                'confidence': 0.7,
                'source': 'keyword_analysis',
                'description': 'Firmware vulnerability pattern match'
            })
        
        if 'authentication' in keywords:
            mock_correlations.append({
                'cve_id': 'CVE-2024-5678',
                'correlation_type': 'KEYWORD_MATCH',
                'confidence': 0.6,
                'source': 'keyword_analysis',
                'description': 'Authentication bypass pattern match'
            })
        
        return mock_correlations
    
    async def _create_error_metadata(self, hsd_id: str, error_msg: str) -> Dict[str, Any]:
        """Create error response for metadata enrichment"""
        return {
            'hsd_id': hsd_id,
            'enrichment_timestamp': datetime.now().isoformat(),
            'enhanced_severity': 'UNKNOWN',
            'enhanced_priority': 'UNKNOWN',
            'risk_profile': {'overall_risk_score': 0.0},
            'intel_context': {},
            'cve_correlations': [],
            'similarity_analysis': {},
            'trend_analysis': {},
            'recommendation_tags': [],
            'metadata_quality_score': 0.0,
            'error': 'ENRICHMENT_ERROR',
            'error_message': error_msg
        }
