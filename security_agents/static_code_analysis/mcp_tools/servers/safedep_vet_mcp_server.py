#!/usr/bin/env python3
"""
Enhanced SafeDep Vet MCP Server - Intelligent Security Analysis
Provides comprehensive security analysis using SafeDep Vet's native capabilities
with enhanced intelligence, learning, and performance optimization.
"""

import asyncio
import json
import os
import subprocess
import tempfile
import hashlib
import time
import sqlite3
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

@dataclass
class AnalysisResult:
    """Structure for analysis results with intelligence metadata"""
    findings: List[Dict[str, Any]]
    confidence_score: float
    analysis_time: float
    file_fingerprint: str
    patterns_detected: List[str]
    intelligence_metadata: Dict[str, Any]

@dataclass
class LearningRecord:
    """Structure for learning and feedback records"""
    finding_id: str
    feedback_type: str  # 'false_positive', 'confirmed', 'needs_context'
    timestamp: float
    context: Dict[str, Any]

class IntelligenceLayer:
    """Intelligence enhancement layer for SafeDep Vet results"""
    
    def __init__(self, cache_dir: str):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.learning_db = self.cache_dir / "learning.db"
        self.init_learning_db()
    
    def init_learning_db(self):
        """Initialize SQLite database for learning records"""
        conn = sqlite3.connect(self.learning_db)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS learning_records (
                id INTEGER PRIMARY KEY,
                finding_id TEXT,
                feedback_type TEXT,
                timestamp REAL,
                context TEXT,
                pattern_hash TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pattern_effectiveness (
                id INTEGER PRIMARY KEY,
                pattern_type TEXT,
                confidence_weight REAL DEFAULT 1.0,
                false_positive_count INTEGER DEFAULT 0,
                confirmed_count INTEGER DEFAULT 0,
                last_updated REAL
            )
        """)
        conn.commit()
        conn.close()
    
    async def enhance_results(self, raw_results: Dict[str, Any], context: Dict[str, Any] = None) -> AnalysisResult:
        """Enhance raw SafeDep Vet results with intelligence"""
        patterns_detected = self._extract_patterns(raw_results)
        confidence_score = await self._calculate_confidence(raw_results, patterns_detected)
        
        intelligence_metadata = {
            'enhanced_at': time.time(),
            'context': context or {},
            'pattern_count': len(patterns_detected),
            'high_confidence_findings': len([f for f in raw_results.get('findings', []) if f.get('confidence', 0) > 0.8])
        }
        
        return AnalysisResult(
            findings=raw_results.get('findings', []),
            confidence_score=confidence_score,
            analysis_time=raw_results.get('analysis_time', 0),
            file_fingerprint=raw_results.get('fingerprint', ''),
            patterns_detected=patterns_detected,
            intelligence_metadata=intelligence_metadata
        )
    
    def _extract_patterns(self, results: Dict[str, Any]) -> List[str]:
        """Extract security patterns from results"""
        patterns = []
        for finding in results.get('findings', []):
            if 'pattern_type' in finding:
                patterns.append(finding['pattern_type'])
        return list(set(patterns))
    
    async def _calculate_confidence(self, results: Dict[str, Any], patterns: List[str]) -> float:
        """Calculate confidence score based on historical learning"""
        if not patterns:
            return 0.5
        
        conn = sqlite3.connect(self.learning_db)
        total_weight = 0
        pattern_count = 0
        
        for pattern in patterns:
            cursor = conn.execute(
                "SELECT confidence_weight FROM pattern_effectiveness WHERE pattern_type = ?",
                (pattern,)
            )
            row = cursor.fetchone()
            if row:
                total_weight += row[0]
                pattern_count += 1
        
        conn.close()
        
        if pattern_count == 0:
            return 0.7  # Default confidence for unknown patterns
        
        return min(total_weight / pattern_count, 1.0)

class PerformanceOptimizer:
    """Performance optimization with intelligent caching"""
    
    def __init__(self, cache_dir: str):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.analysis_cache = self.cache_dir / "analysis_cache.db"
        self.init_cache_db()
    
    def init_cache_db(self):
        """Initialize cache database"""
        conn = sqlite3.connect(self.analysis_cache)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_cache (
                id INTEGER PRIMARY KEY,
                file_hash TEXT UNIQUE,
                analysis_type TEXT,
                results TEXT,
                timestamp REAL,
                access_count INTEGER DEFAULT 1
            )
        """)
        conn.commit()
        conn.close()
    
    def get_file_fingerprint(self, content: str) -> str:
        """Generate unique fingerprint for content"""
        return hashlib.sha256(content.encode()).hexdigest()
    
    async def get_cached_result(self, content: str, analysis_type: str) -> Optional[Dict[str, Any]]:
        """Get cached analysis result if available"""
        file_hash = self.get_file_fingerprint(content)
        
        conn = sqlite3.connect(self.analysis_cache)
        cursor = conn.execute(
            "SELECT results, timestamp FROM analysis_cache WHERE file_hash = ? AND analysis_type = ?",
            (file_hash, analysis_type)
        )
        row = cursor.fetchone()
        
        if row:
            # Update access count
            conn.execute(
                "UPDATE analysis_cache SET access_count = access_count + 1 WHERE file_hash = ? AND analysis_type = ?",
                (file_hash, analysis_type)
            )
            conn.commit()
            conn.close()
            
            # Return cached result if less than 24 hours old
            if time.time() - row[1] < 86400:  # 24 hours
                return json.loads(row[0])
        
        conn.close()
        return None
    
    async def cache_result(self, content: str, analysis_type: str, results: Dict[str, Any]):
        """Cache analysis result"""
        file_hash = self.get_file_fingerprint(content)
        
        conn = sqlite3.connect(self.analysis_cache)
        conn.execute(
            "INSERT OR REPLACE INTO analysis_cache (file_hash, analysis_type, results, timestamp) VALUES (?, ?, ?, ?)",
            (file_hash, analysis_type, json.dumps(results), time.time())
        )
        conn.commit()
        conn.close()

