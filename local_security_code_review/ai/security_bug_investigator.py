#!/usr/bin/env python3
"""
Security Bug Investigator - AI-Powered Investigation of Vulnerabilities from MD Files
Intelligently investigates security bugs described in markdown files using parallel AI agents

🏗️ ARCHITECTURE OVERVIEW:
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SIMPLIFIED LANGGRAPH WORKFLOW                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  INPUT: MD file with vulnerability descriptions + Git repository path        │
│                                                                              │
│  Phase 1: Parse MD File         → 🤖 LLM extracts vulnerabilities          │
│  Phase 2: Parallel Investigation → 🤖 AI investigates each in parallel     │
│  Phase 3: Report Generation      → JSON + Markdown report                   │
│                                                                              │
│  OUTPUT: Security report with confirmed vulnerabilities                      │
└─────────────────────────────────────────────────────────────────────────────┘

🤖 LLM INTEGRATION:
- LLM Provider: Azure OpenAI (GPT-4) via llm_provider.py
- Used In: 
  1. Phase 1: parse_md_vulnerabilities_node (extract vulnerabilities from text)
  2. Phase 2: parallel_vulnerability_analysis_node (investigate each vulnerability)
- Input: Freeform markdown text (Phase 1), code context (Phase 2)
- Output: Structured Vulnerability objects with investigation reasoning

📊 WORKFLOW DETAILS:

Phase 1: MD File Parsing (LLM-based extraction)
├─ Reads markdown file containing vulnerability descriptions
├─ Uses LLM with structured output to extract:
│  • File paths (relative or absolute)
│  • Line numbers (single or ranges like "600-640")
│  • Function names
│  • Vulnerability types (Buffer Overflow, NULL Dereference, etc.)
│  • Severity levels (CRITICAL, HIGH, MEDIUM, LOW)
│  • Descriptions and attack scenarios
└─ Handles ANY format: tables, code blocks, paragraphs, lists

Phase 2: Parallel Investigation (10 concurrent threads by default)
├─ Each vulnerability gets its own AI agent + investigation thread
├─ AI uses code investigation tools:
│  • get_function_context() - Read complete functions
│  • read_code_section() - Read specific code sections
│  • find_file_path() - Locate files in repository
│  • analyze_data_flow() - Track variable usage
│  • check_bounds_validation() - Verify input validation
│  • find_function_callers() - Find all call sites
│  • check_caller_validation() - Check caller-side validation
│  • search_vulnerability_patterns() - Find similar issues
├─ AI determines: Is this a REAL vulnerability or FALSE POSITIVE?
└─ Each investigation logged separately for transparency

Phase 3: Report Generation
├─ Aggregates all investigation results
├─ Generates JSON report with detailed findings
├─ Generates Markdown summary for humans
└─ Includes reasoning for each determination

📁 MD FILE FORMAT EXAMPLES:

Example 1: Table Format
| ID | Severity | Bug Type | Location | Description |
|----|----------|----------|----------|-------------|
| BUG-001 | HIGH | Buffer Overflow | sigma.c:600-640 | VLR size overflow |

Example 2: Narrative Format
### BUG-003: Buffer Overflow in Certificate Parsing
**Location:** `fw/src/sigma/sigma_2_1.c:510-530`
**Function:** `sigma_drv_2_1_deliver_s2()`
**Issue:** Fixed 400-byte buffer, X.509 parsing may overflow

Example 3: Code Block Format
```c
// File: sigma_utils.c, Line: 470
if(VLR_UNPADDED_PAYLOAD_SIZE(p_vlr_ocsp_response->header) > ocsp_work_buffer_size)
{
    // POTENTIAL BUG: Unbounded allocation based on external input
    ocsp_work_buffer_size = VLR_UNPADDED_PAYLOAD_SIZE(...);
}
```

The AI extracts vulnerabilities from ALL these formats automatically!

🚀 USAGE:

Basic usage:
    python security_bug_investigator.py \\
        --md-file reports/fuzzing_analysis.md \\
        --repo-path /path/to/firmware/repo

With custom parallelism:
    python security_bug_investigator.py \\
        --md-file bugs.md \\
        --repo-path ~/firmware \\
        --parallel-workers 5

🎯 KEY FEATURES:
- ✅ Flexible MD input (any format, AI extracts automatically)
- ✅ Parallel investigation (10x faster than sequential)
- ✅ Deep code analysis (full function context, data flow tracking)
- ✅ False positive detection (checks validation, callers, etc.)
- ✅ Comprehensive logging (human narrative + technical logs)
- ✅ Structured reports (JSON for tools, Markdown for humans)

🔄 COMPARISON WITH security_agent.py:

security_agent.py (OLD):
    HSD ID → TFS → Git Diff → Static Analysis → Investigation → Report
    (Automated pipeline for Intel internal workflow)

security_bug_investigator.py (THIS FILE):
    MD File → LLM Parsing → Parallel Investigation → Report
    (Flexible for any vulnerability descriptions from any source)
"""

import os
import json
import logging
import sys
import asyncio
import re
import requests
import urllib.parse
from typing import Annotated, TypedDict, List, Dict, Optional, Tuple
from datetime import datetime
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
import tempfile
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from llm_provider import create_chat_model

# Import parallel investigation module
from parallel_investigation import (
    FindingLogger,
    ReportManager,
    ProgressTracker,
    RetryHandler,
    investigate_single_finding
)

# HSD and TFS imports removed - this script only processes MD files

# ============================================================================
# 📝 COMPREHENSIVE LOGGING SETUP - Logs everything to review.log
# ============================================================================
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

# Clear any existing handlers
logger.handlers.clear()
logging.getLogger().handlers.clear()

