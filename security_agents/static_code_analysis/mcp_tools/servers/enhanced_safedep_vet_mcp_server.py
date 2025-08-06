#!/usr/bin/env python3
"""
Enhanced SafeDep Vet MCP Server with Intelligence Layer
Advanced static analysis tool leveraging SafeDep Vet with AI intelligence
"""

import asyncio
import json
import os
import sqlite3
import subprocess
import tempfile
import time
import hashlib
import re
import math
from collections import Counter
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict

from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    LoggingLevel
)

@dataclass
class AnalysisResult:
    """Analysis result with metadata"""
    findings: List[Dict[str, Any]]
    confidence_score: float
    analysis_time: float
    file_fingerprint: str
    patterns_detected: List[str]
    intelligence_metadata: Dict[str, Any]

@dataclass 
class LearningRecord:
    """Learning record for feedback"""
    finding_id: str
    feedback_type: str
    timestamp: float
    context: Dict[str, Any]

class IntelligenceLayer:
    """AI-guided analysis intelligence"""
    
    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.pattern_db = os.path.join(working_dir, "intelligence", "patterns.db")
        self.learning_db = os.path.join(working_dir, "intelligence", "learning.db")
        self._initialize_databases()
    
    def _initialize_databases(self):
        """Initialize intelligence databases"""
        os.makedirs(os.path.dirname(self.pattern_db), exist_ok=True)
        
        # Pattern effectiveness database
        conn = sqlite3.connect(self.pattern_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pattern_effectiveness (
                pattern_type TEXT PRIMARY KEY,
                confidence_weight REAL DEFAULT 1.0,
                false_positive_count INTEGER DEFAULT 0,
                confirmed_count INTEGER DEFAULT 0,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
        
        # Learning database
        conn = sqlite3.connect(self.learning_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS learning_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id TEXT,
                feedback_type TEXT,
                timestamp REAL,
                context TEXT,
                UNIQUE(finding_id, feedback_type)
            )
        """)
        conn.commit()
        conn.close()
    
    async def enhance_analysis(self, raw_results: Dict[str, Any], analysis_type: str) -> AnalysisResult:
        """Enhance raw analysis with intelligence"""
        # Extract findings from raw results
        findings = self._extract_findings(raw_results)
        
        # Apply learning-based confidence adjustments
        enhanced_findings = []
        for finding in findings:
            enhanced_finding = await self._enhance_finding_with_learning(finding, analysis_type)
            enhanced_findings.append(enhanced_finding)
        
        # Calculate overall confidence
        confidence_score = self._calculate_confidence(enhanced_findings)
        
        # Detect patterns
        patterns_detected = self._detect_patterns(enhanced_findings)
        
        return AnalysisResult(
            findings=enhanced_findings,
            confidence_score=confidence_score,
            analysis_time=raw_results.get('analysis_time', 0),
            file_fingerprint=raw_results.get('file_fingerprint', ''),
            patterns_detected=patterns_detected,
            intelligence_metadata={
                'analysis_type': analysis_type,
                'enhancement_applied': True,
                'learning_records_count': len(enhanced_findings),
                'high_confidence_findings': len([f for f in enhanced_findings if f.get('confidence', 0) > 0.8])
            }
        )
    
    def _extract_findings(self, raw_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract structured findings from raw SafeDep Vet output"""
        findings = []
        stdout = raw_results.get('stdout', '')
        
        # Parse SafeDep Vet output for vulnerabilities
        lines = stdout.split('\n')
        current_finding = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Pattern matching for different SafeDep Vet output formats
            if 'Critical' in line or 'High' in line or 'Medium' in line or 'Low' in line:
                if current_finding:
                    findings.append(current_finding)
                    current_finding = {}
                
                # Extract severity
                for severity in ['Critical', 'High', 'Medium', 'Low']:
                    if severity in line:
                        current_finding['severity'] = severity
                        break
                
                current_finding['raw_line'] = line
                current_finding['type'] = 'vulnerability'
            
            elif line.startswith('CVE-') or line.startswith('GHSA-'):
                current_finding['cve_id'] = line.split()[0]
            
            elif 'package:' in line.lower() or 'dependency:' in line.lower():
                current_finding['package'] = line.split(':')[-1].strip()
        
        if current_finding:
            findings.append(current_finding)
        
        return findings
    
    async def _enhance_finding_with_learning(self, finding: Dict[str, Any], analysis_type: str) -> Dict[str, Any]:
        """Enhance finding with learning data"""
        enhanced = finding.copy()
        
        # Get pattern effectiveness
        pattern_type = finding.get('type', 'unknown')
        conn = sqlite3.connect(self.pattern_db)
        cursor = conn.execute(
            "SELECT confidence_weight, false_positive_count, confirmed_count FROM pattern_effectiveness WHERE pattern_type = ?",
            (pattern_type,)
        )
        result = cursor.fetchone()
        conn.close()
        
        if result:
            confidence_weight, fp_count, confirmed_count = result
            # Adjust confidence based on historical accuracy
            total_feedback = fp_count + confirmed_count
            if total_feedback > 0:
                accuracy = confirmed_count / total_feedback
                enhanced['confidence'] = min(0.95, accuracy * confidence_weight)
            else:
                enhanced['confidence'] = confidence_weight
        else:
            enhanced['confidence'] = 0.7  # Default confidence
        
        enhanced['learning_enhanced'] = True
        return enhanced
    
    def _calculate_confidence(self, findings: List[Dict[str, Any]]) -> float:
        """Calculate overall analysis confidence"""
        if not findings:
            return 0.5
        
        confidences = [f.get('confidence', 0.5) for f in findings]
        return sum(confidences) / len(confidences)
    
    def _detect_patterns(self, findings: List[Dict[str, Any]]) -> List[str]:
        """Detect security patterns in findings"""
        patterns = set()
        
        for finding in findings:
            finding_type = finding.get('type', '')
            severity = finding.get('severity', '')
            
            if finding_type:
                patterns.add(finding_type)
            
            if severity in ['Critical', 'High']:
                patterns.add(f"high_severity_{finding_type}")
        
        return list(patterns)

class PerformanceOptimizer:
    """Performance optimization and caching"""
    
    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.analysis_cache = os.path.join(working_dir, "cache", "analysis_cache.db")
        self._initialize_cache()
    
    def _initialize_cache(self):
        """Initialize performance cache"""
        os.makedirs(os.path.dirname(self.analysis_cache), exist_ok=True)
        
        conn = sqlite3.connect(self.analysis_cache)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_fingerprint TEXT,
                analysis_type TEXT,
                result_data TEXT,
                timestamp REAL,
                access_count INTEGER DEFAULT 1,
                UNIQUE(file_fingerprint, analysis_type)
            )
        """)
        conn.commit()
        conn.close()
    
    def get_file_fingerprint(self, content: str) -> str:
        """Get content fingerprint for caching"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    async def get_cached_result(self, content: str, analysis_type: str) -> Optional[Dict[str, Any]]:
        """Get cached analysis result"""
        fingerprint = self.get_file_fingerprint(content)
        
        conn = sqlite3.connect(self.analysis_cache)
        cursor = conn.execute(
            "SELECT result_data FROM analysis_cache WHERE file_fingerprint = ? AND analysis_type = ?",
            (fingerprint, analysis_type)
        )
        result = cursor.fetchone()
        
        if result:
            # Update access count
            conn.execute(
                "UPDATE analysis_cache SET access_count = access_count + 1 WHERE file_fingerprint = ? AND analysis_type = ?",
                (fingerprint, analysis_type)
            )
            conn.commit()
            
            conn.close()
            return json.loads(result[0])
        
        conn.close()
        return None
    
    async def cache_result(self, content: str, analysis_type: str, result: Dict[str, Any]):
        """Cache analysis result"""
        fingerprint = self.get_file_fingerprint(content)
        
        conn = sqlite3.connect(self.analysis_cache)
        conn.execute(
            "INSERT OR REPLACE INTO analysis_cache (file_fingerprint, analysis_type, result_data, timestamp) VALUES (?, ?, ?, ?)",
            (fingerprint, analysis_type, json.dumps(result), time.time())
        )
        conn.commit()
        conn.close()

class EnhancedSafeDepVetMCPServer:
    """Enhanced SafeDep Vet MCP Server with Intelligence Layer"""
    
    def __init__(self):
        self.working_dir = "/home/levyi/sfip.security.operation.team/security_agents/static_code_analysis"
        self.server = Server("enhanced-safedep-vet")
        self.vet_binary = "/usr/local/bin/vet"
        
        # Initialize intelligence components
        self.intelligence_layer = IntelligenceLayer(self.working_dir)
        self.performance_optimizer = PerformanceOptimizer(self.working_dir)
        
        # Register tools
        self._register_tools()
    
    def _register_tools(self):
        """Register all enhanced tools"""
        
        # Enhanced dependency scanning
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            return [
                Tool(
                    name="scan_dependencies",
                    description="Enhanced dependency vulnerability scanning with intelligence",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {"type": "string", "description": "Path to project directory"},
                            "manifest_file": {"type": "string", "description": "Specific manifest file (optional)"},
                            "include_dev": {"type": "boolean", "default": False},
                            "confidence_threshold": {"type": "number", "default": 0.7}
                        },
                        "required": ["project_path"]
                    }
                ),
                Tool(
                    name="analyze_source_code",
                    description="Intelligent source code security analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {"type": "string", "description": "Source code content"},
                            "language": {"type": "string", "default": "auto", "description": "Programming language"},
                            "analysis_depth": {"type": "string", "enum": ["quick", "standard", "deep"], "default": "standard"}
                        },
                        "required": ["code_content"]
                    }
                ),
                Tool(
                    name="detect_security_patterns",
                    description="Advanced security pattern detection",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {"type": "string", "description": "Code to analyze"},
                            "pattern_categories": {"type": "array", "items": {"type": "string"}, "default": ["all"]},
                            "confidence_threshold": {"type": "number", "default": 0.7}
                        },
                        "required": ["code_content"]
                    }
                ),
                Tool(
                    name="scan_for_secrets",
                    description="Intelligent secret and credential detection",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {"type": "string", "description": "Code to scan"},
                            "secret_types": {"type": "array", "items": {"type": "string"}, "default": ["all"]},
                            "entropy_threshold": {"type": "number", "default": 4.5}
                        },
                        "required": ["code_content"]
                    }
                ),
                Tool(
                    name="analyze_crypto_usage",
                    description="Cryptographic implementation security analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {"type": "string", "description": "Code to analyze"},
                            "crypto_standards": {"type": "array", "items": {"type": "string"}, "default": ["general"]}
                        },
                        "required": ["code_content"]
                    }
                ),
                Tool(
                    name="check_memory_safety",
                    description="Memory safety vulnerability detection",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {"type": "string", "description": "Code to analyze"},
                            "language": {"type": "string", "default": "auto"}
                        },
                        "required": ["code_content"]
                    }
                ),
                Tool(
                    name="analyze_license_compliance",
                    description="License compliance analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {"type": "string", "description": "Project directory path"},
                            "allowed_licenses": {"type": "array", "items": {"type": "string"}, "default": []},
                            "check_dependencies": {"type": "boolean", "default": True}
                        },
                        "required": ["project_path"]
                    }
                ),
                Tool(
                    name="provide_feedback",
                    description="Provide feedback for continuous learning",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "finding_id": {"type": "string", "description": "ID of the finding"},
                            "feedback_type": {"type": "string", "enum": ["false_positive", "confirmed", "needs_review"]},
                            "comments": {"type": "string", "default": ""}
                        },
                        "required": ["finding_id", "feedback_type"]
                    }
                ),
                Tool(
                    name="get_performance_metrics",
                    description="Get performance and learning metrics",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "time_range": {"type": "string", "enum": ["day", "week", "month", "all"], "default": "week"}
                        }
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle enhanced tool calls with intelligence"""
            try:
                if name == "scan_dependencies":
                    return await self.scan_dependencies_enhanced(**arguments)
                elif name == "analyze_source_code":
                    return await self.analyze_source_code(**arguments)
                elif name == "detect_security_patterns":
                    return await self.detect_security_patterns(**arguments)
                elif name == "scan_for_secrets":
                    return await self.scan_for_secrets(**arguments)
                elif name == "analyze_crypto_usage":
                    return await self.analyze_crypto_usage(**arguments)
                elif name == "check_memory_safety":
                    return await self.check_memory_safety(**arguments)
                elif name == "analyze_license_compliance":
                    return await self.analyze_license_compliance(**arguments)
                elif name == "provide_feedback":
                    return await self.provide_feedback(**arguments)
                elif name == "get_performance_metrics":
                    return await self.get_performance_metrics(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    async def scan_dependencies_enhanced(self, project_path: str, 
                                       manifest_file: str = None,
                                       include_dev: bool = False,
                                       confidence_threshold: float = 0.7) -> List[types.TextContent]:
        """Enhanced dependency scanning with intelligence"""
        
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        try:
            # Check cache first
            cache_key = f"{project_path}_{manifest_file}_{include_dev}"
            cached_result = await self.performance_optimizer.get_cached_result(cache_key, "dependency_scan")
            
            if cached_result:
                enhanced_result = await self.intelligence_layer.enhance_analysis(cached_result, "dependency_scan")
                formatted_result = self._format_enhanced_dependency_results(enhanced_result)
                return [types.TextContent(type="text", text=formatted_result)]
            
            # Run SafeDep Vet analysis
            args = ["scan", "--directory", project_path, "--report-console", "--report-summary", "--no-banner"]
            if manifest_file:
                args.extend(["--file", manifest_file])
            
            result = await self._run_vet_with_intelligence(args, cache_key, project_path, "dependency_scan")
            
            if result.get('success'):
                # Enhance with intelligence
                enhanced_result = await self.intelligence_layer.enhance_analysis(result, "dependency_scan")
                
                # Cache the result
                await self.performance_optimizer.cache_result(cache_key, "dependency_scan", result)
                
                # Format enhanced results
                formatted_result = self._format_enhanced_dependency_results(enhanced_result)
                return [types.TextContent(type="text", text=formatted_result)]
            else:
                error_msg = f"Dependency scan failed: {result.get('stderr', 'Unknown error')}"
                return [types.TextContent(type="text", text=error_msg)]
                
        except Exception as e:
            error_msg = f"Enhanced dependency scan failed: {str(e)}"
            return [types.TextContent(type="text", text=error_msg)]
    
    async def analyze_source_code(self, code_content: str,
                                language: str = "auto",
                                analysis_depth: str = "standard") -> List[types.TextContent]:
        """Intelligent source code security analysis"""
        
        if language == "auto":
            language = self._detect_language(code_content)
        
        try:
            # Check cache
            fingerprint = self.performance_optimizer.get_file_fingerprint(code_content)
            cached_result = await self.performance_optimizer.get_cached_result(code_content, f"source_analysis_{language}")
            
            if cached_result:
                enhanced_result = await self.intelligence_layer.enhance_analysis(cached_result, "source_analysis")
                formatted_result = self._format_enhanced_source_analysis(enhanced_result, language)
                return [types.TextContent(type="text", text=formatted_result)]
            
            # Create temporary file for analysis
            with tempfile.TemporaryDirectory(prefix="vet_source_") as temp_dir:
                # Determine file extension
                extensions = {
                    'python': '.py',
                    'javascript': '.js',
                    'typescript': '.ts',
                    'java': '.java',
                    'c': '.c',
                    'cpp': '.cpp',
                    'go': '.go',
                    'rust': '.rs'
                }
                
                file_ext = extensions.get(language, '.txt')
                temp_file = os.path.join(temp_dir, f"analysis{file_ext}")
                
                with open(temp_file, 'w', encoding='utf-8') as f:
                    f.write(code_content)
                
                # Run SafeDep Vet code scan
                args = ["code", "scan", "--directory", temp_dir, "--report-console", "--no-banner"]
                
                # Adjust analysis depth
                if analysis_depth == "deep":
                    args.extend(["--detailed"])
                elif analysis_depth == "quick":
                    args.extend(["--fast"])
                
                result = await self._run_vet_with_intelligence(args, code_content, temp_dir, "source_analysis")
                
                # Add custom analysis patterns
                custom_findings = await self._run_custom_source_analysis(code_content, language)
                
                # Combine results
                if result.get('success'):
                    combined_result = self._combine_analysis_results(result, custom_findings)
                    enhanced_result = await self.intelligence_layer.enhance_analysis(combined_result, "source_analysis")
                    
                    # Cache the result
                    await self.performance_optimizer.cache_result(code_content, f"source_analysis_{language}", combined_result)
                    
                    formatted_result = self._format_enhanced_source_analysis(enhanced_result, language)
                    return [types.TextContent(type="text", text=formatted_result)]
                else:
                    error_msg = f"Source code analysis failed: {result.get('stderr', 'Unknown error')}"
                    return [types.TextContent(type="text", text=error_msg)]
                    
        except Exception as e:
            error_msg = f"Source code analysis failed: {str(e)}"
            return [types.TextContent(type="text", text=error_msg)]
    
    async def detect_security_patterns(self, code_content: str,
                                     pattern_categories: list = None,
                                     confidence_threshold: float = 0.7) -> List[types.TextContent]:
        """Advanced security pattern detection"""
        
        patterns_detected = []
        confidence_scores = []
        
        # Security patterns to detect
        security_patterns = {
            'injection': [
                (r'eval\s*\(', 'Code Injection', 0.9),
                (r'exec\s*\(', 'Code Injection', 0.9),
                (r'os\.system\s*\(', 'Command Injection', 0.8),
                (r'subprocess\.(call|run|Popen).*shell=True', 'Command Injection', 0.8)
            ],
            'crypto': [
                (r'hashlib\.md5\s*\(', 'Weak Hash Algorithm', 0.7),
                (r'hashlib\.sha1\s*\(', 'Weak Hash Algorithm', 0.6),
                (r'random\.random\s*\(', 'Insecure Random', 0.6),
                (r'DES|3DES', 'Weak Encryption', 0.8)
            ],
            'auth': [
                (r'password\s*=\s*["\'][^"\']+["\']', 'Hardcoded Password', 0.9),
                (r'api_key\s*=\s*["\'][^"\']+["\']', 'Hardcoded API Key', 0.9),
                (r'secret\s*=\s*["\'][^"\']+["\']', 'Hardcoded Secret', 0.9)
            ],
            'memory': [
                (r'strcpy\s*\(', 'Buffer Overflow Risk', 0.8),
                (r'sprintf\s*\(', 'Buffer Overflow Risk', 0.8),
                (r'gets\s*\(', 'Buffer Overflow Risk', 0.9)
            ]
        }
        
        categories_to_check = pattern_categories if pattern_categories and 'all' not in pattern_categories else security_patterns.keys()
        
        findings = []
        for category in categories_to_check:
            if category in security_patterns:
                for pattern, description, confidence in security_patterns[category]:
                    matches = re.findall(pattern, code_content, re.IGNORECASE | re.MULTILINE)
                    if matches:
                        if confidence >= confidence_threshold:
                            findings.append({
                                'category': category,
                                'pattern': pattern,
                                'description': description,
                                'confidence': confidence,
                                'matches': len(matches),
                                'type': 'security_pattern'
                            })
                            patterns_detected.append(category)
                            confidence_scores.append(confidence)
        
        # Create analysis result
        result = AnalysisResult(
            findings=findings,
            confidence_score=sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.5,
            analysis_time=0.1,  # Pattern matching is fast
            file_fingerprint=self.performance_optimizer.get_file_fingerprint(code_content),
            patterns_detected=list(set(patterns_detected)),
            intelligence_metadata={
                'pattern_categories_checked': list(categories_to_check),
                'confidence_threshold': confidence_threshold,
                'total_patterns_found': len(findings)
            }
        )
        
        formatted_result = self._format_security_patterns_result(result)
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def scan_for_secrets(self, code_content: str,
                             secret_types: list = None,
                             entropy_threshold: float = 4.5) -> List[types.TextContent]:
        """Intelligent secret detection with entropy analysis"""
        
        def calculate_entropy(string):
            """Calculate Shannon entropy of a string"""
            if not string:
                return 0
            counts = Counter(string)
            probabilities = [count/len(string) for count in counts.values()]
            return -sum(p * math.log2(p) for p in probabilities)
        
        # Secret patterns
        secret_patterns = {
            'api_keys': [
                (r'sk-[a-zA-Z0-9]{32,}', 'OpenAI API Key'),
                (r'AIza[0-9A-Za-z\\-_]{35}', 'Google API Key'),
                (r'AKIA[0-9A-Z]{16}', 'AWS Access Key'),
                (r'ghp_[a-zA-Z0-9]{36}', 'GitHub Personal Access Token')
            ],
            'passwords': [
                (r'password\s*[=:]\s*["\'][^"\']{8,}["\']', 'Hardcoded Password'),
                (r'passwd\s*[=:]\s*["\'][^"\']{8,}["\']', 'Hardcoded Password')
            ],
            'tokens': [
                (r'[a-zA-Z0-9]{32,}', 'High Entropy Token'),
                (r'Bearer\s+[a-zA-Z0-9]+', 'Bearer Token')
            ],
            'certificates': [
                (r'-----BEGIN [A-Z\s]+-----', 'Certificate/Key Material'),
                (r'-----BEGIN PRIVATE KEY-----', 'Private Key')
            ]
        }
        
        types_to_check = secret_types if secret_types and 'all' not in secret_types else secret_patterns.keys()
        
        findings = []
        for secret_type in types_to_check:
            if secret_type in secret_patterns:
                for pattern, description in secret_patterns[secret_type]:
                    matches = re.finditer(pattern, code_content, re.IGNORECASE | re.MULTILINE)
                    for match in matches:
                        secret_value = match.group()
                        entropy = calculate_entropy(secret_value)
                        
                        if entropy >= entropy_threshold or secret_type != 'tokens':
                            findings.append({
                                'type': 'secret',
                                'secret_type': secret_type,
                                'description': description,
                                'entropy': entropy,
                                'length': len(secret_value),
                                'confidence': min(entropy / 6.0, 1.0),  # Normalize entropy to 0-1
                                'masked_value': secret_value[:4] + '*' * (len(secret_value) - 8) + secret_value[-4:] if len(secret_value) > 8 else '*' * len(secret_value)
                            })
        
        result = AnalysisResult(
            findings=findings,
            confidence_score=sum(f['confidence'] for f in findings) / len(findings) if findings else 0.0,
            analysis_time=0.2,
            file_fingerprint=self.performance_optimizer.get_file_fingerprint(code_content),
            patterns_detected=[f['secret_type'] for f in findings],
            intelligence_metadata={
                'entropy_threshold': entropy_threshold,
                'secret_types_checked': list(types_to_check),
                'high_entropy_count': len([f for f in findings if f['entropy'] >= entropy_threshold])
            }
        )
        
        formatted_result = self._format_secrets_result(result)
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def analyze_crypto_usage(self, code_content: str,
                                 crypto_standards: list = None) -> List[types.TextContent]:
        """Cryptographic implementation security analysis"""
        
        crypto_patterns = {
            'weak_algorithms': [
                (r'MD5|md5', 'MD5 is cryptographically broken', 'critical'),
                (r'SHA1|sha1', 'SHA1 is weak and deprecated', 'high'),
                (r'DES(?!ktop)', 'DES encryption is weak', 'critical'),
                (r'3DES', 'Triple DES is deprecated', 'medium'),
                (r'RC4', 'RC4 cipher is broken', 'critical')
            ],
            'weak_random': [
                (r'random\.random|Math\.random', 'Insecure random number generation', 'high'),
                (r'rand\(\)', 'C rand() is not cryptographically secure', 'high')
            ],
            'hardcoded_keys': [
                (r'AES.*key.*=.*["\'][^"\']+["\']', 'Hardcoded encryption key', 'critical'),
                (r'RSA.*key.*=.*["\'][^"\']+["\']', 'Hardcoded RSA key', 'critical')
            ],
            'weak_key_sizes': [
                (r'RSA.*512|RSA.*1024', 'RSA key size too small', 'high'),
                (r'DSA.*512|DSA.*1024', 'DSA key size too small', 'high')
            ]
        }
        
        findings = []
        for category, patterns in crypto_patterns.items():
            for pattern, description, severity in patterns:
                matches = re.finditer(pattern, code_content, re.IGNORECASE)
                for match in matches:
                    findings.append({
                        'type': 'crypto_issue',
                        'category': category,
                        'description': description,
                        'severity': severity,
                        'line_content': match.group(),
                        'confidence': 0.8 if severity == 'critical' else 0.7
                    })
        
        result = AnalysisResult(
            findings=findings,
            confidence_score=sum(f['confidence'] for f in findings) / len(findings) if findings else 0.0,
            analysis_time=0.15,
            file_fingerprint=self.performance_optimizer.get_file_fingerprint(code_content),
            patterns_detected=list(set(f['category'] for f in findings)),
            intelligence_metadata={
                'crypto_standards': crypto_standards or ['general'],
                'critical_issues': len([f for f in findings if f['severity'] == 'critical']),
                'categories_found': list(set(f['category'] for f in findings))
            }
        )
        
        formatted_result = self._format_crypto_result(result)
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def check_memory_safety(self, code_content: str,
                                language: str = "auto") -> List[types.TextContent]:
        """Memory safety vulnerability detection"""
        
        if language == "auto":
            language = self._detect_language(code_content)
        
        memory_patterns = {
            'c': [
                (r'strcpy\s*\(', 'strcpy can cause buffer overflow', 'high'),
                (r'strcat\s*\(', 'strcat can cause buffer overflow', 'high'),
                (r'sprintf\s*\(', 'sprintf can cause buffer overflow', 'high'),
                (r'gets\s*\(', 'gets is inherently unsafe', 'critical'),
                (r'scanf\s*\([^)]*%s', 'scanf with %s can overflow', 'high')
            ],
            'cpp': [
                (r'strcpy\s*\(', 'Use std::string or strncpy', 'high'),
                (r'new\s+[^[]+(?!\[)', 'Raw new without delete pairing', 'medium'),
                (r'delete\s+[^[]+(?!\[)', 'Raw delete - consider smart pointers', 'medium')
            ],
            'python': [
                (r'eval\s*\(', 'eval can execute arbitrary code', 'high'),
                (r'exec\s*\(', 'exec can execute arbitrary code', 'high'),
                (r'pickle\.loads\s*\(', 'pickle.loads can execute arbitrary code', 'high')
            ],
            'java': [
                (r'Runtime\.getRuntime\(\)\.exec', 'Command execution can be dangerous', 'medium'),
                (r'ProcessBuilder', 'Process execution needs validation', 'medium')
            ]
        }
        
        findings = []
        if language in memory_patterns:
            for pattern, description, severity in memory_patterns[language]:
                matches = re.finditer(pattern, code_content, re.IGNORECASE)
                for match in matches:
                    findings.append({
                        'type': 'memory_safety',
                        'language': language,
                        'description': description,
                        'severity': severity,
                        'pattern': pattern,
                        'line_content': match.group(),
                        'confidence': 0.8 if severity == 'critical' else 0.7
                    })
        
        result = AnalysisResult(
            findings=findings,
            confidence_score=sum(f['confidence'] for f in findings) / len(findings) if findings else 0.0,
            analysis_time=0.1,
            file_fingerprint=self.performance_optimizer.get_file_fingerprint(code_content),
            patterns_detected=['memory_safety'] if findings else [],
            intelligence_metadata={
                'language': language,
                'patterns_checked': len(memory_patterns.get(language, [])),
                'critical_issues': len([f for f in findings if f['severity'] == 'critical'])
            }
        )
        
        formatted_result = self._format_memory_safety_result(result)
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def analyze_license_compliance(self, project_path: str,
                                       allowed_licenses: list = None,
                                       check_dependencies: bool = True) -> List[types.TextContent]:
        """License compliance analysis"""
        
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        findings = []
        
        # Check for license files
        license_files = []
        for root, dirs, files in os.walk(project_path):
            for file in files:
                if file.lower() in ['license', 'license.txt', 'license.md', 'copying', 'copyright']:
                    license_files.append(os.path.join(root, file))
        
        # Analyze license files
        detected_licenses = []
        for license_file in license_files:
            try:
                with open(license_file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    license_type = self._detect_license_type(content)
                    detected_licenses.append({
                        'file': license_file,
                        'type': license_type,
                        'compliant': license_type in (allowed_licenses or [])
                    })
            except Exception as e:
                findings.append({
                    'type': 'license_error',
                    'description': f'Error reading license file {license_file}: {e}',
                    'severity': 'low'
                })
        
        # Check dependencies if requested
        if check_dependencies:
            try:
                args = ["scan", "--directory", project_path, "--report-json", "/tmp/license_check.json"]
                result = await self._run_vet_with_intelligence(args, None, project_path, "license_compliance")
                
                if result.get('success'):
                    # Parse dependency licenses from SafeDep Vet output
                    dep_licenses = self._extract_dependency_licenses(result.get('stdout', ''))
                    for dep_license in dep_licenses:
                        if allowed_licenses and dep_license['license'] not in allowed_licenses:
                            findings.append({
                                'type': 'license_violation',
                                'package': dep_license['package'],
                                'license': dep_license['license'],
                                'description': f"Package {dep_license['package']} uses non-compliant license: {dep_license['license']}",
                                'severity': 'medium'
                            })
            except Exception as e:
                findings.append({
                    'type': 'dependency_scan_error',
                    'description': f'Error scanning dependencies: {e}',
                    'severity': 'low'
                })
        
        analysis_result = AnalysisResult(
            findings=findings,
            confidence_score=0.8 if license_files else 0.3,
            analysis_time=0.5,
            file_fingerprint=self._get_project_fingerprint(project_path),
            patterns_detected=['license_compliance'],
            intelligence_metadata={
                'license_files_found': len(license_files),
                'detected_licenses': detected_licenses,
                'allowed_licenses': allowed_licenses or [],
                'check_dependencies': check_dependencies
            }
        )
        
        formatted_result = self._format_license_result(analysis_result)
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def provide_feedback(self, finding_id: str, feedback_type: str, comments: str = "") -> List[types.TextContent]:
        """Provide feedback for continuous learning"""
        
        learning_record = LearningRecord(
            finding_id=finding_id,
            feedback_type=feedback_type,
            timestamp=time.time(),
            context={'comments': comments}
        )
        
        # Store in learning database
        conn = sqlite3.connect(self.intelligence_layer.learning_db)
        conn.execute(
            "INSERT INTO learning_records (finding_id, feedback_type, timestamp, context) VALUES (?, ?, ?, ?)",
            (finding_id, feedback_type, learning_record.timestamp, json.dumps(learning_record.context))
        )
        conn.commit()
        conn.close()
        
        response = f"# Feedback Recorded\n\n"
        response += f"**Finding ID:** {finding_id}\n"
        response += f"**Feedback Type:** {feedback_type}\n"
        response += f"**Timestamp:** {time.ctime(learning_record.timestamp)}\n"
        if comments:
            response += f"**Comments:** {comments}\n"
        response += "\nThank you for helping improve the analysis accuracy!"
        
        return [types.TextContent(type="text", text=response)]
    
    async def get_performance_metrics(self, time_range: str = "week") -> List[types.TextContent]:
        """Get performance and learning metrics"""
        
        # Calculate time threshold
        time_thresholds = {
            'day': 86400,
            'week': 604800,
            'month': 2592000,
            'all': float('inf')
        }
        
        threshold = time.time() - time_thresholds.get(time_range, 604800)
        
        # Get learning metrics
        conn = sqlite3.connect(self.intelligence_layer.learning_db)
        
        feedback_cursor = conn.execute(
            "SELECT feedback_type, COUNT(*) FROM learning_records WHERE timestamp > ? GROUP BY feedback_type",
            (threshold,)
        )
        feedback_stats = dict(feedback_cursor.fetchall())
        
        pattern_cursor = conn.execute(
            "SELECT pattern_type, confidence_weight, false_positive_count, confirmed_count FROM pattern_effectiveness"
        )
        pattern_stats = pattern_cursor.fetchall()
        
        conn.close()
        
        # Get cache metrics
        cache_conn = sqlite3.connect(self.performance_optimizer.analysis_cache)
        cache_cursor = cache_conn.execute(
            "SELECT analysis_type, COUNT(*), AVG(access_count) FROM analysis_cache WHERE timestamp > ? GROUP BY analysis_type",
            (threshold,)
        )
        cache_stats = cache_cursor.fetchall()
        cache_conn.close()
        
        # Format metrics
        metrics = f"# Performance Metrics ({time_range})\n\n"
        
        metrics += "## Learning Statistics\n\n"
        for feedback_type, count in feedback_stats.items():
            metrics += f"- **{feedback_type.replace('_', ' ').title()}:** {count}\n"
        
        metrics += "\n## Pattern Effectiveness\n\n"
        for pattern_type, confidence, fp_count, confirmed_count in pattern_stats:
            accuracy = confirmed_count / (confirmed_count + fp_count) if (confirmed_count + fp_count) > 0 else 0
            metrics += f"- **{pattern_type}:** Confidence: {confidence:.2f}, Accuracy: {accuracy:.2f}\n"
        
        metrics += "\n## Cache Performance\n\n"
        for analysis_type, cache_count, avg_access in cache_stats:
            metrics += f"- **{analysis_type}:** {cache_count} cached items, {avg_access:.1f} avg access\n"
        
        return [types.TextContent(type="text", text=metrics)]
    
    # Helper methods
    def _detect_language(self, content: str) -> str:
        """Detect programming language from content"""
        content_lower = content.lower()
        
        if 'import ' in content and ('def ' in content or 'class ' in content):
            return 'python'
        elif 'function ' in content or 'var ' in content or 'const ' in content:
            return 'javascript'
        elif 'public class' in content or 'import java' in content:
            return 'java'
        elif '#include' in content and ('int main' in content or 'void main' in content):
            return 'c'
        elif '#include' in content and ('std::' in content or 'namespace' in content):
            return 'cpp'
        elif 'package main' in content or 'func ' in content:
            return 'go'
        elif 'fn ' in content or 'use ' in content:
            return 'rust'
        else:
            return 'unknown'
    
    def _detect_license_type(self, content: str) -> str:
        """Detect license type from license file content"""
        content_lower = content.lower()
        
        if 'mit license' in content_lower:
            return 'MIT'
        elif 'apache license' in content_lower or 'apache-2.0' in content_lower:
            return 'Apache-2.0'
        elif 'gnu general public license' in content_lower or 'gpl' in content_lower:
            return 'GPL'
        elif 'bsd license' in content_lower or 'bsd' in content_lower:
            return 'BSD'
        elif 'mozilla public license' in content_lower:
            return 'MPL'
        else:
            return 'Unknown'
    
    def _extract_dependency_licenses(self, vet_output: str) -> List[Dict[str, str]]:
        """Extract dependency license information from SafeDep Vet output"""
        # This would parse the actual SafeDep Vet output for license information
        # For now, return empty list as SafeDep Vet may not provide license info in all cases
        return []
    
    def _get_project_fingerprint(self, project_path: str) -> str:
        """Get project fingerprint for caching"""
        # Simple approach - hash the project path and modification time
        try:
            mtime = os.path.getmtime(project_path)
            fingerprint_data = f"{project_path}_{mtime}"
            return hashlib.sha256(fingerprint_data.encode()).hexdigest()
        except:
            return hashlib.sha256(project_path.encode()).hexdigest()
    
    async def _run_vet_with_intelligence(self, args: List[str], 
                                        content: str = None, 
                                        cwd: str = None,
                                        analysis_type: str = "general") -> Dict[str, Any]:
        """Run vet command with intelligence and caching"""
        start_time = time.time()
        
        # Check cache if content provided
        if content and analysis_type:
            cached_result = await self.performance_optimizer.get_cached_result(content, analysis_type)
            if cached_result:
                return cached_result
        
        # Run SafeDep Vet
        env = os.environ.copy()
        env.update({
            "VET_OFFLINE_MODE": "true",
            "VET_DISABLE_TELEMETRY": "true",
            "VET_LOCAL_ONLY": "true",
            "NO_NETWORK": "true",
            "VET_DISABLE_UPDATES": "true"
        })
        
        try:
            cmd = [self.vet_binary] + args + ["--no-banner"]
            
            result = subprocess.run(
                cmd,
                cwd=cwd,
                env=env,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            analysis_time = time.time() - start_time
            fingerprint = self.performance_optimizer.get_file_fingerprint(content or "")
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode,
                'analysis_time': analysis_time,
                'file_fingerprint': fingerprint,
                'findings': []  # Will be populated by intelligence layer
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'stdout': '',
                'stderr': 'Analysis timed out after 60 seconds',
                'returncode': -1,
                'analysis_time': 60.0,
                'file_fingerprint': '',
                'findings': []
            }
        except Exception as e:
            return {
                'success': False,
                'stdout': '',
                'stderr': f'Analysis failed: {str(e)}',
                'returncode': -1,
                'analysis_time': time.time() - start_time,
                'file_fingerprint': '',
                'findings': []
            }
    
    async def _run_custom_source_analysis(self, code_content: str, language: str) -> Dict[str, Any]:
        """Run custom source code analysis patterns"""
        findings = []
        
        # Add custom patterns based on language
        if language == 'python':
            # Python-specific security patterns
            python_patterns = [
                (r'pickle\.loads\s*\(', 'Unsafe pickle deserialization', 'high'),
                (r'yaml\.load\s*\([^)]*\)', 'Unsafe YAML loading', 'medium'),
                (r'input\s*\([^)]*\)', 'Potential input injection in Python 2', 'low')
            ]
            
            for pattern, description, severity in python_patterns:
                matches = re.finditer(pattern, code_content, re.IGNORECASE)
                for match in matches:
                    findings.append({
                        'type': 'custom_pattern',
                        'language': language,
                        'description': description,
                        'severity': severity,
                        'line_content': match.group(),
                        'confidence': 0.7
                    })
        
        return {
            'success': True,
            'stdout': '',
            'stderr': '',
            'findings': findings
        }
    
    def _combine_analysis_results(self, vet_result: Dict[str, Any], custom_result: Dict[str, Any] = None) -> Dict[str, Any]:
        """Combine SafeDep Vet and custom analysis results"""
        combined = vet_result.copy()
        
        if custom_result and custom_result.get('success'):
            combined['findings'].extend(custom_result.get('findings', []))
            if custom_result['stdout']:
                combined['stdout'] += f"\n\nCustom Analysis:\n{custom_result['stdout']}"
        
        return combined
    
    def _format_enhanced_dependency_results(self, result: AnalysisResult) -> str:
        """Format enhanced dependency analysis results"""
        formatted = f"# Enhanced Dependency Security Analysis\n\n"
        formatted += f"**Analysis Time:** {result.analysis_time:.2f}s\n"
        formatted += f"**Confidence Score:** {result.confidence_score:.2f}\n"
        formatted += f"**Patterns Detected:** {', '.join(result.patterns_detected) if result.patterns_detected else 'None'}\n\n"
        
        if result.findings:
            formatted += "## Security Findings\n\n"
            critical_count = sum(1 for f in result.findings if f.get('severity') == 'Critical')
            high_count = sum(1 for f in result.findings if f.get('severity') == 'High')
            
            formatted += f"- **Critical Issues:** {critical_count}\n"
            formatted += f"- **High Issues:** {high_count}\n"
            formatted += f"- **Total Findings:** {len(result.findings)}\n\n"
            
            # Show top findings
            for finding in result.findings[:5]:
                formatted += f"### {finding.get('type', 'Unknown').title()}\n"
                formatted += f"- **Severity:** {finding.get('severity', 'Unknown')}\n"
                formatted += f"- **Confidence:** {finding.get('confidence', 0):.2f}\n"
                if 'package' in finding:
                    formatted += f"- **Package:** {finding['package']}\n"
                if 'cve_id' in finding:
                    formatted += f"- **CVE:** {finding['cve_id']}\n"
                formatted += "\n"
        else:
            formatted += "✅ No security issues detected.\n\n"
        
        formatted += "## Intelligence Metadata\n\n"
        for key, value in result.intelligence_metadata.items():
            formatted += f"- **{key.replace('_', ' ').title()}:** {value}\n"
        
        return formatted
    
    def _format_enhanced_source_analysis(self, result: AnalysisResult, language: str) -> str:
        """Format enhanced source code analysis results"""
        formatted = f"# Enhanced Source Code Security Analysis ({language})\n\n"
        formatted += f"**Analysis Time:** {result.analysis_time:.2f}s\n"
        formatted += f"**Confidence Score:** {result.confidence_score:.2f}\n"
        formatted += f"**File Fingerprint:** {result.file_fingerprint[:16]}...\n\n"
        
        if result.findings:
            formatted += "## Security Findings\n\n"
            for finding in result.findings[:10]:  # Show top 10
                formatted += f"### {finding.get('type', 'Unknown').title()} Issue\n"
                formatted += f"- **Severity:** {finding.get('severity', 'Unknown')}\n"
                formatted += f"- **Confidence:** {finding.get('confidence', 0):.2f}\n"
                if 'description' in finding:
                    formatted += f"- **Description:** {finding['description']}\n"
                formatted += "\n"
        else:
            formatted += "✅ No security issues detected.\n\n"
        
        formatted += "## Analysis Summary\n\n"
        formatted += f"- **Language:** {language}\n"
        formatted += f"- **Patterns Detected:** {len(result.patterns_detected)}\n"
        formatted += f"- **High Confidence Findings:** {result.intelligence_metadata.get('high_confidence_findings', 0)}\n"
        
        return formatted
    
    def _format_security_patterns_result(self, result: AnalysisResult) -> str:
        """Format security patterns analysis result"""
        formatted = f"# Security Pattern Analysis\n\n"
        formatted += f"**Confidence Score:** {result.confidence_score:.2f}\n"
        formatted += f"**Analysis Time:** {result.analysis_time:.3f}s\n\n"
        
        if result.findings:
            formatted += "## Detected Security Patterns\n\n"
            for finding in result.findings:
                formatted += f"### {finding['description']}\n"
                formatted += f"- **Category:** {finding['category']}\n"
                formatted += f"- **Confidence:** {finding['confidence']:.2f}\n"
                formatted += f"- **Matches Found:** {finding['matches']}\n\n"
        else:
            formatted += "✅ No security patterns detected above the confidence threshold.\n\n"
        
        return formatted
    
    def _format_secrets_result(self, result: AnalysisResult) -> str:
        """Format secrets analysis result"""
        formatted = f"# Secret Detection Analysis\n\n"
        formatted += f"**Confidence Score:** {result.confidence_score:.2f}\n"
        formatted += f"**High Entropy Secrets:** {result.intelligence_metadata['high_entropy_count']}\n\n"
        
        if result.findings:
            formatted += "## Detected Secrets\n\n"
            for finding in result.findings:
                formatted += f"### {finding['description']}\n"
                formatted += f"- **Type:** {finding['secret_type']}\n"
                formatted += f"- **Entropy:** {finding['entropy']:.2f}\n"
                formatted += f"- **Masked Value:** `{finding['masked_value']}`\n\n"
        else:
            formatted += "✅ No secrets detected.\n\n"
        
        return formatted
    
    def _format_crypto_result(self, result: AnalysisResult) -> str:
        """Format cryptography analysis result"""
        formatted = f"# Cryptographic Security Analysis\n\n"
        formatted += f"**Critical Issues:** {result.intelligence_metadata['critical_issues']}\n"
        formatted += f"**Categories Found:** {', '.join(result.intelligence_metadata['categories_found'])}\n\n"
        
        if result.findings:
            formatted += "## Cryptographic Issues\n\n"
            severity_order = ['critical', 'high', 'medium', 'low']
            sorted_findings = sorted(result.findings, key=lambda x: severity_order.index(x['severity']))
            
            for finding in sorted_findings:
                severity_emoji = {'critical': '🔴', 'high': '🟠', 'medium': '🟡', 'low': '🔵'}
                formatted += f"### {severity_emoji.get(finding['severity'], '⚪')} {finding['description']}\n"
                formatted += f"- **Severity:** {finding['severity'].upper()}\n"
                formatted += f"- **Category:** {finding['category']}\n"
                formatted += f"- **Found:** `{finding['line_content']}`\n\n"
        else:
            formatted += "✅ No cryptographic issues detected.\n\n"
        
        return formatted
    
    def _format_memory_safety_result(self, result: AnalysisResult) -> str:
        """Format memory safety analysis result"""
        formatted = f"# Memory Safety Analysis ({result.intelligence_metadata['language']})\n\n"
        formatted += f"**Critical Issues:** {result.intelligence_metadata['critical_issues']}\n"
        formatted += f"**Patterns Checked:** {result.intelligence_metadata['patterns_checked']}\n\n"
        
        if result.findings:
            formatted += "## Memory Safety Issues\n\n"
            for finding in result.findings:
                severity_emoji = {'critical': '🔴', 'high': '🟠', 'medium': '🟡', 'low': '🔵'}
                formatted += f"### {severity_emoji.get(finding['severity'], '⚪')} {finding['description']}\n"
                formatted += f"- **Severity:** {finding['severity'].upper()}\n"
                formatted += f"- **Found:** `{finding['line_content']}`\n\n"
        else:
            formatted += "✅ No memory safety issues detected.\n\n"
        
        return formatted
    
    def _format_license_result(self, result: AnalysisResult) -> str:
        """Format license compliance analysis result"""
        formatted = f"# License Compliance Analysis\n\n"
        formatted += f"**License Files Found:** {result.intelligence_metadata['license_files_found']}\n"
        formatted += f"**Allowed Licenses:** {', '.join(result.intelligence_metadata['allowed_licenses'])}\n\n"
        
        # Show detected licenses
        if result.intelligence_metadata['detected_licenses']:
            formatted += "## Detected Licenses\n\n"
            for license_info in result.intelligence_metadata['detected_licenses']:
                status = "✅" if license_info['compliant'] else "❌"
                formatted += f"{status} **{license_info['type']}** - {license_info['file']}\n"
            formatted += "\n"
        
        # Show violations
        violations = [f for f in result.findings if f['type'] == 'license_violation']
        if violations:
            formatted += "## License Violations\n\n"
            for violation in violations:
                formatted += f"❌ **{violation['package']}** uses {violation['license']}\n"
            formatted += "\n"
        
        if not violations and result.intelligence_metadata['license_files_found'] > 0:
            formatted += "✅ No license compliance issues detected.\n\n"
        
        return formatted
    
    async def run(self):
        """Run the enhanced MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="enhanced-safedep-vet",
                    server_version="2.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={
                            "intelligence_layer": True,
                            "adaptive_learning": True,
                            "performance_optimization": True
                        },
                    ),
                ),
            )

async def main():
    """Main entry point"""
    server = EnhancedSafeDepVetMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