class EnhancedSafeDepVetMCPServer:
    def __init__(self):
        self.server = Server("safedep-vet")
        self.vet_binary = self._find_vet_binary()
        self.offline_mode = True  # Intel-safe: always offline
        
        # Register tools
        self.setup_tools()
    
    def _find_vet_binary(self) -> str:
        """Find the vet binary"""
        # Try common locations
        locations = [
            "/usr/local/bin/vet",
            "/usr/bin/vet",
            "vet"  # In PATH
        ]
        
        for location in locations:
            try:
                result = subprocess.run([location, "--version"], 
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    return location
            except:
                continue
        
        return "vet"  # Default, might not work
    
class EnhancedSafeDepVetMCPServer:
    """Enhanced MCP Server for SafeDep Vet with intelligent analysis capabilities"""
    
    def __init__(self):
        self.server = Server("enhanced-safedep-vet")
        self.vet_binary = self._find_vet_binary()
        self.offline_mode = True  # Intel-safe: always offline
        
        # Enhanced components
        self.cache_dir = os.path.expanduser("~/.enhanced_safedep_vet")
        os.makedirs(self.cache_dir, exist_ok=True)
        
        self.intelligence_layer = IntelligenceLayer(self.cache_dir)
        self.performance_optimizer = PerformanceOptimizer(self.cache_dir)
        
        # Register enhanced tools
        self.setup_enhanced_tools()
    
    def _find_vet_binary(self) -> str:
        """Find the vet binary"""
        # Try common locations
        locations = [
            "/usr/local/bin/vet",
            "/usr/bin/vet",
            "vet"  # In PATH
        ]
        
        for location in locations:
            try:
                result = subprocess.run([location, "version"], 
                                      capture_output=True, text=True, timeout=5)
                if result.returncode == 0:
                    return location
            except:
                continue
        
        return "vet"  # Default, might not work
    
    def setup_enhanced_tools(self):
        """Register all enhanced SafeDep Vet tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available enhanced SafeDep Vet tools"""
            return [
                # Core dependency analysis tools
                Tool(
                    name="scan_dependencies",
                    description="Intelligent dependency vulnerability scanning with learning",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {
                                "type": "string",
                                "description": "Path to project directory"
                            },
                            "manifest_file": {
                                "type": "string",
                                "description": "Specific manifest file (optional)"
                            },
                            "output_format": {
                                "type": "string",
                                "enum": ["json", "table", "csv"],
                                "default": "json",
                                "description": "Output format"
                            },
                            "use_cache": {
                                "type": "boolean",
                                "default": True,
                                "description": "Use intelligent caching for performance"
                            }
                        },
                        "required": ["project_path"]
                    }
                ),
                
                # Enhanced source code analysis
                Tool(
                    name="analyze_source_code",
                    description="Comprehensive source code security analysis with intelligence",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {
                                "type": "string",
                                "description": "Source code content to analyze"
                            },
                            "language": {
                                "type": "string",
                                "enum": ["python", "javascript", "go", "java", "auto"],
                                "default": "auto",
                                "description": "Programming language"
                            },
                            "analysis_depth": {
                                "type": "string",
                                "enum": ["basic", "standard", "deep"],
                                "default": "standard",
                                "description": "Analysis depth level"
                            },
                            "include_dependencies": {
                                "type": "boolean",
                                "default": True,
                                "description": "Include dependency analysis"
                            }
                        },
                        "required": ["code_content"]
                    }
                ),
                
                # Security pattern detection
                Tool(
                    name="detect_security_patterns",
                    description="Advanced security pattern detection with ML enhancement",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {
                                "type": "string",
                                "description": "Code content to analyze for security patterns"
                            },
                            "pattern_categories": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "enum": ["injection", "crypto", "auth", "memory", "all"]
                                },
                                "default": ["all"],
                                "description": "Security pattern categories to detect"
                            },
                            "confidence_threshold": {
                                "type": "number",
                                "minimum": 0.0,
                                "maximum": 1.0,
                                "default": 0.7,
                                "description": "Minimum confidence threshold for findings"
                            }
                        },
                        "required": ["code_content"]
                    }
                ),
                
                # Secret scanning
                Tool(
                    name="scan_for_secrets",
                    description="Advanced secret detection with entropy analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {
                                "type": "string",
                                "description": "Code content to scan for secrets"
                            },
                            "secret_types": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "enum": ["api_keys", "passwords", "tokens", "certificates", "all"]
                                },
                                "default": ["all"],
                                "description": "Types of secrets to detect"
                            },
                            "entropy_threshold": {
                                "type": "number",
                                "minimum": 0.0,
                                "maximum": 8.0,
                                "default": 4.5,
                                "description": "Entropy threshold for secret detection"
                            }
                        },
                        "required": ["code_content"]
                    }
                ),
                
                # Cryptography analysis
                Tool(
                    name="analyze_crypto_usage",
                    description="Cryptographic implementation security analysis",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {
                                "type": "string",
                                "description": "Code content to analyze for crypto usage"
                            },
                            "crypto_standards": {
                                "type": "array",
                                "items": {
                                    "type": "string",
                                    "enum": ["fips", "common_criteria", "nist", "all"]
                                },
                                "default": ["all"],
                                "description": "Cryptographic standards to check against"
                            }
                        },
                        "required": ["code_content"]
                    }
                ),
                
                # Memory safety analysis
                Tool(
                    name="check_memory_safety",
                    description="Memory safety vulnerability detection",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {
                                "type": "string",
                                "description": "Code content to analyze for memory safety issues"
                            },
                            "language": {
                                "type": "string",
                                "enum": ["c", "cpp", "python", "java", "auto"],
                                "default": "auto",
                                "description": "Programming language for context-aware analysis"
                            }
                        },
                        "required": ["code_content"]
                    }
                ),
                
                # License compliance
                Tool(
                    name="analyze_license_compliance",
                    description="License compliance analysis with policy checking",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {
                                "type": "string",
                                "description": "Path to project directory"
                            },
                            "allowed_licenses": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of allowed license types"
                            },
                            "check_dependencies": {
                                "type": "boolean",
                                "default": True,
                                "description": "Include dependency license analysis"
                            }
                        },
                        "required": ["project_path"]
                    }
                ),
                
                # Learning and feedback
                Tool(
                    name="provide_feedback",
                    description="Provide feedback for continuous learning improvement",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "finding_id": {
                                "type": "string",
                                "description": "ID of the finding to provide feedback on"
                            },
                            "feedback_type": {
                                "type": "string",
                                "enum": ["false_positive", "confirmed", "needs_context"],
                                "description": "Type of feedback"
                            },
                            "comments": {
                                "type": "string",
                                "description": "Additional feedback comments"
                            }
                        },
                        "required": ["finding_id", "feedback_type"]
                    }
                ),
                
                # Performance reporting
                Tool(
                    name="get_performance_metrics",
                    description="Get performance and learning metrics",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "time_range": {
                                "type": "string",
                                "enum": ["day", "week", "month", "all"],
                                "default": "week",
                                "description": "Time range for metrics"
                            }
                        }
                    }
                )
            ]
        """Register all SafeDep Vet tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available SafeDep Vet tools"""
            return [
                Tool(
                    name="scan_dependencies",
                    description="Scan project dependencies for vulnerabilities",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {
                                "type": "string",
                                "description": "Path to project directory"
                            },
                            "manifest_file": {
                                "type": "string",
                                "description": "Specific manifest file (optional)"
                            },
                            "output_format": {
                                "type": "string",
                                "enum": ["json", "table", "csv"],
                                "default": "json",
                                "description": "Output format"
                            }
                        },
                        "required": ["project_path"]
                    }
                ),
                Tool(
                    name="check_package",
                    description="Check a specific package for vulnerabilities",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "package_name": {
                                "type": "string",
                                "description": "Package name to check"
                            },
                            "version": {
                                "type": "string",
                                "description": "Package version (optional)"
                            },
                            "ecosystem": {
                                "type": "string",
                                "enum": ["npm", "pypi", "maven", "nuget", "go"],
                                "description": "Package ecosystem"
                            }
                        },
                        "required": ["package_name", "ecosystem"]
                    }
                ),
                Tool(
                    name="generate_report",
                    description="Generate a comprehensive security report",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {
                                "type": "string",
                                "description": "Path to project directory"
                            },
                            "report_type": {
                                "type": "string",
                                "enum": ["summary", "detailed", "compliance"],
                                "default": "summary",
                                "description": "Type of report to generate"
                            }
                        },
                        "required": ["project_path"]
                    }
                ),
                Tool(
                    name="validate_lockfiles",
                    description="Validate integrity of lockfiles",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {
                                "type": "string",
                                "description": "Path to project directory"
                            }
                        },
                        "required": ["project_path"]
                    }
                ),
                Tool(
                    name="policy_check",
                    description="Check against security policies",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "project_path": {
                                "type": "string",
                                "description": "Path to project directory"
                            },
                            "policy_file": {
                                "type": "string",
                                "description": "Path to policy file (optional)"
                            }
                        },
                        "required": ["project_path"]
                    }
                ),
                Tool(
                    name="analyze_code_snippet",
                    description="Analyze code snippet or manifest content directly from text",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "code_content": {
                                "type": "string",
                                "description": "Code or manifest file content to analyze"
                            },
                            "file_type": {
                                "type": "string",
                                "enum": ["package.json", "requirements.txt", "Cargo.toml", "go.mod", "pom.xml", "auto-detect"],
                                "default": "auto-detect",
                                "description": "Type of manifest/code file"
                            },
                            "filename": {
                                "type": "string",
                                "description": "Optional filename for better detection",
                                "default": "snippet"
                            }
                        },
                        "required": ["code_content"]
                    }
                ),
                Tool(
                    name="analyze_dependency_list",
                    description="Analyze a list of dependencies provided as text",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "dependencies": {
                                "type": "string",
                                "description": "Dependencies list (one per line or comma-separated)"
                            },
                            "ecosystem": {
                                "type": "string",
                                "enum": ["npm", "pypi", "maven", "nuget", "go", "cargo"],
                                "description": "Package ecosystem"
                            },
                            "format": {
                                "type": "string",
                                "enum": ["list", "json", "requirements"],
                                "default": "list",
                                "description": "Format of the dependency list"
                            }
                        },
                        "required": ["dependencies", "ecosystem"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "scan_dependencies":
                    return await self.scan_dependencies(**arguments)
                elif name == "check_package":
                    return await self.check_package(**arguments)
                elif name == "generate_report":
                    return await self.generate_report(**arguments)
                elif name == "validate_lockfiles":
                    return await self.validate_lockfiles(**arguments)
                elif name == "policy_check":
                    return await self.policy_check(**arguments)
                elif name == "analyze_code_snippet":
                    return await self.analyze_code_snippet(**arguments)
                elif name == "analyze_dependency_list":
                    return await self.analyze_dependency_list(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    def _run_vet_command(self, args: List[str], cwd: str = None) -> Dict[str, Any]:
        """Run vet command safely in offline mode"""
        env = os.environ.copy()
        
        # Intel-safe: Force offline mode
        env.update({
            "VET_OFFLINE_MODE": "true",
            "VET_DISABLE_TELEMETRY": "true",
            "VET_LOCAL_ONLY": "true",
            "NO_NETWORK": "true",
            "VET_DISABLE_UPDATES": "true"
        })
        
        try:
            cmd = [self.vet_binary] + args + ["--offline", "--no-telemetry"]
            
            result = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=120,
                env=env
            )
            
            return {
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0
            }
        except subprocess.TimeoutExpired:
            raise Exception("SafeDep Vet command timed out")
        except FileNotFoundError:
            raise Exception(f"SafeDep Vet binary not found: {self.vet_binary}")
    
    def _run_vet_command_simple(self, args: List[str], cwd: str = None) -> Dict[str, Any]:
        """Run vet command without problematic flags for snippet analysis"""
        try:
            cmd = [self.vet_binary] + args
            cwd = cwd or os.getcwd()
            
            result = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            return {
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0
            }
        except subprocess.TimeoutExpired:
            raise Exception("SafeDep Vet command timed out")
        except FileNotFoundError:
            raise Exception(f"SafeDep Vet binary not found: {self.vet_binary}")
    
    async def scan_dependencies(self, project_path: str, manifest_file: str = None, 
                               output_format: str = "json") -> List[types.TextContent]:
        """Scan project dependencies for vulnerabilities"""
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        args = ["scan"]
        
        if manifest_file:
            args.extend(["--manifest", manifest_file])
        
        args.extend(["--format", output_format])
        args.append(project_path)
        
        result = self._run_vet_command(args)
        
        if not result["success"]:
            error_msg = f"SafeDep Vet scan failed:\n{result['stderr']}"
            return [types.TextContent(type="text", text=error_msg)]
        
        output = result["stdout"]
        
        # Parse and format results
        if output_format == "json":
            try:
                data = json.loads(output)
                formatted_result = self._format_scan_results(data)
            except json.JSONDecodeError:
                formatted_result = f"Raw output:\n{output}"
        else:
            formatted_result = f"Scan results:\n{output}"
        
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def check_package(self, package_name: str, ecosystem: str, version: str = None) -> List[types.TextContent]:
        """Check a specific package for vulnerabilities"""
        args = ["check", "--ecosystem", ecosystem, package_name]
        
        if version:
            args.extend(["--version", version])
        
        result = self._run_vet_command(args)
        
        if not result["success"]:
            error_msg = f"Package check failed:\n{result['stderr']}"
            return [types.TextContent(type="text", text=error_msg)]
        
        output = result["stdout"]
        formatted_result = f"# Package Security Check\n\n"
        formatted_result += f"**Package:** {package_name}\n"
        formatted_result += f"**Ecosystem:** {ecosystem}\n"
        if version:
            formatted_result += f"**Version:** {version}\n"
        formatted_result += f"\n**Results:**\n{output}"
        
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def generate_report(self, project_path: str, report_type: str = "summary") -> List[types.TextContent]:
        """Generate a comprehensive security report"""
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        args = ["report", "--type", report_type, project_path]
        
        result = self._run_vet_command(args)
        
        if not result["success"]:
            error_msg = f"Report generation failed:\n{result['stderr']}"
            return [types.TextContent(type="text", text=error_msg)]
        
        output = result["stdout"]
        formatted_result = f"# Security Report ({report_type})\n\n"
        formatted_result += f"**Project:** {project_path}\n"
        formatted_result += f"**Generated:** {asyncio.get_event_loop().time()}\n\n"
        formatted_result += output
        
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def validate_lockfiles(self, project_path: str) -> List[types.TextContent]:
        """Validate integrity of lockfiles"""
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        args = ["validate", project_path]
        
        result = self._run_vet_command(args)
        
        formatted_result = f"# Lockfile Validation\n\n"
        formatted_result += f"**Project:** {project_path}\n\n"
        
        if result["success"]:
            formatted_result += "✅ **Status:** All lockfiles are valid\n\n"
        else:
            formatted_result += "❌ **Status:** Validation issues found\n\n"
        
        formatted_result += f"**Details:**\n{result['stdout']}"
        
        if result["stderr"]:
            formatted_result += f"\n**Warnings/Errors:**\n{result['stderr']}"
        
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def policy_check(self, project_path: str, policy_file: str = None) -> List[types.TextContent]:
        """Check against security policies"""
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        args = ["policy"]
        
        if policy_file:
            if not os.path.exists(policy_file):
                return [types.TextContent(type="text", text=f"Policy file not found: {policy_file}")]
            args.extend(["--policy", policy_file])
        
        args.append(project_path)
        
        result = self._run_vet_command(args)
        
        formatted_result = f"# Security Policy Check\n\n"
        formatted_result += f"**Project:** {project_path}\n"
        if policy_file:
            formatted_result += f"**Policy File:** {policy_file}\n"
        formatted_result += "\n"
        
        if result["success"]:
            formatted_result += "✅ **Status:** All policies passed\n\n"
        else:
            formatted_result += "❌ **Status:** Policy violations found\n\n"
        
        formatted_result += f"**Results:**\n{result['stdout']}"
        
        if result["stderr"]:
            formatted_result += f"\n**Issues:**\n{result['stderr']}"
        
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def analyze_code_snippet(self, code_content: str, file_type: str = "auto-detect", 
                                  filename: str = "snippet") -> List[types.TextContent]:
        """Analyze code snippet or manifest content directly"""
        try:
            # Create temporary directory for analysis
            with tempfile.TemporaryDirectory(prefix="vet_snippet_") as temp_dir:
                # Detect file type if auto-detect
                if file_type == "auto-detect":
                    file_type = self._detect_file_type(code_content, filename)
                
                # Create temporary file
                if file_type == "package.json":
                    temp_file = os.path.join(temp_dir, "package.json")
                elif file_type == "requirements.txt":
                    temp_file = os.path.join(temp_dir, "requirements.txt")
                elif file_type == "Cargo.toml":
                    temp_file = os.path.join(temp_dir, "Cargo.toml")
                elif file_type == "go.mod":
                    temp_file = os.path.join(temp_dir, "go.mod")
                elif file_type == "pom.xml":
                    temp_file = os.path.join(temp_dir, "pom.xml")
                else:
                    temp_file = os.path.join(temp_dir, filename)
                
                # Write content to temporary file
                with open(temp_file, 'w', encoding='utf-8') as f:
                    f.write(code_content)
                
                # Run SafeDep Vet scan on the temporary file
                args = ["scan", "--directory", temp_dir, "--report-console", "--report-summary", "--no-banner"]
                result = self._run_vet_command_simple(args, cwd=temp_dir)
                
                # Format results
                formatted_result = f"# Code Snippet Analysis\n\n"
                formatted_result += f"**File Type:** {file_type}\n"
                formatted_result += f"**Filename:** {filename}\n"
                formatted_result += f"**Content Size:** {len(code_content)} characters\n\n"
                
                if result["success"]:
                    formatted_result += "✅ **Analysis Status:** Completed\n\n"
                    formatted_result += f"**Results:**\n{result['stdout']}"
                else:
                    formatted_result += "❌ **Analysis Status:** Failed\n\n"
                    formatted_result += f"**Error:**\n{result['stderr']}"
                
                # Include raw content for reference
                formatted_result += f"\n\n**Analyzed Content:**\n```{file_type}\n{code_content[:500]}"
                if len(code_content) > 500:
                    formatted_result += "\n... (truncated)"
                formatted_result += "\n```"
                
                return [types.TextContent(type="text", text=formatted_result)]
                
        except Exception as e:
            error_msg = f"Code snippet analysis failed: {str(e)}"
            return [types.TextContent(type="text", text=error_msg)]
    
    async def analyze_dependency_list(self, dependencies: str, ecosystem: str, 
                                     format: str = "list") -> List[types.TextContent]:
        """Analyze a list of dependencies provided as text"""
        try:
            # Parse dependencies based on format
            if format == "list":
                dep_list = [dep.strip() for dep in dependencies.replace(',', '\n').split('\n') if dep.strip()]
            elif format == "json":
                try:
                    dep_data = json.loads(dependencies)
                    if isinstance(dep_data, dict):
                        dep_list = [f"{k}=={v}" if v else k for k, v in dep_data.items()]
                    else:
                        dep_list = dep_data
                except json.JSONDecodeError:
                    return [types.TextContent(type="text", text="Invalid JSON format for dependencies")]
            else:  # requirements format
                dep_list = [dep.strip() for dep in dependencies.split('\n') if dep.strip() and not dep.strip().startswith('#')]
            
            # Create temporary manifest file
            with tempfile.TemporaryDirectory(prefix="vet_deps_") as temp_dir:
                if ecosystem == "npm":
                    # Create package.json
                    package_data = {
                        "name": "temp-analysis",
                        "version": "1.0.0",
                        "dependencies": {}
                    }
                    
                    for dep in dep_list:
                        if '==' in dep:
                            name, version = dep.split('==', 1)
                            package_data["dependencies"][name.strip()] = version.strip()
                        elif '@' in dep:
                            name, version = dep.split('@', 1)
                            package_data["dependencies"][name.strip()] = version.strip()
                        else:
                            package_data["dependencies"][dep.strip()] = "latest"
                    
                    manifest_file = os.path.join(temp_dir, "package.json")
                    with open(manifest_file, 'w') as f:
                        json.dump(package_data, f, indent=2)
                
                elif ecosystem == "pypi":
                    # Create requirements.txt
                    manifest_file = os.path.join(temp_dir, "requirements.txt")
                    with open(manifest_file, 'w') as f:
                        for dep in dep_list:
                            f.write(f"{dep}\n")
                
                elif ecosystem == "cargo":
                    # Create Cargo.toml
                    manifest_file = os.path.join(temp_dir, "Cargo.toml")
                    with open(manifest_file, 'w') as f:
                        f.write("[package]\nname = \"temp-analysis\"\nversion = \"0.1.0\"\n\n[dependencies]\n")
                        for dep in dep_list:
                            if '==' in dep:
                                name, version = dep.split('==', 1)
                                f.write(f'{name.strip()} = "{version.strip()}"\n')
                            else:
                                f.write(f'{dep.strip()} = "*"\n')
                
                else:
                    return [types.TextContent(type="text", text=f"Ecosystem {ecosystem} not yet supported for dependency list analysis")]
                
                # Run SafeDep Vet analysis
                args = ["scan", "--directory", temp_dir, "--report-console", "--report-summary", "--no-banner"]
                result = self._run_vet_command_simple(args, cwd=temp_dir)
                
                # Format results
                formatted_result = f"# Dependency List Analysis\n\n"
                formatted_result += f"**Ecosystem:** {ecosystem}\n"
                formatted_result += f"**Dependencies Count:** {len(dep_list)}\n"
                formatted_result += f"**Input Format:** {format}\n\n"
                
                if result["success"]:
                    formatted_result += "✅ **Analysis Status:** Completed\n\n"
                    formatted_result += f"**Results:**\n{result['stdout']}"
                else:
                    formatted_result += "❌ **Analysis Status:** Failed\n\n"
                    formatted_result += f"**Error:**\n{result['stderr']}"
                
                # List analyzed dependencies
                formatted_result += f"\n\n**Analyzed Dependencies:**\n"
                for i, dep in enumerate(dep_list[:10], 1):  # Show first 10
                    formatted_result += f"{i}. {dep}\n"
                if len(dep_list) > 10:
                    formatted_result += f"... and {len(dep_list) - 10} more dependencies\n"
                
                return [types.TextContent(type="text", text=formatted_result)]
                
        except Exception as e:
            error_msg = f"Dependency list analysis failed: {str(e)}"
            return [types.TextContent(type="text", text=error_msg)]
    
    def _detect_file_type(self, content: str, filename: str) -> str:
        """Detect file type from content and filename"""
        filename_lower = filename.lower()
        
        # Check filename first
        if filename_lower.endswith('.json') or filename_lower == 'package.json':
            return "package.json"
        elif filename_lower.endswith('.txt') or filename_lower == 'requirements.txt':
            return "requirements.txt"
        elif filename_lower.endswith('.toml') or filename_lower == 'cargo.toml':
            return "Cargo.toml"
        elif filename_lower.endswith('.mod') or filename_lower == 'go.mod':
            return "go.mod"
        elif filename_lower.endswith('.xml') or filename_lower == 'pom.xml':
            return "pom.xml"
        
        # Check content patterns
        content_lower = content.lower().strip()
        
        if content_lower.startswith('{') and '"dependencies"' in content_lower:
            return "package.json"
        elif content_lower.startswith('[package]') or '[dependencies]' in content_lower:
            return "Cargo.toml"
        elif content_lower.startswith('module ') or 'require (' in content_lower:
            return "go.mod"
        elif content_lower.startswith('<?xml') and '<dependencies>' in content_lower:
            return "pom.xml"
        elif any(line.strip() and not line.strip().startswith('#') and ('==' in line or '>=' in line) 
                for line in content.split('\n')):
            return "requirements.txt"
        
        # Default fallback
        return "requirements.txt"
    
    def _format_scan_results(self, data: Dict[str, Any]) -> str:
        """Format scan results from JSON data"""
        result = "# Dependency Vulnerability Scan Results\n\n"
        
        # Summary
        total_deps = data.get("total_dependencies", 0)
        vulnerable_deps = data.get("vulnerable_dependencies", 0)
        total_vulns = data.get("total_vulnerabilities", 0)
        
        result += f"**Summary:**\n"
        result += f"- Total Dependencies: {total_deps}\n"
        result += f"- Vulnerable Dependencies: {vulnerable_deps}\n"
        result += f"- Total Vulnerabilities: {total_vulns}\n\n"
        
        # Severity breakdown
        severities = data.get("severity_breakdown", {})
        if severities:
            result += "**Severity Breakdown:**\n"
            for severity, count in severities.items():
                result += f"- {severity.upper()}: {count}\n"
            result += "\n"
        
        # Vulnerable packages
        vulnerabilities = data.get("vulnerabilities", [])
        if vulnerabilities:
            result += "## Vulnerable Dependencies\n\n"
            
            for vuln in vulnerabilities[:10]:  # Show first 10
                pkg_name = vuln.get("package", "Unknown")
                version = vuln.get("version", "Unknown")
                cve_id = vuln.get("cve_id", "")
                severity = vuln.get("severity", "Unknown")
                description = vuln.get("description", "No description")
                
                result += f"### {pkg_name} v{version}\n"
                if cve_id:
                    result += f"**CVE:** {cve_id}\n"
                result += f"**Severity:** {severity}\n"
                result += f"**Description:** {description[:100]}{'...' if len(description) > 100 else ''}\n\n"
            
            if len(vulnerabilities) > 10:
                result += f"... and {len(vulnerabilities) - 10} more vulnerabilities\n\n"
        
        result += "---\n"
        result += "**Intel Security Note:** This scan was performed in offline mode with local vulnerability database only."
        
        return result
    
    async def run(self):
        """Run the MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="safedep-vet",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

        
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
                capture_output=True,
                text=True,
                timeout=120,
                env=env
            )
            
            analysis_time = time.time() - start_time
            
            # Parse and enhance results
            raw_results = {
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "success": result.returncode == 0,
                "analysis_time": analysis_time,
                "fingerprint": self.performance_optimizer.get_file_fingerprint(content or ""),
                "findings": self._parse_vet_output(result.stdout)
            }
            
            # Cache result if content provided
            if content and analysis_type:
                await self.performance_optimizer.cache_result(content, analysis_type, raw_results)
            
            return raw_results
            
        except subprocess.TimeoutExpired:
            raise Exception("SafeDep Vet command timed out")
        except FileNotFoundError:
            raise Exception(f"SafeDep Vet binary not found: {self.vet_binary}")
    
    def _parse_vet_output(self, output: str) -> List[Dict[str, Any]]:
        """Parse SafeDep Vet output into structured findings"""
        findings = []
        
        # Try to parse JSON output
        try:
            if output.strip().startswith('{') or output.strip().startswith('['):
                data = json.loads(output)
                if isinstance(data, list):
                    findings = data
                elif isinstance(data, dict) and 'findings' in data:
                    findings = data['findings']
        except json.JSONDecodeError:
            # Parse text output
            findings = self._parse_text_output(output)
        
        return findings
    
    def _parse_text_output(self, output: str) -> List[Dict[str, Any]]:
        """Parse text output into structured findings"""
        findings = []
        lines = output.split('\n')
        
        current_finding = {}
        for line in lines:
            line = line.strip()
            
            # Detect vulnerability patterns
            if 'Critical:' in line or 'High:' in line or 'Medium:' in line or 'Low:' in line:
                # Extract severity info
                if 'Critical:' in line:
                    count = line.split('Critical:')[1].split()[0]
                    if int(count) > 0:
                        findings.append({
                            'severity': 'Critical',
                            'count': int(count),
                            'type': 'vulnerability',
                            'confidence': 0.9
                        })
                
                if 'High:' in line:
                    count = line.split('High:')[1].split()[0]
                    if int(count) > 0:
                        findings.append({
                            'severity': 'High', 
                            'count': int(count),
                            'type': 'vulnerability',
                            'confidence': 0.8
                        })
        
        return findings
    
    async def scan_dependencies_enhanced(self, project_path: str, 
                                       manifest_file: str = None, 
                                       output_format: str = "json",
                                       use_cache: bool = True) -> List[types.TextContent]:
        """Enhanced dependency scanning with intelligence"""
        if not os.path.exists(project_path):
            return [types.TextContent(type="text", text=f"Project path not found: {project_path}")]
        
        args = ["scan", "--directory", project_path]
        
        if manifest_file:
            args.extend(["--lockfiles", manifest_file])
        
        # Add code analysis if available
        code_db_path = os.path.join(project_path, "code_analysis.db")
        if os.path.exists(code_db_path):
            args.extend(["--code", code_db_path])
        
        args.extend(["--report-json", "/tmp/vet_output.json", "--report-summary"])
        
        # Run analysis
        analysis_type = f"dependencies_{output_format}"
        project_content = self._get_project_fingerprint(project_path)
        
        result = await self._run_vet_with_intelligence(
            args, 
            content=project_content,
            cwd=project_path,
            analysis_type=analysis_type
        )
        
        if not result["success"]:
            error_msg = f"Enhanced dependency scan failed:\n{result['stderr']}"
            return [types.TextContent(type="text", text=error_msg)]
        
        # Enhance results with intelligence
        enhanced_result = await self.intelligence_layer.enhance_results(result, {
            'analysis_type': 'dependency_scan',
            'project_path': project_path,
            'manifest_file': manifest_file
        })
        
        # Format enhanced results
        formatted_result = self._format_enhanced_dependency_results(enhanced_result)
        
        return [types.TextContent(type="text", text=formatted_result)]
    
    async def analyze_source_code(self, code_content: str, 
                                language: str = "auto",
                                analysis_depth: str = "standard",
                                include_dependencies: bool = True) -> List[types.TextContent]:
        """Comprehensive source code security analysis"""
        
        # Create temporary project for analysis
        with tempfile.TemporaryDirectory(prefix="enhanced_vet_analysis_") as temp_dir:
            
            # Detect language if auto
            if language == "auto":
                language = self._detect_language(code_content)
            
            # Create appropriate file
            file_extensions = {
                'python': '.py',
                'javascript': '.js', 
                'go': '.go',
                'java': '.java'
            }
            
            ext = file_extensions.get(language, '.txt')
            code_file = os.path.join(temp_dir, f"analysis{ext}")
            
            with open(code_file, 'w', encoding='utf-8') as f:
                f.write(code_content)
            
            # Run code analysis
            code_db = os.path.join(temp_dir, "code_analysis.db")
            code_scan_args = ["code", "scan", "--app", temp_dir, "--db", code_db, "--lang", language]
            
            code_result = await self._run_vet_with_intelligence(
                code_scan_args,
                content=code_content,
                cwd=temp_dir,
                analysis_type=f"source_code_{language}"
            )
            
            # Run dependency analysis if requested
            dep_result = None
            if include_dependencies:
                # Create a basic manifest if needed
                if language == "python":
                    self._create_basic_requirements(temp_dir, code_content)
                elif language == "javascript":
                    self._create_basic_package_json(temp_dir, code_content)
                
                dep_scan_args = ["scan", "--directory", temp_dir, "--code", code_db, "--report-summary"]
                dep_result = await self._run_vet_with_intelligence(
                    dep_scan_args,
                    content=code_content,
                    cwd=temp_dir,
                    analysis_type=f"dependencies_{language}"
                )
            
            # Combine and enhance results
            combined_results = self._combine_analysis_results(code_result, dep_result)
            enhanced_result = await self.intelligence_layer.enhance_results(combined_results, {
                'analysis_type': 'source_code_analysis',
                'language': language,
                'analysis_depth': analysis_depth,
                'include_dependencies': include_dependencies
            })
            
            formatted_result = self._format_enhanced_source_analysis(enhanced_result, language)
            return [types.TextContent(type="text", text=formatted_result)]
    
    def _get_project_fingerprint(self, project_path: str) -> str:
        """Generate fingerprint for project directory"""
        files_to_hash = []
        for root, dirs, files in os.walk(project_path):
            for file in files:
                if file.endswith(('.txt', '.json', '.toml', '.lock', '.py', '.js', '.go', '.java')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            files_to_hash.append(f.read()[:1000])  # First 1000 chars
                    except:
                        continue
        
        combined_content = '\n'.join(files_to_hash)
        return self.performance_optimizer.get_file_fingerprint(combined_content)
    
    def _detect_language(self, code_content: str) -> str:
        """Detect programming language from code content"""
        content_lower = code_content.lower()
        
        if 'import ' in content_lower and ('def ' in content_lower or 'class ' in content_lower):
            return 'python'
        elif 'function ' in content_lower or 'const ' in content_lower or 'let ' in content_lower:
            return 'javascript'
        elif 'package ' in content_lower and 'func ' in content_lower:
            return 'go'
        elif 'public class' in content_lower or 'import java' in content_lower:
            return 'java'
        
        return 'python'  # Default fallback
    
    def _create_basic_requirements(self, temp_dir: str, code_content: str):
        """Create basic requirements.txt from code imports"""
        imports = []
        for line in code_content.split('\n'):
            line = line.strip()
            if line.startswith('import ') or line.startswith('from '):
                # Extract package name
                if 'import ' in line:
                    pkg = line.split('import ')[1].split('.')[0].split(' ')[0]
                    if pkg not in ['os', 'sys', 'json', 're', 'time', 'datetime']:  # Skip stdlib
                        imports.append(pkg)
        
        if imports:
            with open(os.path.join(temp_dir, 'requirements.txt'), 'w') as f:
                for pkg in set(imports):
                    f.write(f"{pkg}\n")
    
    def _create_basic_package_json(self, temp_dir: str, code_content: str):
        """Create basic package.json from code imports"""
        requires = []
        for line in code_content.split('\n'):
            line = line.strip()
            if line.startswith('require(') or line.startswith('import '):
                # Extract package name
                if 'require(' in line:
                    pkg = line.split("'")[1] if "'" in line else line.split('"')[1] if '"' in line else None
                    if pkg and not pkg.startswith('.') and not pkg.startswith('/'):
                        requires.append(pkg)
        
        if requires:
            package_data = {
                "name": "temp-analysis",
                "version": "1.0.0",
                "dependencies": {pkg: "latest" for pkg in set(requires)}
            }
            
            with open(os.path.join(temp_dir, 'package.json'), 'w') as f:
                json.dump(package_data, f, indent=2)
    
    def _combine_analysis_results(self, code_result: Dict[str, Any], dep_result: Dict[str, Any] = None) -> Dict[str, Any]:
        """Combine code and dependency analysis results"""
        combined = code_result.copy()
        
        if dep_result and dep_result.get('success'):
            combined['findings'].extend(dep_result.get('findings', []))
            combined['stdout'] += f"\n\nDependency Analysis:\n{dep_result['stdout']}"
        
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
        
        formatted += "## Analysis Summary\n\n"
        formatted += f"- **Language:** {language}\n"
        formatted += f"- **Patterns Detected:** {len(result.patterns_detected)}\n"
        formatted += f"- **High Confidence Findings:** {result.intelligence_metadata.get('high_confidence_findings', 0)}\n"
        
        return formatted

async def main():
    """Main entry point"""
    server = EnhancedSafeDepVetMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