# Create formatters
detailed_formatter = logging.Formatter(
    fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

console_formatter = logging.Formatter(
    fmt='%(levelname)s:%(name)s:%(message)s'
)

# File handler - COMPLETE detailed logs to review.log
log_file = LOGS_DIR / "review.log"
file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')  # 'w' = overwrite each run
file_handler.setLevel(logging.DEBUG)  # Capture EVERYTHING
file_handler.setFormatter(detailed_formatter)

# Console handler - Keep existing console output
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(console_formatter)

# Add handlers to logger
logger.addHandler(file_handler)
logger.addHandler(console_handler)
logger.setLevel(logging.DEBUG)  # Capture all levels

# Also configure root logger to catch logs from other modules (httpx, langchain, etc.)
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
root_logger.addHandler(file_handler)
root_logger.addHandler(console_handler)

# ============================================================================
# 📖 HUMAN-READABLE NARRATIVE LOG - Easy to understand investigation story
# ============================================================================
class NarrativeLogger:
    """
    Creates a human-readable narrative of the AI's investigation.
    Explains WHY the AI does things, WHAT it found, and HOW it's reasoning.
    """
    
    def __init__(self):
        self.narrative_file = LOGS_DIR / "investigation_narrative.log"
        self.narrative = open(self.narrative_file, 'w', encoding='utf-8')
        self.current_section = None
        
        # Write header
        self.write_header()
    
    def write_header(self):
        self.narrative.write("=" * 100 + "\n")
        self.narrative.write("📖 SECURITY CODE REVIEW - INVESTIGATION NARRATIVE\n")
        self.narrative.write("=" * 100 + "\n")
        self.narrative.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        self.narrative.write("\nThis log explains the AI's investigation in human-readable language.\n")
        self.narrative.write("You'll see: What the AI found, Why it investigated, What it concluded.\n")
        self.narrative.write("=" * 100 + "\n\n")
        self.narrative.flush()
    
    def section(self, title: str, description: str = ""):
        """Start a new section in the narrative"""
        self.current_section = title
        self.narrative.write("\n" + "=" * 100 + "\n")
        self.narrative.write(f"📍 {title}\n")
        self.narrative.write("=" * 100 + "\n")
        if description:
            self.narrative.write(f"{description}\n")
        self.narrative.write("\n")
        self.narrative.flush()
    
    def step(self, message: str, indent: int = 0):
        """Log a step in the investigation"""
        prefix = "  " * indent + "➤ "
        self.narrative.write(f"{prefix}{message}\n")
        self.narrative.flush()
    
    def finding(self, message: str):
        """Log an important finding"""
        self.narrative.write(f"\n🔍 FINDING: {message}\n")
        self.narrative.flush()
    
    def decision(self, message: str, reason: str = ""):
        """Log a decision the AI made and why"""
        self.narrative.write(f"\n💡 DECISION: {message}\n")
        if reason:
            self.narrative.write(f"   WHY: {reason}\n")
        self.narrative.flush()
    
    def tool_call(self, tool_name: str, purpose: str, args: dict):
        """Log when AI calls a tool - explain WHY"""
        self.narrative.write(f"\n🛠️  USING TOOL: {tool_name}\n")
        self.narrative.write(f"   PURPOSE: {purpose}\n")
        self.narrative.write(f"   ARGUMENTS:\n")
        for key, value in args.items():
            # Truncate long values
            str_value = str(value)
            if len(str_value) > 100:
                str_value = str_value[:100] + "..."
            self.narrative.write(f"     - {key}: {str_value}\n")
        self.narrative.flush()
    
    def tool_result(self, summary: str, key_points: list = None):
        """Log what the tool returned in human terms"""
        self.narrative.write(f"   RESULT: {summary}\n")
        if key_points:
            self.narrative.write(f"   KEY POINTS:\n")
            for point in key_points:
                self.narrative.write(f"     • {point}\n")
        self.narrative.flush()
    
    def conclusion(self, message: str):
        """Log a conclusion the AI reached"""
        self.narrative.write(f"\n✅ CONCLUSION: {message}\n")
        self.narrative.flush()
    
    def error(self, message: str):
        """Log an error or problem"""
        self.narrative.write(f"\n❌ ERROR: {message}\n")
        self.narrative.flush()
    
    def summary(self, findings: list, recommendations: list = None):
        """Write final summary"""
        self.narrative.write("\n\n" + "=" * 100 + "\n")
        self.narrative.write("📊 INVESTIGATION SUMMARY\n")
        self.narrative.write("=" * 100 + "\n\n")
        
        self.narrative.write(f"Total Findings: {len(findings)}\n\n")
        
        if findings:
            for i, finding in enumerate(findings, 1):
                self.narrative.write(f"{i}. {finding}\n")
        else:
            self.narrative.write("No vulnerabilities found.\n")
        
        if recommendations:
            self.narrative.write("\n📋 RECOMMENDATIONS:\n")
            for rec in recommendations:
                self.narrative.write(f"  • {rec}\n")
        
        self.narrative.write("\n" + "=" * 100 + "\n")
        self.narrative.write(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        self.narrative.write("=" * 100 + "\n")
        self.narrative.flush()
    
    def close(self):
        """Close the narrative log"""
        self.narrative.close()

# Create global narrative logger
narrative = NarrativeLogger()

logger.info("=" * 80)
logger.info(f"📝 LOGGING INITIALIZED")
logger.info(f"📂 Technical log: {log_file}")
logger.info(f"📖 Human narrative: {narrative.narrative_file}")
logger.info(f"📊 Log level: DEBUG (everything will be captured)")
logger.info("=" * 80)


# ============================================================================
# Pydantic Models for Structured Data
# ============================================================================

class Vulnerability(BaseModel):
    """Security vulnerability finding"""
    id: Optional[str] = Field(default=None, description="Unique vulnerability identifier (auto-generated if not provided)")
    type: str = Field(description="Vulnerability type (e.g., Buffer Overflow)")
    cwe: str = Field(description="CWE identifier")
    severity: str = Field(description="Severity level: CRITICAL|HIGH|MEDIUM|LOW")
    file: str = Field(description="File path where vulnerability was found")
    line: int = Field(description="Line number")
    description: str = Field(description="Detailed description")
    recommendation: str = Field(description="How to fix it")
    tool_source: str = Field(description="Tool that detected it")
    confidence: float = Field(default=0.8, description="Confidence score 0-1")
    code_snippet: Optional[str] = Field(default=None, description="Relevant code snippet")


class SecurityReport(BaseModel):
    """Final security review report"""
    summary: Dict = Field(description="Report summary metadata")
    vulnerabilities: List[Vulnerability] = Field(default_factory=list)
    metrics: Dict = Field(description="Analysis metrics")


class AgentState(TypedDict):
    """State for the LangGraph agent - MD File / Coverity JSON Investigation Mode"""
    request_id: str
    md_file_path: str  # Path to MD file containing vulnerability descriptions (optional)
    coverity_json_path: str  # 🆕 Path to Coverity JSON file (optional - alternative to md_file_path)
    input_type: str  # 🆕 'md' or 'coverity' - indicates which input format is used
    git_repo_path: str  # Path to git repository for code access
    parsed_vulnerabilities: Optional[List[Dict]]  # Vulnerabilities extracted from input file
    request_context: Dict
    vulnerabilities: List[Vulnerability]  # Final investigated vulnerabilities
    report: Optional[SecurityReport]
    messages: List
    error: Optional[str]
    # 🆕 Layer 1: Tool Call Deduplication Cache
    tool_call_cache: Optional[Dict[str, Dict]]  # Hash -> {result, iteration, timestamp, tool_name, args}
    # 🆕 Layer 2: Investigation Knowledge Tracking
    investigation_knowledge: Optional[Dict]  # Cumulative knowledge independent of conversation history


# ============================================================================
# 🆕 Layer 1 & 2: Tool Deduplication and Knowledge Tracking
# ============================================================================

import hashlib
import json as json_module

class ToolCallDeduplicator:
    """
    Layer 1: Prevents duplicate tool calls by caching results
    
    Creates unique hashes for each tool call based on tool name + arguments.
    Checks cache before execution and returns cached results for duplicates.
    
    DEDUPLICATION STRATEGY:
    - Hash = MD5(tool_name + sorted_arguments)
    - Same tool + same args = DUPLICATE (cached)
    - Same tool + different args = NEW CALL (executed)
    
    Examples:
      ✅ summarize_static_analysis("cppcheck") called twice → 2nd is SKIPPED
      ✅ get_function_context(line=439) + get_function_context(line=470) → BOTH executed (different args!)
      ✅ get_function_context(line=439) called twice → 2nd is SKIPPED
    """
    
    # Tools that should be called only once regardless of arguments
    # (these typically analyze entire files/reports, not specific lines)
    SINGLETON_TOOLS = {
        'summarize_static_analysis',  # Static analysis summary - same report = same result
    }
    
    @staticmethod
    def get_tool_call_hash(tool_name: str, tool_args: dict) -> str:
        """
        Create unique hash for a tool call
        
        Normalizes arguments to ensure consistent hashing:
        - Sorts dict keys
        - Converts Path objects to strings  
        - Handles nested structures
        """
        # Normalize arguments for consistent hashing
        def normalize_value(val):
            if isinstance(val, Path):
                return str(val)
            elif isinstance(val, dict):
                return {k: normalize_value(v) for k, v in sorted(val.items())}
            elif isinstance(val, (list, tuple)):
                return [normalize_value(v) for v in val]
            else:
                return val
        
        normalized_args = normalize_value(tool_args)
        
        # Create deterministic JSON string
        args_json = json_module.dumps(normalized_args, sort_keys=True)
        
        # Hash: tool_name + args
        hash_input = f"{tool_name}:{args_json}"
        return hashlib.md5(hash_input.encode('utf-8')).hexdigest()
    
    @staticmethod
    def should_skip_tool_call(tool_name: str, tool_args: dict, cache: Dict[str, Dict], iteration: int) -> tuple[bool, str, Optional[str]]:
        """
        Check if this tool call should be skipped (already executed)
        
        Returns:
            (should_skip, reason, cached_result)
            - should_skip: True if tool was already called
            - reason: Human-readable explanation
            - cached_result: The cached result (if should_skip=True)
        """
        call_hash = ToolCallDeduplicator.get_tool_call_hash(tool_name, tool_args)
        
        if call_hash in cache:
            cached = cache[call_hash]
            cached_iteration = cached.get('iteration', '?')
            
            # Format reason with key argument info for clarity
            key_args = ""
            if tool_name == "get_function_context" and "line_number" in tool_args:
                key_args = f" (line {tool_args['line_number']})"
            elif tool_name == "summarize_static_analysis" and "tool_name" in tool_args:
                key_args = f" ({tool_args['tool_name']})"
            elif tool_name == "find_file_path" and "filename" in tool_args:
                key_args = f" ({tool_args['filename']})"
            
            reason = f"⚠️  DUPLICATE DETECTED: {tool_name}{key_args} was already called in iteration {cached_iteration}"
            
            return True, reason, cached['result']
        
        return False, "", None
    
    @staticmethod
    def cache_tool_result(tool_name: str, tool_args: dict, result: str, cache: Dict[str, Dict], iteration: int):
        """
        Cache a tool call result for future deduplication
        """
        call_hash = ToolCallDeduplicator.get_tool_call_hash(tool_name, tool_args)
        
        cache[call_hash] = {
            'result': result,
            'iteration': iteration,
            'timestamp': datetime.now().isoformat(),
            'tool_name': tool_name,
            'args': tool_args  # Store for debugging
        }


class InvestigationKnowledgeTracker:
    """
    Layer 2: Tracks cumulative investigation knowledge
    
    Maintains a running summary of what was learned, independent of conversation history.
    This survives conversation compression and helps LLM avoid re-investigating.
    """
    
    @staticmethod
    def initialize() -> Dict:
        """Create empty knowledge structure"""
        return {
            'files_examined': {},  # file_path -> {functions_read: [], lines_examined: [], issues_found: []}
            'static_analysis_loaded': False,
            'static_tools_summarized': [],  # List of tools already summarized
            'confirmed_issues': [],
            'false_positives': [],
            'investigation_notes': [],  # Running list of key observations
            'tool_call_count': 0,
            'unique_tool_calls': 0,
            'duplicate_tool_calls': 0
        }
    
    @staticmethod
    def update_from_tool_call(knowledge: Dict, tool_name: str, tool_args: dict, result: str, was_duplicate: bool):
        """
        Extract and store learnings from a tool call
        """
        # Update metrics
        knowledge['tool_call_count'] += 1
        if was_duplicate:
            knowledge['duplicate_tool_calls'] += 1
        else:
            knowledge['unique_tool_calls'] += 1
        
        # Skip learning from duplicates (we already learned this)
        if was_duplicate:
            return
        
        # Extract learnings based on tool type
        if tool_name == "get_function_context":
            file_path = tool_args.get("file_path", "")
            line_number = tool_args.get("line_number", 0)
            
            # Extract function name from result
            import re
            func_match = re.search(r"Function '(\w+)'", result)
            function_name = func_match.group(1) if func_match else "unknown"
            
            if file_path not in knowledge['files_examined']:
                knowledge['files_examined'][file_path] = {
                    'functions_read': [],
                    'lines_examined': [],
                    'issues_found': []
                }
            
            if function_name not in knowledge['files_examined'][file_path]['functions_read']:
                knowledge['files_examined'][file_path]['functions_read'].append(function_name)
            
            if line_number not in knowledge['files_examined'][file_path]['lines_examined']:
                knowledge['files_examined'][file_path]['lines_examined'].append(line_number)
        
        elif tool_name == "summarize_static_analysis":
            knowledge['static_analysis_loaded'] = True
            static_tool = tool_args.get("tool_name", "unknown")
            if static_tool not in knowledge['static_tools_summarized']:
                knowledge['static_tools_summarized'].append(static_tool)
        
        elif tool_name == "read_code_section" or tool_name == "read_file_content":
            file_path = tool_args.get("file_path", "")
            if file_path and file_path not in knowledge['files_examined']:
                knowledge['files_examined'][file_path] = {
                    'functions_read': [],
                    'lines_examined': [],
                    'issues_found': []
                }
        
        elif tool_name == "find_file_path":
            # Track that we've located this file
            filename = tool_args.get("filename", "")
            if "Found file at:" in result:
                knowledge['investigation_notes'].append(f"Located {filename}")
    
    @staticmethod
    def create_investigation_context(knowledge: Dict) -> str:
        """
        Generate human-readable summary of investigation progress
        
        This gets injected into the LLM prompt so it can see what it already did,
        even after conversation compression removes old messages.
        """
        if not knowledge:
            return ""
        
        files_count = len(knowledge.get('files_examined', {}))
        total_functions = sum(len(f.get('functions_read', [])) for f in knowledge.get('files_examined', {}).values())
        
        context = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║  📊 INVESTIGATION PROGRESS - WHAT YOU'VE ALREADY DONE                         
╚══════════════════════════════════════════════════════════════════════════════╝

🔍 Files Examined: {files_count}
📖 Functions Analyzed: {total_functions}
🔧 Tool Calls: {knowledge.get('tool_call_count', 0)} ({knowledge.get('unique_tool_calls', 0)} unique, {knowledge.get('duplicate_tool_calls', 0)} duplicates)

"""
        
        # Add static analysis status
        if knowledge.get('static_analysis_loaded'):
            tools_summarized = ", ".join(knowledge.get('static_tools_summarized', []))
            context += f"✅ Static Analysis: ALREADY LOADED ({tools_summarized})\n"
            context += f"   ⚠️  DO NOT call summarize_static_analysis() again!\n\n"
        
        # Add files examined details
        if files_count > 0:
            context += f"📂 Files Already Examined:\n"
            for file_path, details in list(knowledge.get('files_examined', {}).items())[:10]:
                file_name = file_path.split('/')[-1]
                functions = details.get('functions_read', [])
                if functions:
                    context += f"   • {file_name}: {len(functions)} functions ({', '.join(functions[:3])}{'...' if len(functions) > 3 else ''})\n"
                else:
                    context += f"   • {file_name}\n"
            
            if files_count > 10:
                context += f"   ... and {files_count - 10} more files\n"
            
            context += f"\n   ⚠️  DO NOT re-read these files/functions unless absolutely necessary!\n\n"
        
        # Add investigation guidance
        context += f"""
💡 NEXT STEPS:
   - Focus on NEW areas not yet investigated
   - If you've examined everything, conclude your investigation
   - Verify findings before reporting as vulnerabilities

╚══════════════════════════════════════════════════════════════════════════════╝
"""
        
        return context


# ============================================================================
# LangChain Tools
# ============================================================================

@tool
def search_codebase_pattern(pattern: str, file_path: str) -> str:
    """
    Search for security-related patterns in code.
    
    Args:
        pattern: Regex pattern to search for
        file_path: Path to file or directory
    
    Returns:
        Matching lines with context
    """
    try:
        import platform
        
        if platform.system() == "Windows":
            # Windows: Use PowerShell Select-String
            ps_command = f"""
                Get-ChildItem -Path '{file_path}' -Recurse -Include *.c,*.cpp,*.h,*.hpp -File -ErrorAction SilentlyContinue |
                Select-String -Pattern '{pattern}' -AllMatches |
                ForEach-Object {{ "$($_.Path):$($_.LineNumber):$($_.Line)" }}
            """
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=60
            )
        else:
            # Unix/Linux/Mac: Use grep
            cmd = ["grep", "-rn", "-E", pattern, file_path]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True
            )
        return result.stdout if result.stdout else "No matches found"
    except Exception as e:
        return f"Error: {str(e)}"


@tool
def read_file_content(file_path: str, start_line: int = 1, end_line: int = None) -> str:
    """
    Read content from a file.
    
    Args:
        file_path: Path to the file
        start_line: Starting line number (1-indexed)
        end_line: Ending line number (inclusive)
    
    Returns:
        File content
    """
    try:
        with open(file_path, 'r') as f:
            lines = f.readlines()
            if end_line is None:
                end_line = len(lines)
            content = ''.join(lines[start_line-1:end_line])
            return content
    except Exception as e:
        return f"Error reading file: {str(e)}"


# ============================================================================
# 🆕 ENHANCED TOOLS FROM AGENTIC ANALYZER (Best of Both Worlds)
# ============================================================================

@tool
def search_vulnerability_patterns(pattern_type: str, directory: str = "", max_results: int = 10) -> str:
    """
    Search for specific vulnerability patterns in the codebase.
    
    Args:
        pattern_type: Type of vulnerability to search for. Options:
                     'buffer_overflow', 'integer_overflow', 'use_after_free',
                     'command_injection', 'format_string', 'race_condition',
                     'sql_injection', 'path_traversal', 'hardcoded_secrets'
        directory: Directory to search in (default: current analysis directory)
        max_results: Maximum number of results to return (default: 10)
    
    Returns:
        Found instances with file, line, and code snippet
    """
    
    # Vulnerability pattern database
    patterns = {
        'buffer_overflow': [
            r'strcpy\s*\(',
            r'strcat\s*\(',
            r'gets\s*\(',
            r'sprintf\s*\([^,]+,[^,]+[^)]',
            r'vsprintf\s*\('
        ],
        'integer_overflow': [
            r'malloc\s*\([^)]*\*[^)]*\)',
            r'calloc\s*\([^)]*\*[^)]*\)',
            r'realloc\s*\([^)]*\+[^)]*\)'
        ],
        'use_after_free': [
            r'free\s*\([^)]+\).*\n.*\1',
            r'delete\s+(\w+).*\n.*\1'
        ],
        'command_injection': [
            r'system\s*\([^"]+\)',
            r'popen\s*\([^"]+\)',
            r'exec[lv]?p?\s*\('
        ],
        'format_string': [
            r'printf\s*\([^"\']+\)',
            r'fprintf\s*\([^,]+,[^"\']+\)',
            r'sprintf\s*\([^,]+,[^"\']+\)'
        ],
        'race_condition': [
            r'access\s*\([^)]+\).*open\s*\(',
            r'stat\s*\([^)]+\).*open\s*\('
        ],
        'sql_injection': [
            r'sprintf.*SELECT.*%s',
            r'snprintf.*INSERT.*%s'
        ],
        'path_traversal': [
            r'\.\./',
            r'fopen\s*\([^)]*getenv',
            r'open\s*\([^)]*argv'
        ],
        'hardcoded_secrets': [
            r'password\s*=\s*"[^"]+',
            r'api_key\s*=\s*"[^"]+',
            r'secret\s*=\s*"[^"]+'
        ]
    }
    
    if pattern_type not in patterns:
        return f"Unknown pattern type. Available: {', '.join(patterns.keys())}"
    
    search_patterns = patterns[pattern_type]
    results = []
    search_dir = Path(directory) if directory else Path.cwd()
    
    # Search in C/C++ files
    for ext in ['*.c', '*.cpp', '*.cc', '*.cxx', '*.h', '*.hpp']:
        for file_path in search_dir.rglob(ext):
            try:
                with open(file_path, 'r', errors='ignore') as f:
                    lines = f.readlines()
                    
                for i, line in enumerate(lines):
                    for pattern in search_patterns:
                        if re.search(pattern, line):
                            # Get context (3 lines before and after)
                            start = max(0, i - 3)
                            end = min(len(lines), i + 4)
                            context = ''.join(lines[start:end])
                            
                            results.append({
                                'file': str(file_path.relative_to(search_dir)),
                                'line': i + 1,
                                'pattern': pattern_type,
                                'match': line.strip(),
                                'context': context[:500]  # Limit context size
                            })
                            
                            if len(results) >= max_results:
                                break
                
                if len(results) >= max_results:
                    break
                    
            except Exception as e:
                continue
    
    if not results:
        return f"No {pattern_type} patterns found in {directory or 'current directory'}"
    
    # Format results
    output = f"Found {len(results)} potential {pattern_type} vulnerabilities:\n\n"
    for r in results:
        output += f"📍 {r['file']}:{r['line']}\n"
        output += f"   Match: {r['match'][:100]}\n"
        output += f"   Context:\n{r['context']}\n\n"
    
    return output[:3000]  # Limit response size


@tool
def read_code_section(file_path: str, start_line: int, end_line: int) -> str:
    """
    Read a specific section of code from a file with context.
    
    Args:
        file_path: Path to the source file
        start_line: Starting line number (1-indexed)
        end_line: Ending line number (inclusive)
    
    Returns:
        The requested code section with line numbers
    
    IMPORTANT: Always read at least 10-20 lines of context around the target line.
    DO NOT read single lines (start_line == end_line). Instead, read a range:
    - Example: To investigate line 470, use start_line=460, end_line=480
    - This provides necessary context to understand the code
    """
    try:
        with open(file_path, 'r', errors='ignore') as f:
            lines = f.readlines()
        
        # Warn if single line (bad practice)
        if start_line == end_line:
            warning = f"⚠️  WARNING: Reading only 1 line (line {start_line}). Consider reading a range for better context (e.g., {max(1, start_line-10)}-{start_line+10}).\n\n"
        else:
            warning = ""
        
        start_idx = max(0, start_line - 1)
        end_idx = min(len(lines), end_line)
        
        result = warning + f"📄 {file_path} (lines {start_line}-{end_line}):\n\n"
        for i in range(start_idx, end_idx):
            result += f"{i+1:4d}: {lines[i]}"
        
        # Allow ~400-500 lines of code (increased from 2000 to prevent fragmented reads)
        if len(result) > 20000:
            return result[:20000] + f"\n\n... [Output truncated at 20KB. Requested lines {start_line}-{end_line}, showing first ~400 lines]"
        return result
    except Exception as e:
        return f"Error reading {file_path}: {e}"


@tool
def analyze_data_flow(file_path: str, variable_name: str, line_number: int) -> str:
    """
    Analyze data flow for a specific variable around a given line.
    
    Args:
        file_path: Path to the source file
        variable_name: Variable to track
        line_number: Line number to analyze around
    
    Returns:
        Data flow analysis showing where the variable comes from and goes to
    """
    try:
        with open(file_path, 'r', errors='ignore') as f:
            lines = f.readlines()
        
        # Search window (50 lines before and after)
        start = max(0, line_number - 50)
        end = min(len(lines), line_number + 50)
        
        flow = []
        
        # Track assignments
        for i in range(start, end):
            line = lines[i]
            
            # Variable assignment
            if re.search(rf'\b{re.escape(variable_name)}\s*=', line):
                flow.append(f"Line {i+1}: ASSIGNED - {line.strip()}")
            
            # Variable used in function call
            elif re.search(rf'\w+\s*\([^)]*\b{re.escape(variable_name)}\b', line):
                flow.append(f"Line {i+1}: USED IN CALL - {line.strip()}")
            
            # Variable dereferenced
            elif re.search(rf'\*{re.escape(variable_name)}\b|\b{re.escape(variable_name)}->', line):
                flow.append(f"Line {i+1}: DEREFERENCED - {line.strip()}")
            
            # Variable in condition
            elif re.search(rf'if\s*\([^)]*\b{re.escape(variable_name)}\b', line):
                flow.append(f"Line {i+1}: CHECKED - {line.strip()}")
            
            # Variable freed
            elif re.search(rf'free\s*\(\s*{re.escape(variable_name)}\s*\)', line):
                flow.append(f"Line {i+1}: FREED - {line.strip()}")
        
        if not flow:
            return f"No data flow found for variable '{variable_name}' around line {line_number}"
        
        result = f"Data flow for '{variable_name}' in {file_path}:\n\n"
        for item in flow[:20]:  # Limit to 20 items
            result += f"  {item}\n"
        
        return result
        
    except Exception as e:
        return f"Error analyzing data flow: {e}"


@tool
def check_bounds_validation(file_path: str, line_number: int) -> str:
    """
    Check if there's proper bounds validation around a specific line.
    
    Args:
        file_path: Path to the source file
        line_number: Line number to check around
    
    Returns:
        Analysis of bounds checking and validation found
    """
    try:
        with open(file_path, 'r', errors='ignore') as f:
            lines = f.readlines()
        
        # Check 10 lines before for validation
        start = max(0, line_number - 10)
        end = min(len(lines), line_number + 5)
        
        validations = []
        
        for i in range(start, end):
            line = lines[i]
            
            # Length checks
            if re.search(r'if\s*\([^)]*\b(len|length|size|strlen)\b[^)]*[<>=]', line):
                validations.append(f"Line {i+1}: LENGTH CHECK - {line.strip()}")
            
            # Null checks
            if re.search(r'if\s*\([^)]*!=\s*NULL|if\s*\([^)]*==\s*NULL', line):
                validations.append(f"Line {i+1}: NULL CHECK - {line.strip()}")
            
            # Sizeof checks
            if re.search(r'sizeof\s*\(', line):
                validations.append(f"Line {i+1}: SIZEOF USED - {line.strip()}")
            
            # Safe functions
            safe_functions = ['strncpy', 'strncat', 'snprintf', 'fgets', 'memcpy_s']
            for func in safe_functions:
                if func in line:
                    validations.append(f"Line {i+1}: SAFE FUNCTION - {line.strip()}")
        
        if not validations:
            return f"⚠️ NO VALIDATION FOUND around line {line_number} in {file_path}"
        
        result = f"✅ Validation checks found:\n\n"
        for v in validations:
            result += f"  {v}\n"
        
        return result
        
    except Exception as e:
        return f"Error checking bounds: {e}"


@tool
def get_function_context(file_path: str, line_number: int) -> str:
    """
    Get the COMPLETE function that contains a specific line - from start to end.
    
    This tool automatically finds function boundaries and returns the ENTIRE function,
    providing full context for understanding vulnerabilities.
    
    For header files (.h) or when no function is found, returns 61-line context window
    (30 lines before + target line + 30 lines after).
    
    Args:
        file_path: Path to the source file
        line_number: Line number within the function (any line inside the function)
    
    Returns:
        The complete function code with line numbers, function name, and size info
        OR context window for header files / non-function contexts
    
    WHY USE THIS TOOL:
    - Sees ALL function parameters and their validation
    - Sees ALL variable initializations and error handling
    - Sees complete data flow from entry to exit
    - Better than read_code_section for vulnerability analysis
    
    WHEN TO USE:
    - Investigating a vulnerability at a specific line
    - Understanding complete function logic and flow
    - Checking if validation exists anywhere in the function
    """
    try:
        with open(file_path, 'r', errors='ignore') as f:
            lines = f.readlines()
        
        if line_number < 1 or line_number > len(lines):
            return f"Error: Line {line_number} out of range (file has {len(lines)} lines)"
        
        # Check if this is a header file
        is_header_file = file_path.endswith('.h') or file_path.endswith('.hpp')
        
        # Enhanced function detection: search up to 500 lines back
        func_start = line_number - 1
        func_end = line_number
        func_name = "unknown"
        brace_count = 0
        found_function = False
        
        # Find function start by looking for function signature patterns
        # Matches: return_type function_name(...) { or static/inline variants
        # IMPORTANT: We need to find the function that CONTAINS the target line
        candidates = []  # Store all potential function starts
        
        for i in range(line_number - 1, max(0, line_number - 500), -1):
            line = lines[i]
            # Match function declarations with opening brace
            if re.match(r'^(?:static\s+)?(?:inline\s+)?[a-zA-Z_][\w\s\*]+\s+\w+\s*\([^)]*\)\s*{?', line):
                # Extract function name
                match = re.search(r'\b(\w+)\s*\(', line)
                if match:
                    candidates.append((i, match.group(1)))
            # Also check line above for multi-line signatures
            elif i > 0 and '{' in line and re.match(r'^(?:static\s+)?(?:inline\s+)?[a-zA-Z_][\w\s\*]+\s+\w+\s*\([^)]*\)', lines[i-1]):
                match = re.search(r'\b(\w+)\s*\(', lines[i-1])
                if match:
                    candidates.append((i - 1, match.group(1)))
        
        # Now verify which candidate actually contains the target line
        # by finding the end of each candidate function
        for candidate_start, candidate_name in candidates:
            # Find the end of this candidate function by counting braces
            temp_brace_count = 0
            temp_in_function = False
            candidate_end = candidate_start
            
            for i in range(candidate_start, min(len(lines), candidate_start + 1000)):
                if '{' in lines[i]:
                    temp_brace_count += lines[i].count('{')
                    temp_in_function = True
                if '}' in lines[i]:
                    temp_brace_count -= lines[i].count('}')
                
                if temp_in_function and temp_brace_count == 0:
                    candidate_end = i + 1
                    break
            
            # Check if target line is inside this function
            if candidate_start < line_number - 1 < candidate_end:
                func_start = candidate_start
                func_end = candidate_end
                func_name = candidate_name
                found_function = True
                break  # Found the correct function!
        
        # If no function found or header file, return context window
        if not found_function or is_header_file:
            # Return 30 lines before + target + 30 lines after = 61 lines total
            context_before = 30
            context_after = 30
            
            start_line = max(0, line_number - 1 - context_before)
            end_line = min(len(lines), line_number + context_after)
            
            # Calculate actual context provided
            actual_before = line_number - 1 - start_line
            actual_after = end_line - line_number
            
            result = f"📄 Context window for {file_path}\n"
            result += f"   Target line: {line_number} (marked with →)\n"
            result += f"   Showing lines {start_line + 1}-{end_line} ({end_line - start_line} lines total)\n"
            result += f"   Context: {actual_before} lines BEFORE + target + {actual_after} lines AFTER\n"
            if is_header_file:
                result += f"   ⚠️ Header file - returning context window (no function search)\n"
            else:
                result += f"   ⚠️ No function found - returning context window\n"
            result += f"   ✅ COMPLETE CONTEXT: All available surrounding lines included\n\n"
            
            for i in range(start_line, end_line):
                marker = " → " if i == line_number - 1 else "   "
                result += f"{marker}{i+1:4d}: {lines[i]}"
            
            return result
        
        # Function end was already found during candidate verification
        # No need to search again - func_end is already set correctly
        
        # Calculate function size
        func_size = func_end - func_start
        
        # Build result with metadata
        result = f"📄 Function '{func_name}' in {file_path}\n"
        result += f"   Lines: {func_start + 1}-{func_end} ({func_size} lines total)\n"
        result += f"   Target line {line_number} is at offset {line_number - func_start - 1} from function start\n"
        result += f"   ✅ COMPLETE FUNCTION: All {func_size} lines from function start to end included\n\n"
        
        # Return COMPLETE function (no truncation up to 500 lines, then warn)
        if func_size <= 500:
            # Return entire function
            for i in range(func_start, func_end):
                result += f"{i+1:4d}: {lines[i]}"
        else:
            # Very large function - return with warning but still show all
            result += f"⚠️ WARNING: Large function ({func_size} lines)\n"
            result += f"   Still showing ALL {func_size} lines for complete analysis\n\n"
            for i in range(func_start, func_end):
                result += f"{i+1:4d}: {lines[i]}"
        
        # Limit output to 50KB (roughly 1000 lines with context) - increased to show complete functions
        if len(result) > 50000:
            result = result[:50000] + f"\n\n... [Output truncated at 50KB. Function '{func_name}' has {func_size} lines total. Showing first ~1000 lines]"
        
        return result
        
    except Exception as e:
        return f"Error getting function context: {e}"


@tool
def find_file_path(filename: str, repo_path: str = "") -> str:
    """
    Find the full path of a file in the repository by searching for it.
    
    This tool searches the entire repository to find where a specific file is located.
    Use this when static analysis reports show relative paths like "/src/sigma_utils.c"
    and you need to find the actual full path in the repository.
    
    Args:
        filename: Name of the file to search for (e.g., "sigma_utils.c" or "/fw/src/os/main.c")
        repo_path: Optional repository root path (will use state if not provided)
    
    Returns:
        Full absolute path to the file, or error message if not found
    
    Examples:
        find_file_path("sigma_utils.c") -> "/home/user/repo/fw/src/os/servers/sigma/sigma_utils.c"
        find_file_path("/fw/src/os/servers/pm/main.c") -> "E:\\GIT\\repo\\fw\\src\\os\\servers\\pm\\main.c"
    """
    try:
        # Use provided repo_path or get from current working state
        if not repo_path:
            # This will be set by the vulnerability_analysis_node
            repo_path = str(Path.cwd().parent / "firmware.security.cse.main")
        
        repo_path = Path(repo_path).expanduser().resolve()
        
        # IMPORTANT: Always search from the root of the repo, not a subdirectory
        # If repo_path contains subdirectories like fw\src, go up to find the actual root
        # Look for common repo root indicators
        original_repo_path = repo_path
        while repo_path.parent != repo_path:  # Not at filesystem root
            # Check if this looks like a repo root (has .git, fw folder, etc.)
            if (repo_path / ".git").exists() or (repo_path / "fw").exists():
                break
            # Check if parent might be the repo root
            parent = repo_path.parent
            if (parent / ".git").exists() or (parent / "fw").exists():
                repo_path = parent
                break
            repo_path = parent
        
        if not repo_path.exists():
            return f"❌ Repository path does not exist: {repo_path}"
        
        # ========================================================================
        # FIRST: Try direct path construction from Coverity-style paths
        # Coverity paths often look like: /fw/src/os/servers/pm/main.c
        #                             or: /csxe/fw/src/apps/...
        # ========================================================================
        if filename.startswith('/') or filename.startswith('\\'):
            # Normalize the path (convert / to OS separator)
            normalized_path = filename.replace('/', os.sep).replace('\\', os.sep)
            # Remove leading separator
            normalized_path = normalized_path.lstrip(os.sep)
            
            # Try different path prefixes that might be stripped from Coverity
            path_prefixes = [
                '',           # Direct: repo/fw/src/...
                'csxe',       # Coverity might prepend /csxe/
            ]
            
            for prefix in path_prefixes:
                if prefix:
                    # Remove prefix if it exists at the start of the path
                    if normalized_path.startswith(prefix + os.sep):
                        test_path = normalized_path[len(prefix)+1:]
                    else:
                        continue
                else:
                    test_path = normalized_path
                
                full_path = repo_path / test_path
                if full_path.exists():
                    logger.info(f"✅ Found file directly at: {full_path}")
                    return f"✅ Found file at: {full_path}"
            
            # Also try the full path as-is without the leading slash
            full_path = repo_path / normalized_path
            if full_path.exists():
                logger.info(f"✅ Found file directly at: {full_path}")
                return f"✅ Found file at: {full_path}"
            
            # Try removing common Coverity path prefixes
            coverity_prefixes = ['/csxe/', '/csxe\\', '\\csxe\\', 'csxe/']
            for cov_prefix in coverity_prefixes:
                if filename.lower().startswith(cov_prefix.lower()):
                    stripped = filename[len(cov_prefix):]
                    stripped = stripped.replace('/', os.sep).replace('\\', os.sep)
                    full_path = repo_path / stripped
                    if full_path.exists():
                        logger.info(f"✅ Found file at: {full_path} (after removing Coverity prefix)")
                        return f"✅ Found file at: {full_path}"
            
            logger.info(f"🔍 Direct path construction failed, falling back to search...")
        
        # Extract just the filename (no directory components)
        base_filename = Path(filename).name
        
        logger.info(f"🔍 Searching for '{base_filename}' in {repo_path}...")
        
        import subprocess
        import platform
        
        def search_for_file(search_filename: str) -> list:
            """Helper to search for a specific filename"""
            if platform.system() == "Windows":
                try:
                    result = subprocess.run(
                        ["powershell", "-Command", 
                         f"Get-ChildItem -Path '{repo_path}' -Recurse -Filter '{search_filename}' -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName"],
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                except FileNotFoundError:
                    result = subprocess.run(
                        f'dir /s /b "{repo_path}\\{search_filename}"',
                        capture_output=True,
                        text=True,
                        timeout=120,
                        shell=True
                    )
            else:
                result = subprocess.run(
                    ["find", str(repo_path), "-type", "f", "-name", search_filename],
                    capture_output=True,
                    text=True,
                    timeout=120
                )
            
            if result.returncode != 0 and result.stderr.strip():
                return []
            return [line.strip() for line in result.stdout.split('\n') if line.strip()]
        
        # First, try exact match
        matches = search_for_file(base_filename)
        
        # If no matches, try fuzzy matching with common variations
        if not matches:
            # Generate filename variations to try
            variations = []
            name_without_ext = Path(base_filename).stem
            ext = Path(base_filename).suffix
            
            # Try with/without underscores
            if '_' in name_without_ext:
                variations.append(name_without_ext.replace('_', '') + ext)
            else:
                # Try adding underscores at common positions (before lowercase after uppercase)
                import re
                with_underscores = re.sub(r'([a-z])([A-Z])', r'\1_\2', name_without_ext).lower()
                if with_underscores != name_without_ext.lower():
                    variations.append(with_underscores + ext)
                # Also try snake_case version
                snake_case = re.sub(r'([A-Z])', r'_\1', name_without_ext).lower().lstrip('_')
                if snake_case != name_without_ext.lower():
                    variations.append(snake_case + ext)
            
            # Try with/without hyphens
            if '-' in name_without_ext:
                variations.append(name_without_ext.replace('-', '_') + ext)
                variations.append(name_without_ext.replace('-', '') + ext)
            
            # Try case variations
            variations.append(base_filename.lower())
            variations.append(base_filename.upper())
            
            # Remove duplicates
            variations = list(set(v for v in variations if v != base_filename))
            
            logger.info(f"🔍 Trying filename variations: {variations}")
            
            for variation in variations:
                matches = search_for_file(variation)
                if matches:
                    logger.info(f"✅ Found with variation '{variation}'")
                    break
        
        # If still no matches, try wildcard search
        if not matches:
            # Try partial match with wildcards
            partial_name = base_filename.replace('.', '*.')
            if platform.system() == "Windows":
                # Use wildcard pattern
                wildcard_pattern = f"*{Path(base_filename).stem}*{Path(base_filename).suffix}"
                try:
                    result = subprocess.run(
                        ["powershell", "-Command", 
                         f"Get-ChildItem -Path '{repo_path}' -Recurse -Filter '{wildcard_pattern}' -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName"],
                        capture_output=True,
                        text=True,
                        timeout=120
                    )
                    matches = [line.strip() for line in result.stdout.split('\n') if line.strip()]
                except:
                    pass
        
        if not matches:
            return f"❌ File '{base_filename}' not found in repository {repo_path}\n💡 Searched from repo root: {repo_path}\n💡 Original path provided: {original_repo_path}\n💡 Try checking the exact filename spelling (underscores, hyphens, case)"
        
        if len(matches) == 1:
            logger.info(f"✅ Found: {matches[0]}")
            return f"✅ Found file at: {matches[0]}"
        
        # Multiple matches - return all with preference indication
        result_str = f"⚠️ Found {len(matches)} files matching '{base_filename}':\n\n"
        for i, match in enumerate(matches[:10], 1):  # Limit to first 10
            result_str += f"{i}. {match}\n"
        
        if len(matches) > 10:
            result_str += f"\n... and {len(matches) - 10} more matches\n"
        
        result_str += f"\n💡 Use the most relevant path based on the static analysis context."
        
        logger.info(f"⚠️ Found {len(matches)} matches for '{base_filename}'")
        return result_str
        
    except subprocess.TimeoutExpired:
        return f"❌ Search timed out after 60 seconds"
    except Exception as e:
        logger.error(f"❌ Error finding file: {e}")
        return f"❌ Error searching for file '{filename}': {e}"


# ============================================================================
# 🆕 PHASE 1: INTER-PROCEDURAL ANALYSIS TOOLS
# ============================================================================

@tool
def find_function_callers(function_name: str, repo_path: str = "") -> str:
    """
    🆕 CRITICAL TOOL: Find all locations where a function is called.
    
    This is ESSENTIAL for inter-procedural analysis and detecting false positives!
    
    WHY THIS TOOL EXISTS:
    - Static analyzers often flag "null dereference before check" in functions
    - But if ALL callers validate parameters first, it's a FALSE POSITIVE!
    - This tool finds all callers so you can check their validation logic
    
    WHEN TO USE:
    - Investigating null pointer dereference issues
    - Function appears to use unvalidated parameters
    - Checking if callers establish preconditions/contracts
    
    EXAMPLE USE CASE:
    ```
    Finding: function foo() dereferences ptr without checking null
    Step 1: find_function_callers("foo")
           → Found 3 callers: bar(), baz(), qux()
    Step 2: get_function_context() for each caller
           → Check if they validate ptr before calling foo()
    Step 3: Verdict
           → If ALL callers validate: FALSE POSITIVE (contract fulfilled by callers)
           → If SOME/NO callers validate: TRUE POSITIVE (real vulnerability)
    ```
    
    Args:
        function_name: Name of function to find callers for (e.g., 'hdcp_get_srm_status')
        repo_path: Root path to search (default: current directory)
    
    Returns:
        List of call sites with file paths, line numbers, and context snippets
    """
    try:
        if not repo_path:
            repo_path = Path.cwd()
        else:
            repo_path = Path(repo_path).expanduser().resolve()
        
        logger.info(f"🔍 Finding callers of '{function_name}' in {repo_path}")
        
        import platform
        
        # Use platform-appropriate search command
        if platform.system() == "Windows":
            # Windows: Use PowerShell Select-String (like grep)
            # Search for function calls in C/C++ files
            ps_command = f"""
                Get-ChildItem -Path '{repo_path}' -Recurse -Include *.c,*.cpp -File -ErrorAction SilentlyContinue | 
                Select-String -Pattern '\\b{function_name}\\s*\\(' -AllMatches |
                ForEach-Object {{ "$($_.Path):$($_.LineNumber):$($_.Line)" }}
            """
            result = subprocess.run(
                ["powershell", "-Command", ps_command],
                capture_output=True,
                text=True,
                timeout=60
            )
        else:
            # Unix/Linux/Mac: Use grep
            cmd = [
                "grep",
                "-rn",  # recursive + line numbers
                "--include=*.c",  # Only C files (where calls happen)
                "--include=*.cpp",
                "-E",  # Extended regex
                rf'\b{function_name}\s*\(',  # Match function calls
                str(repo_path)
            ]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
        
        if result.returncode != 0 or not result.stdout.strip():
            return f"❌ No callers found for function '{function_name}'"
        
        # Parse results
        lines = result.stdout.strip().split('\n')
        callers = []
        
        for line in lines:
            # Format: /path/to/file.c:123: code context
            parts = line.split(':', 2)
            if len(parts) >= 3:
                file_path = parts[0]
                line_num = parts[1]
                code_context = parts[2].strip()
                
                # Filter out likely false positives
                # Skip if it's a function definition (contains '{')
                if '{' in code_context:
                    continue
                    
                # Skip if it's a comment
                if code_context.strip().startswith('//') or code_context.strip().startswith('/*'):
                    continue
                
                # Skip if it's the function definition itself (check for return type patterns)
                if re.match(r'^\s*(static\s+)?(inline\s+)?[a-zA-Z_][\w\*\s]+\s+' + re.escape(function_name) + r'\s*\(', code_context):
                    continue
                
                callers.append({
                    'file': file_path,
                    'line': int(line_num),
                    'context': code_context
                })
        
        if not callers:
            return f"❌ No callers found for function '{function_name}' (found {len(lines)} lines but all were definitions/comments)"
        
        # Format output
        result = f"✅ Found {len(callers)} call site(s) for '{function_name}':\n\n"
        
        for idx, caller in enumerate(callers, 1):
            result += f"  {idx}. {caller['file']}:{caller['line']}\n"
            result += f"     Code: {caller['context']}\n\n"
        
        result += f"\n💡 NEXT STEPS:\n"
        result += f"   1. For each caller, use get_function_context(file, line) to see complete caller function\n"
        result += f"   2. Check if callers validate parameters BEFORE calling {function_name}()\n"
        result += f"   3. Verdict:\n"
        result += f"      - ALL callers validate → FALSE POSITIVE (caller contract)\n"
        result += f"      - SOME/NO callers validate → TRUE POSITIVE (real bug)\n"
        
        return result
        
    except subprocess.TimeoutExpired:
        return f"❌ Search timed out after 60 seconds"
    except Exception as e:
        return f"Error finding callers: {e}"


@tool
def check_caller_validation(function_name: str, parameter_name: str, repo_path: str = "") -> str:
    """
    🆕 ADVANCED TOOL: Automatically check if callers validate a parameter before calling function.
    
    This tool combines find_function_callers() + get_function_context() + validation analysis
    to give you a direct answer: "Do callers validate this parameter?"
    
    PERFECT FOR: Quick assessment of false positives without manual analysis
    
    Args:
        function_name: Function to analyze (e.g., 'hdcp_get_srm_status')
        parameter_name: Parameter to check for validation (e.g., 'cmd_data')
        repo_path: Root path to search
    
    Returns:
        Summary of how many callers validate the parameter, with verdict
    """
    try:
        # Step 1: Find all callers
        callers_result = find_function_callers(function_name, repo_path)
        
        if "No callers found" in callers_result:
            return f"❌ Cannot assess: {callers_result}"
        
        # Parse caller information
        callers = []
        for line in callers_result.split('\n'):
            # Look for numbered lines like "1. /path/file.c:123"
            match = re.search(r'^\s*\d+\.\s+([^:]+):(\d+)', line)
            if match:
                callers.append({
                    'file': match.group(1).strip(),
                    'line': int(match.group(2))
                })
        
        if not callers:
            return "❌ Could not parse caller information"
        
        # Step 2: Check each caller for validation
        validation_results = []
        
        for caller in callers[:5]:  # Limit to first 5 callers for performance
            try:
                # Get full caller function context
                context_result = get_function_context.invoke({
                    'file_path': caller['file'],
                    'line_number': caller['line']
                })
                
                # Check if validation exists in caller
                # Look for patterns like:
                # - if (!parameter_name) return;
                # - if (parameter_name == NULL) { ... }
                # - assert(parameter_name)
                has_validation = False
                
                validation_patterns = [
                    rf'if\s*\(\s*!{re.escape(parameter_name)}\s*\)',
                    rf'if\s*\(\s*{re.escape(parameter_name)}\s*==\s*NULL\s*\)',
                    rf'if\s*\(\s*NULL\s*==\s*{re.escape(parameter_name)}\s*\)',
                    rf'assert\s*\(\s*{re.escape(parameter_name)}\s*\)',
                ]
                
                for pattern in validation_patterns:
                    if re.search(pattern, str(context_result)):
                        has_validation = True
                        break
                
                validation_results.append({
                    'caller': f"{caller['file']}:{caller['line']}",
                    'validates': has_validation
                })
                
            except Exception as e:
                validation_results.append({
                    'caller': f"{caller['file']}:{caller['line']}",
                    'validates': None,
                    'error': str(e)
                })
        
        # Step 3: Generate verdict
        total_checked = len(validation_results)
        with_validation = sum(1 for r in validation_results if r['validates'] is True)
        without_validation = sum(1 for r in validation_results if r['validates'] is False)
        errors = sum(1 for r in validation_results if r['validates'] is None)
        
        result = f"📊 CALLER VALIDATION ANALYSIS FOR '{function_name}' PARAMETER '{parameter_name}'\n\n"
        result += f"Callers checked: {total_checked}/{len(callers)}\n"
        result += f"  ✅ With validation: {with_validation}\n"
        result += f"  ❌ Without validation: {without_validation}\n"
        result += f"  ⚠️  Errors: {errors}\n\n"
        
        result += "Details:\n"
        for idx, vr in enumerate(validation_results, 1):
            status = "✅ VALIDATES" if vr['validates'] else ("❌ NO VALIDATION" if vr['validates'] is False else "⚠️ ERROR")
            result += f"  {idx}. {vr['caller']}: {status}\n"
            if 'error' in vr:
                result += f"      Error: {vr['error']}\n"
        
        result += f"\n🎯 VERDICT:\n"
        if with_validation == total_checked and total_checked > 0:
            result += f"   ✅ FALSE POSITIVE - ALL checked callers validate '{parameter_name}'\n"
            result += f"      The function has an implicit contract: callers must validate before calling.\n"
        elif without_validation > 0:
            result += f"   ⚠️  TRUE POSITIVE - {without_validation}/{total_checked} callers DON'T validate '{parameter_name}'\n"
            result += f"      This is a real vulnerability path.\n"
        else:
            result += f"   ⚠️  UNCERTAIN - Could not determine validation status\n"
        
        return result
        
    except Exception as e:
        return f"Error in caller validation analysis: {e}"


# ============================================================================
# LangGraph Workflow Nodes
# ============================================================================

# ============================================================================
# 🆕 FINDING TRACKER - State Management for Systematic Investigation
# ============================================================================

class FindingTracker:
    """
    Tracks investigation progress for each finding from static analysis.
    Prevents re-investigation and provides clear termination condition.
    
    Each finding has a lifecycle: TODO → IN_PROGRESS → COMPLETED
    
    Exit condition: All findings have status = COMPLETED
    """
    
    def __init__(self):
        self.findings = []  # List of finding dictionaries
        
    def add_finding(self, finding_id: str, file: str, line: int, 
                   finding_type: str, severity: str, tool: str):
        """Add a finding to track"""
        self.findings.append({
            'id': finding_id,  # e.g., "cppcheck_1"
            'file': file,
            'line': line,
            'type': finding_type,
            'severity': severity,
            'tool': tool,
            'status': 'TODO',  # TODO | IN_PROGRESS | COMPLETED
            'verdict': None,   # Will be: REAL_VULNERABILITY | FALSE_POSITIVE | INCOMPLETE
            'evidence': None,  # Evidence collected during investigation
            'reasoning': None,  # LLM's reasoning for the verdict
            'full_details': None  # Full vulnerability details from MD parsing
        })
    
    def get_next_finding(self):
        """Get next TODO finding, returns None if all done"""
        for finding in self.findings:
            if finding['status'] == 'TODO':
                return finding
        return None  # All done!
    
    def mark_in_progress(self, finding_id: str):
        """Mark finding as being investigated"""
        for f in self.findings:
            if f['id'] == finding_id:
                f['status'] = 'IN_PROGRESS'
                break
    
    def mark_completed(self, finding_id: str, verdict: str, reasoning: str = "", evidence: str = ""):
        """Mark finding as completed with verdict"""
        for f in self.findings:
            if f['id'] == finding_id:
                f['status'] = 'COMPLETED'
                f['verdict'] = verdict
                f['reasoning'] = reasoning
                f['evidence'] = evidence
                break
    
    def get_progress_summary(self):
        """Get current progress statistics"""
        total = len(self.findings)
        completed = sum(1 for f in self.findings if f['status'] == 'COMPLETED')
        in_progress = sum(1 for f in self.findings if f['status'] == 'IN_PROGRESS')
        todo = sum(1 for f in self.findings if f['status'] == 'TODO')
        
        return {
            'total': total,
            'completed': completed,
            'in_progress': in_progress,
            'todo': todo,
            'percentage': (completed / total * 100) if total > 0 else 100
        }
    
    def is_complete(self):
        """Check if all findings are investigated"""
        return all(f['status'] == 'COMPLETED' for f in self.findings)
    
    def get_todo_summary(self):
        """Get brief summary of remaining TODO items for LLM prompt"""
        todo_findings = [f for f in self.findings if f['status'] == 'TODO']
        
        if not todo_findings:
            return "✅ ALL FINDINGS INVESTIGATED - INVESTIGATION COMPLETE!"
        
        # Show next 3 findings
        output = f"📋 REMAINING: {len(todo_findings)} findings\n"
        for idx, f in enumerate(todo_findings[:3], 1):
            output += f"  {idx}. {f['file']}:{f['line']} - {f['type']}\n"
        
        if len(todo_findings) > 3:
            output += f"  ... and {len(todo_findings) - 3} more\n"
        
        return output.strip()
    
    def get_real_vulnerabilities(self):
        """Get list of findings marked as REAL_VULNERABILITY"""
        return [f for f in self.findings if f['verdict'] == 'REAL_VULNERABILITY']
    
    def set_full_details(self, finding_id: str, details: Dict):
        """Store full vulnerability details for a finding"""
        for f in self.findings:
            if f['id'] == finding_id:
                f['full_details'] = details
                break
    
    def get_finding_by_id(self, finding_id: str):
        """Get a finding by its ID"""
        for f in self.findings:
            if f['id'] == finding_id:
                return f
        return None
    
    def iterate_findings(self):
        """Iterate over all findings (returns tuples of (id, data))"""
        for finding in self.findings:
            yield (finding['id'], finding)


# ============================================================================
# 🆕 HELPER CLASSES FROM AGENTIC ANALYZER (Best of Both Worlds)
# ============================================================================

class TokenAwareConversationManager:
    """
    Manages conversation history to prevent token overflow
    
    Uses LangChain's built-in trim_messages() for intelligent, structure-aware trimming.
    This ensures tool_calls and their responses are never separated.
    """
    
    def __init__(self, max_tokens: int = 8000, llm=None):
        self.max_tokens = max_tokens
        self.token_estimate_ratio = 4  # 1 token ≈ 4 characters (fallback estimate)
        self.llm = llm  # Optional: for accurate token counting
    
    def compress_tool_result(self, result: str, tool_name: str) -> str:
        """
        Intelligently compress tool results to save tokens
        """
        result_size = len(result)
        
        if result_size < 500:
            return result  # Small enough, keep as is
        
        # Different compression strategies based on tool
        if tool_name == "summarize_static_analysis":
            # Keep only the summary part
            lines = result.split('\n')
            compressed = '\n'.join(lines[:10])  # Keep first 10 lines
            return f"{compressed}\n\n[... {result_size} chars total, compressed to save tokens]"
        
        elif tool_name == "search_vulnerability_patterns":
            # Keep only first 3 matches
            matches = re.findall(r'📍[^📍]+', result)
            if len(matches) > 3:
                compressed = ''.join(matches[:3])
                return f"{compressed}\n\n[... {len(matches)} total matches, showing first 3]"
            return result
        
        elif tool_name in ["read_code_section", "get_function_context"]:
            # Keep first and last parts
            if result_size > 1000:
                return (f"{result[:400]}\n\n"
                       f"[... {result_size - 800} chars omitted ...]\n\n"
                       f"{result[-400:]}")
            return result
        
        elif tool_name == "read_file_content":
            # Smart detection for static analysis reports
            if "cppcheck" in result.lower() or "flawfinder" in result.lower():
                # This is a static analysis report - suggest using summarize_static_analysis instead
                return (f"⚠️  LARGE STATIC ANALYSIS REPORT ({result_size:,} chars)\n\n"
                       f"RECOMMENDATION: Use summarize_static_analysis() instead!\n"
                       f"This tool extracts only high-severity findings.\n\n"
                       f"Examples:\n"
                       f"  - summarize_static_analysis('cppcheck')\n"
                       f"  - summarize_static_analysis('flawfinder')\n\n"
                       f"Preview of first 500 chars:\n{result[:500]}\n\n"
                       f"[... {result_size - 500} chars truncated]")
            else:
                # Generic file - keep first part
                return f"{result[:500]}\n\n[... {result_size} chars total, truncated]"
        
        else:
            # Generic compression: keep first part
            return f"{result[:500]}\n\n[... {result_size} chars total, truncated]"
    
    def manage_conversation_history(self, messages: List) -> List:
        """
        Manage conversation history to prevent token overflow
        
        Uses manual implementation for guaranteed message structure preservation.
        
        CRITICAL: Must preserve message structure for Azure OpenAI API:
        - AIMessage with tool_calls MUST be followed by ALL corresponding ToolMessages
        - Cannot separate tool_calls from their results
        """
        # Manual implementation (most reliable for preserving message structure)
        total_size = sum(len(str(m.content)) for m in messages if hasattr(m, 'content'))
        estimated_tokens = total_size // self.token_estimate_ratio
        
        if estimated_tokens < self.max_tokens * 0.7:
            return messages  # Still within safe limits
        
        logger.warning(f"⚠️  Token limit approaching: {estimated_tokens} estimated tokens")
        logger.info(f"🔧 Compressing conversation history to prevent overflow...")
        
        # Find the last AIMessage with tool_calls and count its tool results
        last_tool_call_idx = -1
        tool_results_count = 0
        
        for i in range(len(messages) - 1, -1, -1):
            msg = messages[i]
            # Check if this is an AIMessage with tool_calls
            if hasattr(msg, 'tool_calls') and msg.tool_calls:
                last_tool_call_idx = i
                tool_results_count = len(msg.tool_calls)
                logger.info(f"📍 Found AIMessage with {tool_results_count} tool_calls at index {i}")
                break
        
        # Keep system message and first user message
        kept_messages = [messages[0], messages[1]]  # System and first user
        
        # Summarize middle messages
        summary = "Previous investigation showed: "
        vuln_count = 0
        
        # Analyze all messages except the system, first user, and last tool sequence
        end_idx = last_tool_call_idx if last_tool_call_idx > 0 else len(messages)
        for msg in messages[2:end_idx]:
            if hasattr(msg, 'content'):
                # Extract key findings
                if "vulnerability" in str(msg.content).lower():
                    vuln_count += 1
        
        summary += f"{vuln_count} potential issues investigated. "
        summary += "Continuing analysis..."
        
        kept_messages.append(HumanMessage(content=summary))
        
        # CRITICAL FIX: Keep AIMessage with tool_calls AND all its ToolMessage results
        if last_tool_call_idx > 0:
            # Keep: [AIMessage, ToolMessage1, ToolMessage2, ..., ToolMessageN]
            messages_to_keep = 1 + tool_results_count  # AI message + all tool results
            kept_messages.extend(messages[last_tool_call_idx:last_tool_call_idx + messages_to_keep])
            logger.info(f"✅ Preserved AIMessage + {tool_results_count} ToolMessages (total: {messages_to_keep} messages)")
        else:
            # No tool calls found - keep last 2 messages as fallback
            kept_messages.extend(messages[-2:])
        
        logger.info(f"✅ Compressed {len(messages)} messages to {len(kept_messages)} messages")
        
        return kept_messages


def parse_coverity_json_node(state: AgentState) -> AgentState:
    """
    Phase 1 (Alternative): Parse Coverity JSON file to extract vulnerability descriptions
    
    Supports multiple Coverity JSON export formats:
    
    Format 1 (Intel/Single Checker): 
        {
            "checkerName": "OVERLAPPING_COPY",
            "issueOccurrences": [
                {
                    "id": "24422162",
                    "longDescription": "...",
                    "events": [{ "main": true, "lineNumber": "526", "file": {...} }]
                }
            ]
        }
    
    Format 2 (Coverity Connect Export):
        { "issues": [...] } or { "mergedDefects": [...] }
    
    Format 3 (Direct Array):
        [{ "checker": "...", "file": "...", "line": 123 }, ...]
    """
    logger.info(f"📋 Phase 1: Parsing Coverity JSON file for vulnerabilities")
    narrative.section("Phase 1: Coverity JSON Parsing", "Extracting vulnerability information from Coverity static analysis results")
    
    if state.get("error"):
        return state
    
    try:
        coverity_json_path = Path(state["coverity_json_path"])
        
        if not coverity_json_path.exists():
            raise FileNotFoundError(f"Coverity JSON file not found: {coverity_json_path}")
        
        # Read and parse JSON
        import json as json_module
        with open(coverity_json_path, 'r', encoding='utf-8') as f:
            coverity_data = json_module.load(f)
        
        logger.info(f"📖 Read Coverity JSON: {len(str(coverity_data))} characters")
        narrative.step(f"Read Coverity JSON: {coverity_json_path.name}")
        
        vulnerabilities_list = []
        
        # Map Coverity severity to our severity levels
        severity_map = {
            'high': 'HIGH',
            'medium': 'MEDIUM', 
            'low': 'LOW',
            'critical': 'CRITICAL',
            'major': 'HIGH',
            'minor': 'LOW',
            'unspecified': 'MEDIUM',
            'security': 'HIGH',
            'quality': 'MEDIUM',
            'performance': 'LOW'
        }
        
        # Map Coverity checker types to vulnerability types
        checker_type_map = {
            'OVERLAPPING_COPY': 'Memory Corruption',
            'NULL_RETURNS': 'NULL Dereference',
            'FORWARD_NULL': 'NULL Dereference',
            'REVERSE_NULL': 'NULL Dereference',
            'BUFFER_SIZE': 'Buffer Overflow',
            'OVERRUN': 'Buffer Overflow',
            'OVERRUN_STATIC': 'Buffer Overflow',
            'OVERRUN_DYNAMIC': 'Buffer Overflow',
            'STACK_USE': 'Stack Overflow',
            'INTEGER_OVERFLOW': 'Integer Overflow',
            'TAINTED_SCALAR': 'Integer Overflow',
            'USE_AFTER_FREE': 'Use After Free',
            'DOUBLE_FREE': 'Double Free',
            'RESOURCE_LEAK': 'Resource Leak',
            'UNINIT': 'Uninitialized Variable',
            'DEADCODE': 'Dead Code',
            'CONSTANT_EXPRESSION_RESULT': 'Logic Error',
            'COPY_PASTE_ERROR': 'Logic Error',
            'MISSING_BREAK': 'Missing Break',
            'INFINITE_LOOP': 'Infinite Loop',
            'DIVIDE_BY_ZERO': 'Divide By Zero',
            'TOCTOU': 'Race Condition',
            'ATOMICITY': 'Race Condition',
            'HARDCODED_CREDENTIALS': 'Hardcoded Credentials',
            'INSECURE_RANDOM': 'Weak Cryptography',
            'WEAK_CRYPTO': 'Weak Cryptography',
            'SQL_INJECTION': 'SQL Injection',
            'COMMAND_INJECTION': 'Command Injection',
            'PATH_MANIPULATION': 'Path Traversal',
            'XSS': 'Cross-Site Scripting'
        }
        
        # ============================================================================
        # DETECT AND HANDLE DIFFERENT COVERITY JSON FORMATS
        # ============================================================================
        
        if isinstance(coverity_data, dict):
            # Format 1: Intel format with checkerName at top level and issueOccurrences array
            if 'checkerName' in coverity_data and 'issueOccurrences' in coverity_data:
                checker_name = coverity_data.get('checkerName', 'UNKNOWN')
                occurrences = coverity_data.get('issueOccurrences', [])
                
                logger.info(f"📊 Detected Intel Coverity format: checker={checker_name}, occurrences={len(occurrences)}")
                
                vuln_type = checker_type_map.get(checker_name.upper(), checker_name.replace('_', ' ').title())
                
                for occ in occurrences:
                    # Find the main event (where main=true) to get file and line
                    events = occ.get('events', [])
                    main_event = None
                    for event in events:
                        if event.get('main') == True:
                            main_event = event
                            break
                    
                    # If no main event, use the last event
                    if not main_event and events:
                        main_event = events[-1]
                    
                    # Extract file and line from main event
                    if main_event:
                        file_info = main_event.get('file', {})
                        file_path = file_info.get('filePathname', 'unknown_file.c')
                        line_number = main_event.get('lineNumber', 1)
                    else:
                        file_path = 'unknown_file.c'
                        line_number = 1
                    
                    # Get occurrence details
                    cid = occ.get('id', f"COV-{len(vulnerabilities_list)+1}")
                    long_desc = occ.get('longDescription', f"{checker_name} issue detected")
                    local_effect = occ.get('localEffect', '')
                    
                    # Combine descriptions
                    description = long_desc
                    if local_effect:
                        description = f"{long_desc} Effect: {local_effect}"
                    
                    # Build event trace for code snippet
                    event_trace = []
                    for event in events[:5]:  # First 5 events
                        evt_desc = event.get('eventDescription', '')
                        evt_line = event.get('lineNumber', '?')
                        if evt_desc:
                            event_trace.append(f"Line {evt_line}: {evt_desc[:100]}")
                    
                    vulnerabilities_list.append({
                        'id': f"CID-{cid}" if not str(cid).startswith('CID') else str(cid),
                        'file_path': file_path,
                        'line_start': int(line_number) if line_number else 1,
                        'line_end': None,
                        'function_name': None,  # Not directly available in this format
                        'vulnerability_type': vuln_type,
                        'severity': 'HIGH',  # Default for Coverity findings
                        'description': description,
                        'code_snippet': '\n'.join(event_trace) if event_trace else None,
                        'attack_scenario': None,
                        'fuzzing_focus': None,
                        'coverity_checker': checker_name,
                        'coverity_cid': cid
                    })
            
            # Format 2: Standard Coverity Connect export with issues/defects/mergedDefects array
            else:
                issues = (coverity_data.get('issues') or 
                         coverity_data.get('defects') or 
                         coverity_data.get('results') or
                         coverity_data.get('mergedDefects') or
                         coverity_data.get('rows') or [])
                
                logger.info(f"📊 Detected standard Coverity format: {len(issues)} issues")
                
                for idx, issue in enumerate(issues, 1):
                    file_path = (issue.get('file') or 
                                issue.get('filePath') or 
                                issue.get('strippedMainEventFilePathname') or
                                issue.get('mainEventFilePathname') or
                                issue.get('filePathname') or
                                'unknown_file.c')
                    
                    line_number = (issue.get('line') or 
                                  issue.get('lineNumber') or 
                                  issue.get('mainEventLineNumber') or
                                  issue.get('occurrenceLineNumber') or
                                  1)
                    
                    function_name = (issue.get('function') or 
                                    issue.get('functionName') or 
                                    issue.get('mainEventFunctionName') or
                                    issue.get('functionDisplayName') or
                                    None)
                    
                    checker = (issue.get('checker') or 
                              issue.get('checkerName') or 
                              issue.get('type') or
                              issue.get('category') or
                              'UNKNOWN')
                    
                    vuln_type = checker_type_map.get(checker.upper(), checker.replace('_', ' ').title())
                    
                    severity_raw = str(issue.get('severity') or 
                                      issue.get('impact') or 
                                      issue.get('classification') or
                                      'medium').lower()
                    severity = severity_map.get(severity_raw, 'MEDIUM')
                    
                    description = (issue.get('description') or 
                                  issue.get('longDescription') or
                                  issue.get('shortDescription') or
                                  issue.get('checkerProperties', {}).get('subcategoryLongDescription') or
                                  issue.get('displayDescription') or
                                  issue.get('message') or
                                  f"{checker} issue detected")
                    
                    cid = (issue.get('cid') or 
                          issue.get('mergeKey') or 
                          issue.get('id') or
                          f"{idx}")
                    
                    vulnerabilities_list.append({
                        'id': f"CID-{cid}" if not str(cid).startswith('CID') else str(cid),
                        'file_path': file_path,
                        'line_start': int(line_number) if line_number else 1,
                        'line_end': None,
                        'function_name': function_name,
                        'vulnerability_type': vuln_type,
                        'severity': severity,
                        'description': description,
                        'code_snippet': issue.get('snippet') or issue.get('codeSnippet'),
                        'attack_scenario': None,
                        'fuzzing_focus': None,
                        'coverity_checker': checker,
                        'coverity_cid': cid
                    })
        
        # Format 3: Direct array of issues
        elif isinstance(coverity_data, list):
            logger.info(f"📊 Detected array Coverity format: {len(coverity_data)} issues")
            
            for idx, issue in enumerate(coverity_data, 1):
                file_path = (issue.get('file') or 
                            issue.get('filePath') or 
                            'unknown_file.c')
                
                line_number = (issue.get('line') or 
                              issue.get('lineNumber') or 1)
                
                checker = (issue.get('checker') or 
                          issue.get('checkerName') or 
                          issue.get('type') or
                          'UNKNOWN')
                
                vuln_type = checker_type_map.get(checker.upper(), checker.replace('_', ' ').title())
                
                vulnerabilities_list.append({
                    'id': f"CID-{idx}",
                    'file_path': file_path,
                    'line_start': int(line_number) if line_number else 1,
                    'line_end': None,
                    'function_name': issue.get('function'),
                    'vulnerability_type': vuln_type,
                    'severity': 'MEDIUM',
                    'description': issue.get('description', f"{checker} issue"),
                    'code_snippet': None,
                    'attack_scenario': None,
                    'fuzzing_focus': None,
                    'coverity_checker': checker,
                    'coverity_cid': idx
                })
        
        logger.info(f"✅ Extracted {len(vulnerabilities_list)} vulnerabilities from Coverity JSON")
        narrative.tool_result(f"Found {len(vulnerabilities_list)} vulnerabilities", [
            f"{v.get('id', 'N/A')}: {v.get('vulnerability_type')} in {v.get('file_path')}" 
            for v in vulnerabilities_list[:5]
        ])
        
        if not vulnerabilities_list:
            logger.warning("⚠️ No vulnerabilities found in Coverity JSON")
            narrative.step("⚠️ No vulnerabilities found - check JSON format")
            state["parsed_vulnerabilities"] = []
            return state
        
        # Store parsed vulnerabilities in state
        state["parsed_vulnerabilities"] = vulnerabilities_list
        
        # Log summary
        summary_lines = []
        for i, vuln in enumerate(vulnerabilities_list[:10], 1):
            vuln_id = vuln.get('id', f'CID-{i}')
            vuln_type = vuln.get('vulnerability_type', 'Unknown')
            file_path = vuln.get('file_path', 'unknown')
            line = vuln.get('line_start', '?')
            summary_lines.append(f"  {i}. [{vuln_id}] {vuln_type} at {file_path}:{line}")
        
        if len(vulnerabilities_list) > 10:
            summary_lines.append(f"  ... and {len(vulnerabilities_list) - 10} more")
        
        logger.info("📋 Extracted vulnerabilities:\n" + "\n".join(summary_lines))
        narrative.finding(f"Extracted {len(vulnerabilities_list)} vulnerabilities for investigation")
        
    except Exception as e:
        logger.error(f"❌ Coverity JSON parsing failed: {e}", exc_info=True)
        narrative.error(f"Coverity JSON parsing failed: {e}")
        state["error"] = f"Coverity JSON parsing failed: {str(e)}"
    
    return state


def parse_md_vulnerabilities_node(state: AgentState) -> AgentState:
    """
    Phase 1: Parse MD file to extract vulnerability descriptions using LLM
    
    Uses AI to intelligently extract vulnerabilities from freeform markdown text.
    Handles various formats: tables, code blocks, narrative descriptions, etc.
    
    Extracts for each vulnerability:
    - File path (relative or absolute)
    - Line number or line range
    - Function name (if mentioned)
    - Vulnerability type/category
    - Severity level
    - Description
    - Any relevant code snippets
    
    This is the ONLY input phase - replaces all HSD/TFS/git diff logic!
    """
    logger.info(f"📄 Phase 1: Parsing MD file for vulnerabilities")
    narrative.section("Phase 1: MD File Parsing", "Using AI to extract vulnerability descriptions from markdown")
    
    if state.get("error"):
        return state
    
    try:
        md_file_path = Path(state["md_file_path"])
        
        if not md_file_path.exists():
            raise FileNotFoundError(f"MD file not found: {md_file_path}")
        
        # Read MD file content
        with open(md_file_path, 'r', encoding='utf-8') as f:
            md_content = f.read()
        
        logger.info(f"📖 Read MD file: {len(md_content)} characters")
        narrative.step(f"Read MD file: {md_file_path.name} ({len(md_content)} chars)")
        
        # Truncate if too large (keep first 100KB for LLM analysis)
        if len(md_content) > 100000:
            logger.warning(f"⚠️  MD file too large ({len(md_content)} chars), truncating to 100KB")
            md_content = md_content[:100000]
            narrative.step("⚠️  Truncated to 100KB for LLM processing", indent=1)
        
        # Create LLM for parsing
        parser_llm = create_chat_model(request_timeout=120)  # Longer timeout for parsing
        
        # Define extraction schema using Pydantic
        class ParsedVulnerability(BaseModel):
            """Single vulnerability extracted from MD file"""
            id: Optional[str] = Field(default=None, description="Vulnerability ID if mentioned (e.g., BUG-001, CVE-2024-1234)")
            file_path: str = Field(description="File path where vulnerability exists (extract from location, code blocks, or descriptions)")
            line_start: Optional[int] = Field(default=None, description="Starting line number (extract from location or line ranges like '600-640')")
            line_end: Optional[int] = Field(default=None, description="Ending line number (optional, for ranges)")
            function_name: Optional[str] = Field(default=None, description="Function name if mentioned")
            vulnerability_type: str = Field(description="Type of vulnerability (e.g., 'Buffer Overflow', 'Integer Overflow', 'NULL Dereference')")
            severity: str = Field(description="Severity level: CRITICAL, HIGH, MEDIUM, or LOW")
            description: str = Field(description="Detailed description of the vulnerability")
            code_snippet: Optional[str] = Field(default=None, description="Any code snippet mentioned in the description")
            attack_scenario: Optional[str] = Field(default=None, description="Attack scenario if described")
            fuzzing_focus: Optional[str] = Field(default=None, description="Fuzzing recommendations if mentioned")
        
        class VulnerabilityList(BaseModel):
            """List of all vulnerabilities found in MD file"""
            vulnerabilities: List[ParsedVulnerability] = Field(description="All vulnerabilities extracted from the document")
        
        # Create parsing prompt with JSON schema
        system_prompt = """You are an expert security analyst extracting vulnerability information from security reports.

Your task: Parse the markdown document and extract ALL mentioned vulnerabilities, bugs, or security issues.

EXTRACTION RULES:
1. **File Paths:** Extract from "Location:", code block headers, or inline mentions (e.g., `sigma_2_1.c:470`)
   - Convert relative paths (e.g., `/src/sigma.c`) to actual paths if possible
   - If path has line numbers like `file.c:600-640`, extract both file and line range

2. **Line Numbers:** Extract from:
   - Location strings: `file.c:600-640` → line_start=600, line_end=640
   - Single lines: `file.c:470` → line_start=470
   - Code comments: `// Line 123` → line_start=123
   
3. **Functions:** Extract function names from:
   - "Function:" labels
   - Code snippets (function signatures)
   - Inline mentions: "in function `foo()`"

4. **Vulnerability Types:** Standardize to common categories:
   - Buffer Overflow, Integer Overflow, Stack Overflow
   - NULL Dereference, Use After Free
   - Command Injection, SQL Injection
   - Authentication Bypass, etc.

5. **Severity:** Map from document severity or infer:
   - CRITICAL: Remote code execution, authentication bypass
   - HIGH: Buffer overflow, integer overflow with exploitation path
   - MEDIUM: Logic errors, state machine issues
   - LOW: Minor issues, nonce bypass

6. **Be Flexible:** Documents use various formats (tables, lists, paragraphs)
   - Extract from all sections, even if not explicitly labeled
   - If multiple vulnerabilities share same file, create separate entries
   - If location is vague (e.g., "Multiple locations"), still extract other details

IMPORTANT: Extract EVERY bug, issue, or potential vulnerability mentioned, even if details are incomplete.

Return ONLY valid JSON in this exact format:
{
  "vulnerabilities": [
    {
      "id": "BUG-001",
      "file_path": "path/to/file.c",
      "line_start": 600,
      "line_end": 640,
      "function_name": "function_name",
      "vulnerability_type": "Buffer Overflow",
      "severity": "HIGH",
      "description": "Detailed description",
      "code_snippet": "relevant code",
      "attack_scenario": "how to exploit",
      "fuzzing_focus": "what to test"
    }
  ]
}"""

        user_prompt = f"""Extract ALL vulnerabilities from this security analysis document:

{md_content}

Return ONLY the JSON output, no other text."""

        logger.info("🤖 Using LLM to parse vulnerabilities from MD file...")
        narrative.tool_call("LLM Parser", "Extract vulnerabilities from freeform markdown", {
            "model": "gpt-4o",
            "content_length": len(md_content),
            "schema": "VulnerabilityList"
        })
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        # Get LLM response
        response = parser_llm.invoke(messages)
        
        # Parse JSON response
        try:
            response_text = response.content if hasattr(response, 'content') else str(response)
            # Clean markdown code blocks if present
            if response_text.strip().startswith('```'):
                response_text = response_text.strip()
                response_text = response_text.split('```')[1]
                if response_text.startswith('json'):
                    response_text = response_text[4:]
            
            parsed_data = json_module.loads(response_text.strip())
            vulnerabilities_list = parsed_data.get('vulnerabilities', [])
        except json_module.JSONDecodeError as e:
            logger.error(f"❌ Failed to parse LLM JSON response: {e}")
            logger.debug(f"LLM response was: {response_text[:500]}")
            narrative.error(f"Failed to parse LLM JSON response: {e}")
            state["error"] = f"Failed to parse vulnerabilities from MD file: {e}"
            return state
        
        logger.info(f"✅ Extracted {len(vulnerabilities_list)} vulnerabilities from MD file")
        narrative.tool_result(f"Found {len(vulnerabilities_list)} vulnerabilities", [
            f"{v.get('id', 'N/A')}: {v.get('vulnerability_type')} in {v.get('file_path')}" 
            for v in vulnerabilities_list[:5]
        ])
        
        if not vulnerabilities_list:
            logger.warning("⚠️  No vulnerabilities found in MD file!")
            narrative.error("LLM couldn't extract any vulnerabilities from the MD file")
            state["error"] = "No vulnerabilities found in MD file. Check file format or content."
            return state
        
        # Store parsed vulnerabilities in state
        state["parsed_vulnerabilities"] = vulnerabilities_list
        
        # Log summary
        summary_lines = []
        for i, vuln in enumerate(vulnerabilities_list[:10], 1):
            file_path = vuln.get('file_path', 'unknown')
            line_info = f":{vuln['line_start']}" if vuln.get('line_start') else ""
            vuln_type = vuln.get('vulnerability_type', 'Unknown')
            severity = vuln.get('severity', 'UNKNOWN')
            summary_lines.append(f"  {i}. [{severity}] {vuln_type} in {file_path}{line_info}")
        
        if len(vulnerabilities_list) > 10:
            summary_lines.append(f"  ... and {len(vulnerabilities_list) - 10} more")
        
        logger.info("📋 Extracted vulnerabilities:\n" + "\n".join(summary_lines))
        narrative.finding(f"Extracted {len(vulnerabilities_list)} vulnerabilities for investigation")
        
    except Exception as e:
        logger.error(f"❌ MD file parsing failed: {e}", exc_info=True)
        narrative.error(f"MD parsing failed: {e}")
        state["error"] = f"MD parsing failed: {str(e)}"
    
    return state


def vulnerability_analysis_node(state: AgentState) -> AgentState:
    """
    Phase 3: State-Driven AI Vulnerability Analysis
    
    NEW APPROACH:
    1. Extract ALL findings from static analysis into TODO list
    2. Investigate each finding ONE AT A TIME  
    3. Mark each as COMPLETED after investigation
    4. Exit when TODO list is empty
    
    TOOLS AVAILABLE (9 total):
    - summarize_static_analysis(): Get aggregated findings table
    - find_file_path(): Locate files in repository
    - get_function_context(): Read complete function
    - read_code_section(): Read specific code lines
    - check_bounds_validation(): Check for input validation
    - analyze_data_flow(): Trace variable flow
    - search_vulnerability_patterns(): Hunt for vuln patterns
    - search_codebase_pattern(): Custom regex search
    - read_file_content(): Read full files
    
    EXIT CONDITION: All findings marked COMPLETED
    """
    logger.info("🤖 Phase 3: State-Driven Vulnerability Analysis")
    
    if state.get("error"):
        return state
    
    # Initialize narrative logger for human-readable investigation story
    narrative = NarrativeLogger()
    narrative.section("PHASE 3: AI-DRIVEN VULNERABILITY ANALYSIS", 
                     "The AI will now investigate each finding from the static analysis tools.")
    
    try:
        # ============================================================================
        # STEP 1: Extract ALL findings from static analysis into TODO list
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 STEP 1: EXTRACTING ALL FINDINGS FROM STATIC ANALYSIS")
        logger.info("=" * 80)
        
        narrative.section("STEP 1: Extracting Findings from Static Analysis",
                         "Reading cppcheck and flawfinder reports to identify potential issues...")
        
        tracker = FindingTracker()
        git_repo_path = Path(state.get("git_repo_path", ".")).expanduser().resolve()
        
        # Extract findings from both tools
        for tool_name in ['cppcheck', 'flawfinder']:
            logger.info(f"📋 Extracting findings from {tool_name}...")
            narrative.step(f"Reading {tool_name} report...")
            
            # Use existing summarize_static_analysis tool
            summary = summarize_static_analysis.invoke({'tool_name': tool_name})
            
            # Log the full summary for transparency
            logger.info("")
            logger.info(f"📄 {tool_name.upper()} SUMMARY FROM LLM:")
            logger.info("─" * 80)
            # Log each line of the summary
            for line in summary.split('\n'):
                if line.strip():
                    logger.info(f"   {line}")
            logger.info("─" * 80)
            logger.info("")
            
            # Parse summary into individual findings
            findings = parse_summary_table(summary, tool_name)
            
            # Log what was extracted
            if findings:
                logger.info(f"✅ Extracted {len(findings)} findings from {tool_name}:")
                narrative.finding(f"Found {len(findings)} potential issues in {tool_name} report")
                for idx, finding in enumerate(findings[:10], 1):  # Show first 10
                    logger.info(f"   {idx}. {finding['file']}:{finding['line']} - {finding['type']} [{finding['severity']}]")
                    narrative.step(f"{finding['file']}:{finding['line']} - {finding['type']}", indent=1)
                if len(findings) > 10:
                    logger.info(f"   ... and {len(findings) - 10} more")
                    narrative.step(f"... and {len(findings) - 10} more findings", indent=1)
            else:
                logger.info(f"ℹ️  No findings extracted from {tool_name} summary")
                narrative.step(f"{tool_name} reported no security-relevant findings")
            logger.info("")
            
            # Add each finding to tracker
            for idx, finding in enumerate(findings, 1):
                tracker.add_finding(
                    finding_id=f"{tool_name}_{idx}",
                    file=finding['file'],
                    line=finding['line'],
                    finding_type=finding['type'],
                    severity=finding['severity'],
                    tool=tool_name
                )
        
        progress = tracker.get_progress_summary()
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║  📊 Investigation Plan                                                      
║  Total Findings: {progress['total']:3d}
║  Strategy: One-by-one atomic investigation
║  Exit Condition: All findings marked COMPLETED
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        if progress['total'] == 0:
            logger.info("✅ No findings to investigate - all clean!")
            state["vulnerabilities"] = []
            return state
        
        # ============================================================================
        # STEP 2: Setup LLM with tools
        # ============================================================================
        llm = create_chat_model(temperature=0.0, request_timeout=180)
        tools = [
            search_codebase_pattern, read_file_content, search_vulnerability_patterns,
            read_code_section, analyze_data_flow, check_bounds_validation,
            get_function_context, summarize_static_analysis, find_file_path
        ]
        llm_with_tools = llm.bind_tools(tools)
        token_manager = TokenAwareConversationManager(max_tokens=8000, llm=llm)
        
        # ============================================================================
        # STEP 3: Investigate each finding ONE AT A TIME
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("🔍 STEP 2: INVESTIGATING FINDINGS ONE BY ONE")
        logger.info("=" * 80)
        
        narrative.section("STEP 2: Investigating Each Finding",
                         "The AI will now investigate each potential vulnerability one at a time, " +
                         "examining the code and determining if it's a real security issue.")
        
        total_iterations = 0
        max_iterations_per_finding = 50  # Max 20 iterations per finding (reduced from 100)
        force_verdict_at = 45  # After 15 iterations, force verdict without tools
        
        while not tracker.is_complete():
            # Get next finding
            current_finding = tracker.get_next_finding()
            
            if current_finding is None:
                logger.info("✅ ALL FINDINGS COMPLETED!")
                narrative.step("All findings have been investigated!")
                break
            
            # Mark as in progress
            tracker.mark_in_progress(current_finding['id'])
            
            progress = tracker.get_progress_summary()
            logger.info("")
            logger.info("=" * 80)
            logger.info(f"🔍 INVESTIGATING: {current_finding['id']}")
            logger.info(f"   File: {current_finding['file']}:{current_finding['line']}")
            logger.info(f"   Type: {current_finding['type']}")
            logger.info(f"   Progress: {progress['completed']}/{progress['total']} ({progress['percentage']:.1f}%)")
            logger.info("=" * 80)
            
            narrative.step(f"Investigation {progress['completed']+1}/{progress['total']}: {current_finding['file']}:{current_finding['line']}")
            narrative.step(f"Issue: {current_finding['type']}", indent=1)
            narrative.step(f"Severity: {current_finding['severity']}", indent=1)
            
            # Create focused prompt for THIS finding only
            investigation_prompt = f"""🎯 INVESTIGATE THIS SPECIFIC FINDING

📊 PROGRESS: {progress['completed']}/{progress['total']} findings completed ({progress['percentage']:.1f}%)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 CURRENT FINDING TO INVESTIGATE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ID: {current_finding['id']}
File: {current_finding['file']}
Line: {current_finding['line']}
Type: {current_finding['type']}
Severity: {current_finding['severity']}
Tool: {current_finding['tool']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📋 YOUR TASK - INVESTIGATE THIS ONE FINDING COMPLETELY:

1. **Locate File**: 
   - Use find_file_path("{current_finding['file']}") to get full path in repository
   
2. **Read Code**:
   - Use get_function_context(full_path, {current_finding['line']}) to see complete function
   
3. **Check for Header File (.h)**:
   - If file ends with .h or .hpp:
     → Check if this line is just a struct field declaration
     → If yes: VERDICT = FALSE_POSITIVE (not executable code, just a data structure definition)
     → Example: `char name[36];` in a struct → FALSE_POSITIVE
     → If no: Continue investigation
   
4. **Verify Vulnerability** (if not header file):
   - Use check_bounds_validation(full_path, {current_finding['line']})
   - Use analyze_data_flow(full_path, variable_name, {current_finding['line']}) if needed
   
5. **Make Verdict**:
   - Is this a REAL_VULNERABILITY? (exploitable security issue with no validation)
   - Or FALSE_POSITIVE? (not actually dangerous / has protections / header file)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️  CRITICAL RULES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ DO: Investigate THIS finding completely and thoroughly
✅ DO: Use ALL necessary tools to make a confident verdict
✅ DO: Call tools to gather evidence before making verdict

❌ DON'T: Investigate other findings (you'll get them one at a time)
❌ DON'T: Ask for permission - just investigate
❌ DON'T: Say "I'll check other findings" - focus ONLY on this one

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 COMPLETION SIGNAL:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

When you have completed investigation of THIS finding, respond with:

VERDICT: REAL_VULNERABILITY
or
VERDICT: FALSE_POSITIVE

REASONING: <explain your verdict in 1-2 sentences>

EVIDENCE: <what code/validation you found>

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{tracker.get_todo_summary()}

🚀 START INVESTIGATION OF THIS FINDING NOW!
"""
            
            # Investigation loop for THIS finding
            messages = [
                SystemMessage(content="You are a security researcher. Investigate the specific finding provided and determine if it's a real vulnerability or false positive."),
                HumanMessage(content=investigation_prompt)
            ]
            
            finding_iteration = 0
            verdict_found = False
            
            while finding_iteration < max_iterations_per_finding and not verdict_found:
                finding_iteration += 1
                total_iterations += 1
                
                logger.info("")
                logger.info(f"   ┌─────────────────────────────────────────────────────────────")
                logger.info(f"   │ Iteration {finding_iteration}/{max_iterations_per_finding} for finding: {current_finding['id']}")
                logger.info(f"   └─────────────────────────────────────────────────────────────")
                
                # After force_verdict_at iterations, call LLM WITHOUT tools to force verdict
                if finding_iteration >= force_verdict_at:
                    logger.info(f"   🚨 FORCING VERDICT: Iteration {finding_iteration} - calling LLM without tools")
                    
                    # Create a verdict-only prompt
                    verdict_prompt = f"""
🚨 INVESTIGATION LIMIT REACHED - PROVIDE VERDICT NOW 🚨

You have spent {finding_iteration} iterations investigating this finding.
You MUST provide a verdict NOW based on what you have learned.

Finding: {current_finding['id']}
File: {current_finding['file']}:{current_finding['line']}
Type: {current_finding['type']}

Based on your investigation, provide your verdict:

VERDICT: REAL_VULNERABILITY
or
VERDICT: FALSE_POSITIVE

REASONING: <1-2 sentence explanation>

EVIDENCE: <key finding from your investigation>

IMPORTANT: Do NOT call any more tools. Just provide your verdict based on what you've seen.
If you're uncertain, err on the side of REAL_VULNERABILITY to be safe.
"""
                    messages.append(HumanMessage(content=verdict_prompt))
                    
                    # Call LLM WITHOUT tools
                    logger.info(f"   🤖 Calling LLM without tools to force verdict...")
                    response = llm.invoke(messages)  # llm without tools
                else:
                    # Normal investigation with tools
                    logger.info(f"   🤖 Sending request to LLM...")
                    response = llm_with_tools.invoke(messages)
                
                # ⭐ ENHANCED: Show LLM's complete thinking process
                if hasattr(response, 'content') and response.content:
                    logger.info("")
                    logger.info(f"   💭 LLM THINKING:")
                    logger.info(f"   ┌─────────────────────────────────────────────────────────────")
                    # Show first 500 chars of LLM's reasoning
                    llm_thought = response.content[:500] if len(response.content) > 500 else response.content
                    for line in llm_thought.split('\n'):
                        logger.info(f"   │ {line}")
                    if len(response.content) > 500:
                        logger.info(f"   │ ... ({len(response.content) - 500} more chars)")
                    logger.info(f"   └─────────────────────────────────────────────────────────────")
                    logger.info("")
                else:
                    logger.info(f"   💭 LLM: (no text content, using tools)")
                
                messages.append(response)
                
                # Check for verdict in response
                if hasattr(response, 'content') and response.content and "VERDICT:" in response.content:
                    # Extract verdict
                    content_lines = response.content.split('\n')
                    verdict_line = [line for line in content_lines if line.strip().startswith('VERDICT:')]
                    
                    if verdict_line:
                        verdict = verdict_line[0].replace('VERDICT:', '').strip()
                        
                        # Extract reasoning and evidence
                        reasoning = ""
                        evidence = ""
                        
                        if "REASONING:" in response.content:
                            parts = response.content.split('REASONING:')
                            if len(parts) > 1:
                                reasoning_part = parts[1].split('EVIDENCE:')[0] if 'EVIDENCE:' in parts[1] else parts[1]
                                reasoning = reasoning_part.strip()
                        
                        if "EVIDENCE:" in response.content:
                            evidence = response.content.split('EVIDENCE:')[1].strip()
                        
                        # ⭐ ENHANCED: Log verdict details
                        logger.info("")
                        logger.info(f"   🎯 VERDICT REACHED!")
                        logger.info(f"   ┌─────────────────────────────────────────────────────────────")
                        logger.info(f"   │ Finding: {current_finding['id']}")
                        logger.info(f"   │ Verdict: {verdict}")
                        logger.info(f"   │ Reasoning: {reasoning[:150]}{'...' if len(reasoning) > 150 else ''}")
                        logger.info(f"   │ Evidence: {evidence[:150]}{'...' if len(evidence) > 150 else ''}")
                        logger.info(f"   └─────────────────────────────────────────────────────────────")
                        logger.info("")
                        
                        # Log to narrative
                        if verdict == "REAL_VULNERABILITY":
                            narrative.finding(f"REAL VULNERABILITY CONFIRMED: {current_finding['file']}:{current_finding['line']}")
                            narrative.step(f"Type: {current_finding['type']}", indent=1)
                            narrative.step(f"Reason: {reasoning}", indent=1)
                        else:
                            narrative.decision(f"Marked as {verdict}: {current_finding['file']}:{current_finding['line']}", reasoning)
                        
                        # Mark finding as completed
                        tracker.mark_completed(
                            current_finding['id'],
                            verdict=verdict,
                            reasoning=reasoning,
                            evidence=evidence
                        )
                        
                        verdict_found = True
                        logger.info(f"   ✅ Verdict: {verdict}")
                        logger.info(f"   📝 Reasoning: {reasoning[:100]}...")
                        break
                
                # Execute tools if requested
                if hasattr(response, 'tool_calls') and response.tool_calls:
                    logger.info(f"   🛠️  LLM wants to use {len(response.tool_calls)} tool(s)...")
                    logger.info("")
                    
                    for idx, tool_call in enumerate(response.tool_calls, 1):
                        tool_name = tool_call['name']
                        tool_args = tool_call['args']
                        
                        logger.info(f"   ┌─────────────────────────────────────────────────────────────")
                        logger.info(f"   │ Tool {idx}/{len(response.tool_calls)}: {tool_name}")
                        logger.info(f"   │ Arguments:")
                        for arg_key, arg_value in tool_args.items():
                            arg_str = str(arg_value)[:80]
                            logger.info(f"   │   - {arg_key}: {arg_str}{'...' if len(str(arg_value)) > 80 else ''}")
                        logger.info(f"   └─────────────────────────────────────────────────────────────")
                        
                        # Execute tool
                        try:
                            if tool_name == "search_codebase_pattern":
                                result = search_codebase_pattern.invoke(tool_args)
                            elif tool_name == "read_file_content":
                                result = read_file_content.invoke(tool_args)
                            elif tool_name == "search_vulnerability_patterns":
                                result = search_vulnerability_patterns.invoke(tool_args)
                            elif tool_name == "read_code_section":
                                result = read_code_section.invoke(tool_args)
                            elif tool_name == "analyze_data_flow":
                                result = analyze_data_flow.invoke(tool_args)
                            elif tool_name == "check_bounds_validation":
                                result = check_bounds_validation.invoke(tool_args)
                            elif tool_name == "get_function_context":
                                result = get_function_context.invoke(tool_args)
                            elif tool_name == "summarize_static_analysis":
                                result = summarize_static_analysis.invoke(tool_args)
                            elif tool_name == "find_file_path":
                                if "repo_path" not in tool_args or not tool_args["repo_path"]:
                                    tool_args["repo_path"] = str(git_repo_path)
                                result = find_file_path.invoke(tool_args)
                            elif tool_name == "find_function_callers":
                                # 🆕 Phase 1: Inter-procedural analysis tool
                                if "repo_path" not in tool_args or not tool_args["repo_path"]:
                                    tool_args["repo_path"] = str(git_repo_path)
                                result = find_function_callers.invoke(tool_args)
                            elif tool_name == "check_caller_validation":
                                # 🆕 Phase 1: Automated caller validation check
                                if "repo_path" not in tool_args or not tool_args["repo_path"]:
                                    tool_args["repo_path"] = str(git_repo_path)
                                result = check_caller_validation.invoke(tool_args)
                            else:
                                result = f"Unknown tool: {tool_name}"
                            
                            result_str = str(result)
                            
                            # Compress result
                            compressed_result = token_manager.compress_tool_result(result_str, tool_name)
                            
                            # Add to messages
                            from langchain_core.messages import ToolMessage
                            messages.append(ToolMessage(
                                content=compressed_result,
                                tool_call_id=tool_call['id']
                            ))
                            
                            # ⭐ ENHANCED: Show tool result summary
                            logger.info(f"   ✅ Tool executed successfully")
                            logger.info(f"      Result size: {len(result_str):,} chars → compressed to {len(compressed_result):,} chars")
                            # Show first line of result
                            first_line = result_str.split('\n')[0][:100]
                            ellipsis = '...' if len(result_str.split('\n')[0]) > 100 else ''
                            logger.info(f"      Preview: {first_line}{ellipsis}")
                            logger.info("")
                            
                        except Exception as tool_error:
                            logger.error(f"   ❌ Tool execution failed!")
                            logger.error(f"      Error: {tool_error}")
                            logger.info("")
                            from langchain_core.messages import ToolMessage
                            messages.append(ToolMessage(
                                content=f"Error: {tool_error}",
                                tool_call_id=tool_call['id']
                            ))
                
                else:
                    # No tools and no verdict - prompt for verdict
                    if finding_iteration >= 3:  # After 3 iterations, insist on verdict
                        messages.append(HumanMessage(content="""
You must provide a verdict for this finding NOW!

Respond with:
VERDICT: REAL_VULNERABILITY or FALSE_POSITIVE
REASONING: <explain>
EVIDENCE: <what you found>

If you don't have enough information, make your best judgment based on what you've seen.
"""))
                
                # Manage conversation history
                messages = token_manager.manage_conversation_history(messages)
            
            # If no verdict after max iterations, mark as incomplete
            if not verdict_found:
                tracker.mark_completed(
                    current_finding['id'],
                    verdict="INCOMPLETE",
                    reasoning=f"Could not reach verdict after {max_iterations_per_finding} iterations",
                    evidence="Investigation timed out"
                )
                logger.warning(f"   ⚠️  Could not reach verdict in {max_iterations_per_finding} iterations")
            
            # Show progress
            progress = tracker.get_progress_summary()
            logger.info(f"   📊 Overall Progress: {progress['completed']}/{progress['total']} ({progress['percentage']:.1f}%)")
        
        # ============================================================================
        # STEP 4: Extract confirmed vulnerabilities
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 STEP 3: EXTRACTING CONFIRMED VULNERABILITIES")
        logger.info("=" * 80)
        
        vulnerabilities = []
        for finding in tracker.get_real_vulnerabilities():
            vuln = Vulnerability(
                id=finding['id'],
                type=finding['type'],
                cwe="CWE-Unknown",  # Could enhance to map types to CWE
                severity=finding['severity'],
                file=finding['file'],
                line=finding['line'],
                description=f"{finding['type']} - {finding['reasoning']}",
                recommendation="Review and fix this security issue",
                tool_source=finding['tool'],
                confidence=0.8,
                code_snippet=finding['evidence']
            )
            vulnerabilities.append(vuln)
        
        state["vulnerabilities"] = vulnerabilities
        
        progress = tracker.get_progress_summary()
        real_vulns = len(vulnerabilities)
        false_positives = sum(1 for f in tracker.findings if f['verdict'] == 'FALSE_POSITIVE')
        incomplete = sum(1 for f in tracker.findings if f['verdict'] == 'INCOMPLETE')
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║  ✅ Investigation Complete                                                  
║  Total Findings: {progress['total']:3d}
║  Completed: {progress['completed']:3d}
║  Real Vulnerabilities: {real_vulns:3d}
║  False Positives: {false_positives:3d}
║  Incomplete: {incomplete:3d}
║  Total Iterations: {total_iterations:4d}
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
    except Exception as e:
        logger.error(f"❌ Investigation failed: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        state["error"] = None  # Clear error to allow workflow to continue
        state["vulnerabilities"] = []
    
    return state


def parallel_vulnerability_analysis_node(state: AgentState) -> AgentState:
    """
    Phase 2: PARALLEL AI Vulnerability Investigation
    
    WORKFLOW:
    1. Load vulnerabilities from MD file (parsed in Phase 1)
    2. Investigate each vulnerability IN PARALLEL using ThreadPoolExecutor
    3. Each vulnerability gets its own investigation thread with AI agent
    4. Shared resources (report, narrative) protected by threading.Lock()
    
    PERFORMANCE:
    - Sequential: 20 findings × 2 min = 40 minutes
    - Parallel (10 workers): ~4-8 minutes (10x speedup!)
    
    TOOLS AVAILABLE (code investigation):
    - find_file_path(), get_function_context(), read_code_section()
    - check_bounds_validation(), analyze_data_flow()
    - search_vulnerability_patterns(), search_codebase_pattern(), read_file_content()
    - find_function_callers(), check_caller_validation()
    
    EXIT CONDITION: All vulnerabilities investigated (confirmed or dismissed)
    """
    logger.info("🤖 Phase 3: PARALLEL Vulnerability Analysis")
    logger.info("   Using ThreadPoolExecutor for concurrent investigation")
    
    if state.get("error"):
        return state
    
    try:
        # Get configuration
        parallel_workers = state.get("parallel_workers", 10)
        max_iterations_per_finding = 20  # Reduced from 100 - prevents infinite loops
        force_verdict_at = 15  # After 15 iterations, force verdict without tools
        
        # Initialize managers
        logs_dir = LOGS_DIR
        report_manager = ReportManager(logs_dir)
        retry_handler = RetryHandler(max_retries=3)
        
        # ============================================================================
        # STEP 1: Load findings from parsed MD file vulnerabilities
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 STEP 1: LOADING VULNERABILITIES FROM MD FILE")
        logger.info("=" * 80)
        
        tracker = FindingTracker()
        git_repo_path = Path(state.get("git_repo_path", ".")).expanduser().resolve()
        
        # Get parsed vulnerabilities from Phase 1
        parsed_vulns = state.get("parsed_vulnerabilities", [])
        
        if not parsed_vulns:
            logger.error("❌ No parsed vulnerabilities found in state!")
            state["error"] = "No vulnerabilities to investigate (parsed_vulnerabilities is empty)"
            return state
        
        logger.info(f"� Processing {len(parsed_vulns)} vulnerabilities from MD file...")
        logger.info("")
        
        # Add each parsed vulnerability to tracker
        for idx, vuln in enumerate(parsed_vulns, 1):
            vuln_id = vuln.get('id', f'MD_{idx}')
            file_path = vuln.get('file_path', 'unknown')
            line_start = vuln.get('line_start', 0)
            vuln_type = vuln.get('vulnerability_type', 'Unknown')
            severity = vuln.get('severity', 'MEDIUM')
            
            # Log each vulnerability
            logger.info(f"   {idx}. [{severity}] {vuln_type} in {file_path}:{line_start}")
            logger.info(f"      Description: {vuln.get('description', 'N/A')[:100]}...")
            
            # Add to tracker
            tracker.add_finding(
                finding_id=vuln_id,
                file=file_path,
                line=line_start if line_start else 1,
                finding_type=vuln_type,
                severity=severity,
                tool='md_file'
            )
            
            # Store full vulnerability details in tracker for investigation
            tracker.set_full_details(vuln_id, vuln)
        
        logger.info("")
        logger.info(f"✅ Loaded {len(parsed_vulns)} vulnerabilities into investigation tracker")
        
        total_findings = len(tracker.findings)
        
        if total_findings == 0:
            logger.info("✅ No findings to investigate - all clean!")
            state["vulnerabilities"] = []
            return state
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║  📊 Parallel Investigation Plan                                             
║  Total Findings: {total_findings:3d}
║  Workers: {parallel_workers:3d}
║  Strategy: Concurrent investigation with thread-safe logging
║  Exit Condition: All findings completed or failed
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        # ============================================================================
        # STEP 2: Setup LLM and tools
        # ============================================================================
        llm = create_chat_model(temperature=0.0, request_timeout=180)
        
        # Create tools dictionary for easy lookup
        tools_dict = {
            "search_codebase_pattern": search_codebase_pattern,
            "read_file_content": read_file_content,
            "search_vulnerability_patterns": search_vulnerability_patterns,
            "read_code_section": read_code_section,
            "analyze_data_flow": analyze_data_flow,
            "check_bounds_validation": check_bounds_validation,
            "get_function_context": get_function_context,
            "find_file_path": find_file_path,
            # 🆕 Phase 1: Inter-procedural analysis tools
            "find_function_callers": find_function_callers,
            "check_caller_validation": check_caller_validation
        }
        
        tools = list(tools_dict.values())
        llm_with_tools = llm.bind_tools(tools)
        
        # ============================================================================
        # STEP 3: Investigate findings IN PARALLEL
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("🔍 STEP 2: PARALLEL INVESTIGATION OF ALL FINDINGS")
        logger.info(f"   Starting {parallel_workers} worker threads...")
        logger.info("=" * 80)
        
        progress_tracker = ProgressTracker(total_findings, logs_dir)
        
        def investigate_wrapper(finding_id: str, finding_data: Dict) -> Tuple:
            """Wrapper function for parallel execution"""
            # Create dedicated logger for this finding
            finding_logger = FindingLogger(finding_id, logs_dir)
            
            # Create token manager for this thread
            token_manager = TokenAwareConversationManager(max_tokens=8000, llm=llm)
            
            # Mark as in progress
            progress_tracker.start_finding(finding_id)
            
            try:
                # Investigate this finding
                result = investigate_single_finding(
                    finding_id=finding_id,
                    finding_data=finding_data,
                    llm_with_tools=llm_with_tools,
                    llm=llm,  # LLM without tools for forcing verdict
                    tools_dict=tools_dict,
                    git_repo_path=git_repo_path,
                    token_manager=token_manager,
                    finding_logger=finding_logger,
                    retry_handler=retry_handler,
                    max_iterations=max_iterations_per_finding,
                    force_verdict_at=force_verdict_at
                )
                
                finding_id, verdict, reasoning, evidence, iterations = result
                
                # Update shared resources (thread-safe)
                report_manager.update_narrative(finding_id, finding_data, verdict, reasoning)
                report_manager.update_vulnerability_report(finding_id, {
                    'verdict': verdict,
                    'reasoning': reasoning,
                    'evidence': evidence,
                    'iterations': iterations
                })
                
                # Mark as completed
                progress_tracker.complete_finding(finding_id, success=True)
                tracker.mark_completed(finding_id, verdict, reasoning, evidence)
                
                return result
            
            except Exception as e:
                logger.error(f"❌ [{finding_id}] Investigation failed: {e}")
                finding_logger.error(f"Investigation failed: {e}")
                progress_tracker.complete_finding(finding_id, success=False)
                tracker.mark_completed(finding_id, "INCOMPLETE", f"Failed: {e}", "")
                return (finding_id, "INCOMPLETE", f"Failed: {e}", "", 0)
        
        # Execute all findings in parallel
        results = []
        
        with ThreadPoolExecutor(max_workers=parallel_workers) as executor:
            # Submit all findings
            futures = {
                executor.submit(investigate_wrapper, finding_id, finding_data): finding_id
                for finding_id, finding_data in tracker.iterate_findings()
            }
            
            # Wait for completion and collect results
            for future in as_completed(futures):
                finding_id = futures[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"❌ Worker thread failed for {finding_id}: {e}")
                    results.append((finding_id, "INCOMPLETE", f"Thread failed: {e}", "", 0))
        
        # Log final progress
        logger.info(progress_tracker.get_summary())
        
        # ============================================================================
        # STEP 4: Extract confirmed vulnerabilities
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 STEP 3: EXTRACTING CONFIRMED VULNERABILITIES")
        logger.info("=" * 80)
        
        vulnerabilities = []
        for finding in tracker.get_real_vulnerabilities():
            vuln = Vulnerability(
                id=finding['id'],
                type=finding['type'],
                cwe="CWE-Unknown",
                severity=finding['severity'],
                file=finding['file'],
                line=finding['line'],
                description=f"{finding['type']} - {finding['reasoning']}",
                recommendation="Review and fix this security issue",
                tool_source=finding['tool'],
                confidence=0.8,
                code_snippet=finding['evidence']
            )
            vulnerabilities.append(vuln)
        
        state["vulnerabilities"] = vulnerabilities
        
        # Calculate statistics
        real_vulns = len(vulnerabilities)
        false_positives = sum(1 for f in tracker.findings if f['verdict'] == 'FALSE_POSITIVE')
        incomplete = sum(1 for f in tracker.findings if f['verdict'] == 'INCOMPLETE')
        total_iterations = sum(r[4] for r in results)
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║  ✅ Parallel Investigation Complete                                         
║  Total Findings: {total_findings:3d}
║  Completed Successfully: {total_findings - incomplete:3d}
║  Real Vulnerabilities: {real_vulns:3d}
║  False Positives: {false_positives:3d}
║  Incomplete/Failed: {incomplete:3d}
║  Total Iterations: {total_iterations:4d}
║  Per-Finding Logs: logs/findings/{'{finding_id}'}_investigation.log
║  Progress Log: logs/summary_parallel_run.log
║  Narrative Log: logs/investigation_narrative.log
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
    except Exception as e:
        logger.error(f"❌ Parallel investigation failed: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        state["error"] = None  # Clear error to allow workflow to continue
        state["vulnerabilities"] = []
    
    return state


def report_generation_node(state: AgentState) -> AgentState:
    """
    Phase 4: Generate structured security report
    """
    logger.info("📊 Phase 4: Generating security report")
    
    try:
        vulnerabilities = state["vulnerabilities"]
        
        # Determine overall risk level
        severity_counts = {
            "CRITICAL": sum(1 for v in vulnerabilities if v.severity == "CRITICAL"),
            "HIGH": sum(1 for v in vulnerabilities if v.severity == "HIGH"),
            "MEDIUM": sum(1 for v in vulnerabilities if v.severity == "MEDIUM"),
            "LOW": sum(1 for v in vulnerabilities if v.severity == "LOW")
        }
        
        if severity_counts["CRITICAL"] > 0:
            risk_level = "CRITICAL"
        elif severity_counts["HIGH"] > 0:
            risk_level = "HIGH"
        elif severity_counts["MEDIUM"] > 0:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        # Collect unique files analyzed
        files_analyzed = set()
        for v in vulnerabilities:
            if v.file:
                files_analyzed.add(v.file)
        
        # Build report
        # Determine input source
        input_source = state.get("coverity_json_path") or state.get("md_file_path", "N/A")
        input_type = state.get("input_type", "md")
        tools_run = ["coverity_json_parser", "parallel_investigator"] if input_type == "coverity" else ["md_file_parser", "parallel_investigator"]
        
        report = SecurityReport(
            summary={
                "request_id": state["request_id"],
                "input_file": input_source,
                "input_type": input_type,
                "md_file": state.get("md_file_path", "N/A"),
                "coverity_json": state.get("coverity_json_path", "N/A"),
                "repository": state.get("git_repo_path", "N/A"),
                "timestamp": datetime.now().isoformat(),
                "risk_level": risk_level,
                "total_findings": len(vulnerabilities),
                "severity_breakdown": severity_counts
            },
            vulnerabilities=vulnerabilities,
            metrics={
                "vulnerabilities_parsed": len(state.get("parsed_vulnerabilities", [])),
                "vulnerabilities_investigated": len(vulnerabilities),
                "files_analyzed": len(files_analyzed),
                "tools_run": tools_run,
                "analysis_time_seconds": 0,  # TODO: Track actual time
                "parallel_workers": state.get("request_context", {}).get("parallel_workers", 10)
            }
        )
        
        state["report"] = report
        
        # Save report to file
        reports_dir = Path.cwd() / "reports"
        reports_dir.mkdir(exist_ok=True)
        
        report_file = reports_dir / f"vulnerability_report_{state['request_id']}.json"
        report_file.write_text(report.model_dump_json(indent=2))
        
        # Generate Markdown summary
        summary_file = reports_dir / f"summary_{state['request_id']}.md"
        markdown = generate_markdown_summary(report)
        summary_file.write_text(markdown)
        
        logger.info(f"✅ Report generated: {report_file}")
        logger.info(f"✅ Summary generated: {summary_file}")
        
    except Exception as e:
        logger.error(f"❌ Report generation failed: {e}")
        state["error"] = str(e)
    
    return state


def generate_markdown_summary(report: SecurityReport) -> str:
    """Generate a markdown summary of the security report"""
    summary = report.summary
    
    # Determine input source for display
    input_type = summary.get('input_type', 'md')
    if input_type == 'coverity':
        input_label = "Coverity JSON"
        input_file = summary.get('coverity_json', summary.get('input_file', 'N/A'))
    else:
        input_label = "MD File"
        input_file = summary.get('md_file', summary.get('input_file', 'N/A'))
    
    md = f"""# Security Review Report

## Summary
- **Request ID**: {summary['request_id']}
- **{input_label}**: {input_file}
- **Repository**: {summary.get('repository', 'N/A')}
- **Timestamp**: {summary['timestamp']}
- **Risk Level**: **{summary['risk_level']}**
- **Total Findings**: {summary['total_findings']}

## Severity Breakdown
- Critical: {summary['severity_breakdown']['CRITICAL']}
- High: {summary['severity_breakdown']['HIGH']}
- Medium: {summary['severity_breakdown']['MEDIUM']}
- Low: {summary['severity_breakdown']['LOW']}

## Vulnerabilities

"""
    
    for i, vuln in enumerate(report.vulnerabilities, 1):
        md += f"""### {i}. {vuln.type} ({vuln.severity})
- **CWE**: {vuln.cwe}
- **File**: `{vuln.file}:{vuln.line}`
- **Description**: {vuln.description}
- **Recommendation**: {vuln.recommendation}
- **Tool**: {vuln.tool_source}
- **Confidence**: {vuln.confidence:.0%}

"""
    
    md += f"""## Metrics
- Files Analyzed: {report.metrics['files_analyzed']}
- Tools Run: {', '.join(report.metrics['tools_run'])}
"""
    
    return md


# ============================================================================
# LangGraph Workflow Definition
# ============================================================================

class FirmwareSecurityAgent:
    """Main agent orchestrator using LangGraph"""
    
    def __init__(self, parallel_workers: int = 10, use_sequential: bool = False, input_type: str = "md"):
        """
        Initialize the security agent with LangGraph workflow
        
        Args:
            parallel_workers: Number of parallel workers for investigation (default: 10)
            use_sequential: If True, use sequential investigation instead of parallel
            input_type: "md" for markdown files, "coverity" for Coverity JSON files
        """
        self.parallel_workers = parallel_workers
        self.use_sequential = use_sequential
        self.input_type = input_type
        self.graph = self._build_graph(input_type)
        
        mode = "SEQUENTIAL" if use_sequential else f"PARALLEL ({parallel_workers} workers)"
        input_desc = "Coverity JSON" if input_type == "coverity" else "Markdown"
        logger.info(f"✅ Firmware Security Agent initialized - Mode: {mode}, Input: {input_desc}")
    
    def _build_graph(self, input_type: str = "md") -> StateGraph:
        """
        Build the simplified LangGraph workflow for vulnerability investigation
        
        Args:
            input_type: "md" for markdown files, "coverity" for Coverity JSON files
        
        WORKFLOW (3 phases):
        1. parse_input → Extract vulnerabilities from input file (MD or Coverity JSON)
        2. parallel_vulnerability_analysis → Investigate each vulnerability in parallel
        3. report_generation → Generate final security report
        """
        
        # Create the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes for each phase
        # Phase 1: Choose parser based on input type
        if input_type == "coverity":
            workflow.add_node("parse_input", parse_coverity_json_node)  # Phase 1: Parse Coverity JSON
        else:
            workflow.add_node("parse_input", parse_md_vulnerabilities_node)  # Phase 1: Parse MD file
        
        workflow.add_node("investigate", parallel_vulnerability_analysis_node)  # Phase 2: Parallel investigation
        workflow.add_node("report", report_generation_node)  # Phase 3: Generate report
        
        # Define the linear workflow
        workflow.set_entry_point("parse_input")
        workflow.add_edge("parse_input", "investigate")  # Phase 1 → Phase 2
        workflow.add_edge("investigate", "report")  # Phase 2 → Phase 3
        workflow.add_edge("report", END)  # Complete
        
        # Compile the graph
        return workflow.compile()
    
    def review_md_file(self, md_file_path: str, git_repo_path: str, request_id: Optional[str] = None) -> SecurityReport:
        """
        Main entry point for MD file investigation
        
        Args:
            md_file_path: Path to markdown file containing vulnerability descriptions
            git_repo_path: Path to git repository for code access during investigation
            request_id: Optional unique request identifier (defaults to MD filename)
            
        Returns:
            SecurityReport with investigated vulnerabilities
        """
        md_filename = Path(md_file_path).stem
        if request_id is None:
            request_id = f"MD-{md_filename}"
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║              Security Bug Investigation from MD File
║  MD File: {Path(md_file_path).name}
║  Git Repository: {git_repo_path}
║  Mode: Parallel Investigation ({self.parallel_workers} workers)
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        # Initialize state (SIMPLIFIED)
        initial_state: AgentState = {
            "request_id": request_id,
            "md_file_path": md_file_path,
            "git_repo_path": git_repo_path,
            "parsed_vulnerabilities": None,  # Will be populated by Phase 1
            "parallel_workers": self.parallel_workers,
            "request_context": {
                "md_file": md_file_path,
                "git_repo": git_repo_path,
                "timestamp": datetime.now().isoformat()
            },
            "vulnerabilities": [],
            "report": None,
            "messages": [],
            "error": None,
            "tool_call_cache": {},  # Layer 1: Tool deduplication
            "investigation_knowledge": InvestigationKnowledgeTracker.initialize()  # Layer 2: Knowledge tracking
        }
        
        # Run the graph
        final_state = self.graph.invoke(initial_state)
        
        # Check for errors
        if final_state.get("error"):
            logger.error(f"❌ Investigation failed: {final_state['error']}")
            narrative.error(f"Investigation failed: {final_state['error']}")
            raise Exception(f"Security investigation failed: {final_state['error']}")
        
        # Get report
        report = final_state.get("report")
        
        if report is None:
            logger.error("❌ No report generated (workflow error)")
            raise Exception("Investigation completed but no report was generated")
        
        # Log success summary
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                      Investigation Complete                                
║  Risk Level: {report.summary['risk_level']}
║  Total Vulnerabilities: {report.summary['total_findings']}
║  Confirmed Real: {report.summary.get('confirmed_vulnerabilities', 0)}
║  False Positives: {report.summary.get('false_positives', 0)}
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        narrative.summary(
            [f"{v.severity}: {v.type} in {v.file}:{v.line}" for v in report.vulnerabilities],
            ["Review investigation_narrative.log for detailed reasoning"]
        )
        narrative.close()
        
        return report

    def review_coverity_json(self, coverity_json_path: str, git_repo_path: str, request_id: Optional[str] = None) -> SecurityReport:
        """
        Main entry point for Coverity JSON investigation
        
        Args:
            coverity_json_path: Path to Coverity JSON file containing vulnerability data
            git_repo_path: Path to git repository for code access during investigation
            request_id: Optional unique request identifier (defaults to JSON filename)
            
        Returns:
            SecurityReport with investigated vulnerabilities
        """
        json_filename = Path(coverity_json_path).stem
        if request_id is None:
            request_id = f"COV-{json_filename}"
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║              Security Bug Investigation from Coverity JSON
║  Coverity JSON: {Path(coverity_json_path).name}
║  Git Repository: {git_repo_path}
║  Mode: Parallel Investigation ({self.parallel_workers} workers)
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        # Initialize state for Coverity JSON
        initial_state: AgentState = {
            "request_id": request_id,
            "md_file_path": "",  # Not used for Coverity
            "coverity_json_path": coverity_json_path,
            "input_type": "coverity",
            "git_repo_path": git_repo_path,
            "parsed_vulnerabilities": None,  # Will be populated by Phase 1
            "parallel_workers": self.parallel_workers,
            "request_context": {
                "coverity_json": coverity_json_path,
                "git_repo": git_repo_path,
                "timestamp": datetime.now().isoformat()
            },
            "vulnerabilities": [],
            "report": None,
            "messages": [],
            "error": None,
            "tool_call_cache": {},
            "investigation_knowledge": InvestigationKnowledgeTracker.initialize()
        }
        
        # Run the graph
        final_state = self.graph.invoke(initial_state)
        
        # Check for errors
        if final_state.get("error"):
            logger.error(f"❌ Investigation failed: {final_state['error']}")
            narrative.error(f"Investigation failed: {final_state['error']}")
            raise Exception(f"Security investigation failed: {final_state['error']}")
        
        # Get report
        report = final_state.get("report")
        
        if report is None:
            logger.error("❌ No report generated (workflow error)")
            raise Exception("Investigation completed but no report was generated")
        
        # Log success summary
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                      Investigation Complete                                
║  Risk Level: {report.summary['risk_level']}
║  Total Vulnerabilities: {report.summary['total_findings']}
║  Confirmed Real: {report.summary.get('confirmed_vulnerabilities', 0)}
║  False Positives: {report.summary.get('false_positives', 0)}
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        narrative.summary(
            [f"{v.severity}: {v.type} in {v.file}:{v.line}" for v in report.vulnerabilities],
            ["Review investigation_narrative.log for detailed reasoning"]
        )
        narrative.close()
        
        return report


# ============================================================================
# CLI Entry Point
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Security Bug Investigator - AI-powered investigation of vulnerabilities from MD files or Coverity JSON",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Investigate vulnerabilities from a markdown file
  python security_bug_investigator.py \\
    --md-file reports/fuzzing_analysis.md \\
    --repo-path /path/to/firmware/repo

  # Investigate vulnerabilities from Coverity JSON export
  python security_bug_investigator.py \\
    --coverity-json coverity_results.json \\
    --repo-path /path/to/firmware/repo

  # Fetch from Coverity API using API key (preferred)
  python security_bug_investigator.py \\
    --cid 24422162 \\
    --stream csxe_main \\
    --coverity-key YOUR_API_KEY \\
    --repo-path /path/to/firmware/repo

  # Fetch from Coverity API using username/password
  python security_bug_investigator.py \\
    --cid 24422162 \\
    --stream csxe_main \\
    --coverity-user myuser \\
    --coverity-password mypassword \\
    --repo-path /path/to/firmware/repo

  # Using environment variables for credentials
  set COVERITY_API_KEY=your_api_key  # Windows
  export COVERITY_API_KEY=your_api_key  # Linux/Mac
  python security_bug_investigator.py \\
    --cid 24422162 --stream csxe_main --repo-path /path/to/repo

  # Use only 5 parallel workers (slower but less resource-intensive)
  python security_bug_investigator.py \\
    --md-file analysis.md \\
    --repo-path ~/my-firmware \\
    --parallel-workers 5

Input Formats:
  --md-file: Markdown file with vulnerability descriptions
    - Tables with file paths and line numbers
    - Code blocks with location comments
    - Narrative descriptions of bugs
    - The AI will intelligently extract vulnerability details
    
  --coverity-json: Coverity JSON export file
    - Standard Coverity JSON export format
    - Contains issues with file, line, checker, severity
    - Direct parsing (no LLM needed for extraction)
    
  --cid + --stream: Fetch directly from Coverity API
    - Provide CID number and stream name
    - Authentication options (in order of priority):
      1. --coverity-key or COVERITY_API_KEY (preferred)
      2. --coverity-user/--coverity-password or COVERITY_USER/COVERITY_PASSWORD
    - Automatically fetches JSON from Coverity API
    - Requires network access to coverity.devtools.intel.com
        """
    )
    
    # Create mutually exclusive group for input file
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--md-file", 
                        help="Path to markdown file containing vulnerability descriptions")
    input_group.add_argument("--coverity-json", 
                        help="Path to Coverity JSON file containing vulnerability data")
    input_group.add_argument("--cid", 
                        help="Coverity CID to fetch from Coverity API (requires --stream)")
    
    parser.add_argument("--stream", 
                        help="Coverity stream name (required when using --cid)")
    parser.add_argument("--coverity-key",
                        help="Coverity API key for auth (or set COVERITY_API_KEY env var) - preferred over user/password")
    parser.add_argument("--coverity-user",
                        help="Coverity username for API auth (or set COVERITY_USER env var)")
    parser.add_argument("--coverity-password",
                        help="Coverity password for API auth (or set COVERITY_PASSWORD env var)")
    parser.add_argument("--repo-path", required=True, 
                        help="Path to git repository for code access during investigation")
    parser.add_argument("--request-id", 
                        help="Optional request ID (defaults to input filename)")
    parser.add_argument("--parallel-workers", type=int, default=10, 
                        help="Number of parallel investigation threads (default: 10, max recommended: 20)")
    
    args = parser.parse_args()
    
    # Validate --cid requires --stream
    if args.cid and not args.stream:
        print("❌ ERROR: --stream is required when using --cid")
        sys.exit(1)
    
    # Determine input type and validate
    if args.md_file:
        input_path = Path(args.md_file)
        input_type = "md"
        input_label = "MD File"
    elif args.coverity_json:
        input_path = Path(args.coverity_json)
        input_type = "coverity"
        input_label = "Coverity JSON"
    else:
        # Fetch from Coverity API using --cid and --stream
        input_type = "coverity"
        input_label = f"Coverity API (CID: {args.cid})"
        
        print(f"\n📡 Fetching Coverity data from API...")
        print(f"   CID: {args.cid}")
        print(f"   Stream: {args.stream}")
        
        # Get credentials from args or environment variables
        # Coverity uses: username + API key as password (Basic Auth)
        coverity_api_key = getattr(args, 'coverity_key', None) or os.environ.get("COVERITY_API_KEY")
        coverity_user = args.coverity_user or os.environ.get("COVERITY_USER")
        coverity_password = args.coverity_password or os.environ.get("COVERITY_PASSWORD")
        
        # URL-encode the stream name (may contain + and other special chars)
        encoded_stream = urllib.parse.quote(args.stream, safe='')
        
        coverity_api_url = (
            f"https://coverity.devtools.intel.com/prod11/api/v2/issues/sourceCodeInfo"
            f"?cid={args.cid}&locale=en_us&streamName={encoded_stream}"
            f"&includeIssueOccurrences=true&includeTotalIssueOccurrencesCount=true"
        )
        
        try:
            # Build request with authentication
            # Coverity uses Basic Auth: username + API key (as password)
            request_kwargs = {
                "headers": {"accept": "application/json"},
                "timeout": 60
            }
            
            if coverity_user and coverity_api_key:
                # Preferred: username + API key as password
                print(f"   🔐 Using API key authentication for user: {coverity_user}")
                request_kwargs["auth"] = (coverity_user, coverity_api_key)
            elif coverity_user and coverity_password:
                # Fallback: username + regular password
                print(f"   🔐 Using password authentication for user: {coverity_user}")
                request_kwargs["auth"] = (coverity_user, coverity_password)
            else:
                print(f"   ⚠️  No credentials provided")
                print(f"       Required: COVERITY_USER + COVERITY_API_KEY (or COVERITY_PASSWORD)")
                print(f"       Or use --coverity-key or --coverity-user/--coverity-password")
            
            response = requests.get(coverity_api_url, **request_kwargs)
            response.raise_for_status()
            coverity_data = response.json()
            
            # Check if we got a valid response (not a login page)
            if "samlSsoConfigured" in coverity_data or "ldapConfigured" in coverity_data:
                print(f"❌ ERROR: Received login page instead of issue data")
                print(f"   💡 Authentication required. Provide credentials:")
                print(f"      --coverity-key YOUR_API_KEY  (preferred)")
                print(f"      --coverity-user YOUR_USER --coverity-password YOUR_PASSWORD")
                print(f"      or set environment variables: COVERITY_API_KEY or COVERITY_USER/COVERITY_PASSWORD")
                sys.exit(1)
            
            # Save to reports folder (permanent, alongside the report)
            reports_dir = Path(__file__).parent.parent / "reports"
            reports_dir.mkdir(exist_ok=True)
            coverity_json_path = reports_dir / f"coverity_cid{args.cid}.json"
            
            with open(coverity_json_path, 'w', encoding='utf-8') as f:
                json.dump(coverity_data, f, indent=2)
            
            input_path = coverity_json_path
            print(f"   ✅ Fetched successfully, saved to: {input_path}")
            print(f"   📄 Response size: {len(response.text)} bytes")
            
        except requests.exceptions.HTTPError as e:
            print(f"❌ ERROR: Coverity API returned HTTP error: {e}")
            print(f"   URL: {coverity_api_url}")
            if response.status_code == 401:
                print("   💡 Hint: Authentication failed - check API key or username/password")
            elif response.status_code == 403:
                print("   💡 Hint: Access denied - check permissions for this stream")
            elif response.status_code == 404:
                print(f"   💡 Hint: CID {args.cid} or stream '{args.stream}' not found")
            sys.exit(1)
        except requests.exceptions.ConnectionError as e:
            print(f"❌ ERROR: Cannot connect to Coverity API")
            print(f"   💡 Hint: Check your network connection and VPN")
            sys.exit(1)
        except requests.exceptions.Timeout:
            print(f"❌ ERROR: Coverity API request timed out")
            sys.exit(1)
        except Exception as e:
            print(f"❌ ERROR: Failed to fetch from Coverity API: {e}")
            sys.exit(1)
    
    repo_path = Path(args.repo_path)
    
    if not input_path.exists():
        print(f"❌ ERROR: {input_label} not found: {input_path}")
        sys.exit(1)
    
    if not repo_path.exists():
        print(f"❌ ERROR: Git repository not found: {args.repo_path}")
        sys.exit(1)
    
    if not repo_path.is_dir():
        print(f"❌ ERROR: Repo path must be a directory: {args.repo_path}")
        sys.exit(1)
    
    # Create and run agent
    print(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                    Security Bug Investigator                               
║  {input_label}: {input_path.name}
║  Repository: {repo_path.name}
║  Parallel Workers: {args.parallel_workers}
╚════════════════════════════════════════════════════════════════════════════╝
    """)
    
    agent = FirmwareSecurityAgent(parallel_workers=args.parallel_workers, input_type=input_type)
    
    try:
        if input_type == "coverity":
            report = agent.review_coverity_json(
                coverity_json_path=str(input_path),
                git_repo_path=str(repo_path),
                request_id=args.request_id
            )
            request_id = args.request_id or f"COV-{input_path.stem}"
        else:
            report = agent.review_md_file(
                md_file_path=str(input_path),
                git_repo_path=str(repo_path),
                request_id=args.request_id
            )
            request_id = args.request_id or f"MD-{input_path.stem}"
        
        # Print results
        print("\n" + "="*80)
        print("✅ Investigation Complete!")
        print("="*80)
        print(f"📊 Report: reports/vulnerability_report_{request_id}.json")
        print(f"📄 Summary: reports/summary_{request_id}.md")
        print(f"📖 Investigation Narrative: logs/investigation_narrative.log")
        print(f"🔍 Per-finding logs: logs/findings/")
        print(f"📋 Technical log: logs/review.log")
        print("="*80)
        print(f"\n🎯 Results: {len(report.vulnerabilities)} confirmed vulnerabilities")
        
        # Show top findings
        if report.vulnerabilities:
            print("\nTop Findings:")
            for i, vuln in enumerate(report.vulnerabilities[:5], 1):
                print(f"  {i}. [{vuln.severity}] {vuln.type} in {vuln.file}:{vuln.line}")
            
            if len(report.vulnerabilities) > 5:
                print(f"  ... and {len(report.vulnerabilities) - 5} more")
        
        print()
        
    except Exception as e:
        print(f"\n❌ Investigation failed: {e}")
        print(f"📋 Check logs/review.log for details")
        sys.exit(1)
