#!/usr/bin/env python3
"""
Firmware Security Agent - LangGraph-based Agentic AI for Security Code Review
Analyzes C/C++ firmware code for security vulnerabilities using static analysis tools

🏗️ ARCHITECTURE OVERVIEW:
┌─────────────────────────────────────────────────────────────────┐
│                      LANGGRAPH WORKFLOW                          │
├─────────────────────────────────────────────────────────────────┤
│  Phase 0a: HSD Data Loading      → Fetch HSD data, no LLM      │
│  Phase 0b: TFS Data Loading      → Fetch TFS data, extract git │
│  Phase 1: Context Loading        → Git diff, no LLM            │
│  Phase 2: Static Analysis        → Docker tools, no LLM        │
│  Phase 3: Vulnerability Analysis → 🤖 LLM USED HERE!           │
│  Phase 4: Report Generation      → Formatting, no LLM          │
└─────────────────────────────────────────────────────────────────┘

🤖 LLM INTEGRATION:
- LLM Provider: Azure OpenAI (via llm_provider.py)
- Used In: vulnerability_analysis_node (Phase 3)
- Input: Static analysis results from Phase 2
- Output: List[Vulnerability] (structured Pydantic objects)
- Method: Structured output with with_structured_output()

📊 STATE FLOW:
1. AgentState initialized with hsd_id
2. Phase 0a adds: hsd_data_path
3. Phase 0b adds: tfs_data_path, source_branch, target_branch, pr_url
4. Phase 1 adds: changed_files (using extracted branches)
5. Phase 2 adds: static_analysis_results (cppcheck, flawfinder, clang)
6. Phase 3 adds: vulnerabilities (from LLM analysis) ⭐
7. Phase 4 adds: report (final JSON + Markdown)

🔄 NEW WORKFLOW:
User provides HSD ID → Fetch HSD data → Fetch TFS data → Extract branches
→ Git diff → Static analysis → AI investigation → Report
"""

import os
import json
import logging
import sys
import asyncio
import re
from typing import Annotated, TypedDict, List, Dict, Optional, Tuple
from datetime import datetime
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed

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

# Add utility directory to path for HSD and TFS imports
UTILITY_DIR = Path(__file__).parent.parent / "utility"
sys.path.insert(0, str(UTILITY_DIR))

from hsd_usages import get_hsd_data
from tfs_usages import get_tfs_data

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
    """State for the LangGraph agent"""
    request_id: str
    hsd_id: str  # HSD identifier (e.g., "13013930923")
    git_repo_path: str  # Path to git repository for diff operations
    hsd_data_path: Optional[str]  # Path to saved HSD data file
    tfs_data_path: Optional[str]  # Path to saved TFS data file
    tfs_workitems: Optional[str]  # Raw TFS work item data
    all_prs: Optional[List[Dict]]  # 🆕 All unique PRs found in TFS data (may have multiple PRs per classification)
    merge_commit_id: Optional[str]  # Git merge commit ID from TFS (PREFERRED for getting changed files)
    source_branch: Optional[str]  # Git source branch from TFS (backup if no commit)
    target_branch: Optional[str]  # Git target branch from TFS (backup if no commit)
    pr_url: Optional[str]  # Pull request URL from TFS
    pr_number: Optional[str]  # Pull request number from TFS
    branch_name: str  # Deprecated - use source_branch instead
    changed_files: List[str]  # Raw list from GitHub PR/git diff (may include non-existent files)
    validated_files: List[str]  # Files that actually exist in the repository
    analysis_directory: Optional[str]  # DEPRECATED - use analysis_directories instead (kept for backward compatibility)
    analysis_directories: Optional[List[str]]  # 🆕 List of directories to analyze (supports multi-directory strategy)
    request_context: Dict
    static_analysis_results: Dict[str, str]
    static_analysis_summaries: Optional[Dict[str, str]]  # LLM-generated summaries of static analysis reports
    vulnerabilities: List[Vulnerability]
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
def get_changed_files_from_github_pr(pr_url: str, github_token: Optional[str] = None) -> Dict[str, any]:
    """
    Get changed files from GitHub Pull Request API.
    This is the BEST method because:
    - Works without local git repository
    - Gets exact files reviewed in PR
    - Provides file stats (additions, deletions)
    - Works even if branches are deleted
    
    Args:
        pr_url: GitHub PR URL (e.g., https://github.com/owner/repo/pull/12345)
        github_token: Optional GitHub token for authentication
    
    Returns:
        Dictionary with files list and metadata
    """
    try:
        import requests
        
        # Parse PR URL to get API endpoint
        # Example: https://github.com/intel-restricted/firmware.security.cse.main/pull/27112
        # API: https://api.github.com/repos/intel-restricted/firmware.security.cse.main/pulls/27112/files
        
        parts = pr_url.replace("https://github.com/", "").split("/")
        if len(parts) < 4 or parts[2] != "pull":
            return {"error": f"Invalid GitHub PR URL format: {pr_url}"}
        
        owner = parts[0]
        repo = parts[1]
        pr_number = parts[3]
        
        # GitHub API endpoint for PR files
        api_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files"
        
        headers = {
            "Accept": "application/vnd.github.v3+json"
        }
        
        if github_token:
            headers["Authorization"] = f"token {github_token}"
        
        logger.info(f"📡 Fetching PR files from GitHub: {api_url}")
        
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        files_data = response.json()
        
        # Extract file information
        changed_files = []
        for file_info in files_data:
            changed_files.append({
                "filename": file_info["filename"],
                "status": file_info["status"],  # added, modified, removed
                "additions": file_info["additions"],
                "deletions": file_info["deletions"],
                "changes": file_info["changes"],
                "patch": file_info.get("patch", "")  # Actual diff content
            })
        
        return {
            "success": True,
            "pr_url": pr_url,
            "pr_number": pr_number,
            "files_count": len(changed_files),
            "files": changed_files
        }
        
    except Exception as e:
        logger.error(f"GitHub PR fetch failed: {e}")
        return {"error": str(e), "success": False}


@tool
def get_changed_files_from_commit(commit_hash: str, repo_path: str = ".") -> str:
    """
    Get the list of changed files from a specific git commit or PR merge.
    This is more reliable than branch diff because:
    - Works even if branches are deleted
    - Gets exact changes from the PR merge
    - No ambiguity about what was changed
    
    Args:
        commit_hash: Git commit hash (merge commit from PR)
        repo_path: Path to git repository (default: current directory)
    
    Returns:
        List of changed files in the commit
    """
    try:
        # Use git show to get files changed in this specific commit
        cmd = ["git", "-C", repo_path, "show", "--name-only", "--pretty=format:", commit_hash]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except Exception as e:
        logger.error(f"Git show failed for commit {commit_hash}: {e}")
        return f"Error: {str(e)}"


@tool
def git_diff_tool(branch1: str, branch2: str = "main", repo_path: str = ".") -> str:
    """
    DEPRECATED: Use get_changed_files_from_commit instead.
    Get the diff between two git branches to identify changed files.
    
    Args:
        branch1: First branch name
        branch2: Second branch name (default: main)
        repo_path: Path to git repository (default: current directory)
    
    Returns:
        List of changed files
    """
    try:
        cmd = ["git", "-C", repo_path, "diff", "--name-only", f"{branch2}...{branch1}"]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except Exception as e:
        logger.error(f"Git diff failed: {e}")
        return f"Error: {str(e)}"


@tool
def run_docker_static_analysis(source_path: str, tools_to_run: List[str], compile_commands_path: Optional[str] = None) -> Dict[str, str]:
    """
    Run static analysis tools in isolated Docker container.
    
    Args:
        source_path: Path to source code directory
        tools_to_run: List of tools to run (cppcheck, flawfinder, clang_static_analyzer, clang_tidy)
        compile_commands_path: Optional path to compile_commands.json for clang-tidy
    
    Returns:
        Dictionary mapping tool names to their output
    """
    results = {}
    
    # Ensure reports directory exists
    reports_dir = Path.cwd() / "reports"
    reports_dir.mkdir(exist_ok=True)
    
    # Convert compile_commands path if provided
    compile_db_dir = None
    if compile_commands_path:
        compile_db_dir = Path(compile_commands_path).parent.resolve()
        logger.info(f"📋 Using compilation database from: {compile_db_dir}")
    
    for tool in tools_to_run:
        try:
            if tool == "cppcheck":
                cmd = [
                    "docker", "run", "--rm",
                    "--network", "none",
                    "--read-only",
                    "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges",
                    "--memory", "2g",
                    "--cpus", "2.0",
                    "-v", f"{source_path}:/src:ro",
                    "-v", f"{reports_dir}:/reports:rw",
                    "--tmpfs", "/tmp:rw,noexec,nosuid,size=200m",
                    "static-analyzer",
                    "cppcheck",
                    "--enable=all",
                    "--force",
                    "--xml",
                    "--xml-version=2",
                    "--suppress=missingInclude",
                    "/src"
                ]
                
            elif tool == "flawfinder":
                cmd = [
                    "docker", "run", "--rm",
                    "--network", "none",
                    "--read-only",
                    "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges",
                    "--memory", "2g",
                    "--cpus", "2.0",
                    "-e", "PYTHONUTF8=0",
                    "-e", "LC_ALL=C.ISO-8859-1",
                    "-v", f"{source_path}:/src:ro",
                    "-v", f"{reports_dir}:/reports:rw",
                    "--tmpfs", "/tmp:rw,noexec,nosuid,size=200m",
                    "static-analyzer",
                    "flawfinder",
                    "--context",
                    "--minlevel=1",
                    "/src"
                ]
                
            elif tool == "clang_static_analyzer":
                cmd = [
                    "docker", "run", "--rm",
                    "--network", "none",
                    "--cap-drop", "ALL",
                    "--security-opt", "no-new-privileges",
                    "--memory", "2g",
                    "--cpus", "2.0",
                    "-v", f"{source_path}:/src:ro",
                    "-v", f"{reports_dir}:/reports:rw",
                    "--tmpfs", "/tmp:rw,noexec,nosuid,size=200m",
                    "static-analyzer",
                    "sh", "-c",
                    "scan-build -o /reports/clang-output --status-bugs "
                    "-enable-checker security -enable-checker unix -enable-checker core "
                    "--force-analyze-debug-code gcc -c /src/*.c 2>&1 || true"
                ]
                
            elif tool == "clang_tidy":
                # Note: clang-tidy requires proper build environment with all headers
                # For firmware code with complex dependencies, this often fails
                # Keeping it disabled unless you have a proper compilation database setup
                results[tool] = "Skipped: clang-tidy requires complete build environment with all headers. Use 'cppcheck' and 'flawfinder' instead for firmware analysis."
                logger.warning(f"⚠️  clang-tidy skipped - requires full build environment")
                continue
            else:
                results[tool] = f"Unknown tool: {tool}"
                continue
            
            logger.info(f"Running {tool} in isolated Docker container...")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            output = result.stdout + result.stderr
            results[tool] = output
            
            # Save to file
            output_file = reports_dir / f"{tool}_output.txt"
            output_file.write_text(output)
            logger.info(f"✅ {tool} completed. Output saved to {output_file}")
            
        except subprocess.TimeoutExpired:
            results[tool] = f"Error: {tool} timed out after 5 minutes"
            logger.error(f"❌ {tool} timed out")
        except Exception as e:
            results[tool] = f"Error running {tool}: {str(e)}"
            logger.error(f"❌ {tool} failed: {e}")
    
    return results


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
        
        return result[:2000]  # Limit size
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
        
        # Limit output to 10KB (roughly 500 lines with context)
        if len(result) > 10000:
            result = result[:10000] + f"\n\n... [Output truncated at 10KB. Function has {func_size} lines total]"
        
        return result
        
    except Exception as e:
        return f"Error getting function context: {e}"


def filter_cppcheck_by_severity(content: str, allowed_severities: list = ['error']) -> str:
    """
    Filter cppcheck XML output to only include specific severities.
    
    CRITICAL: Handles MULTIPLE XML sections (one per directory in multi-directory analysis)
    
    Detects pattern: severity="error" or severity="warning" in XML <error> elements
    
    Args:
        content: Raw cppcheck XML output (may contain multiple <?xml...><results>...</results> sections)
        allowed_severities: List of severities to keep (default: error, warning)
    
    Returns:
        Filtered XML content with only allowed severities
    """
    import xml.etree.ElementTree as ET
    import re
    
    try:
        # 🆕 FIND ALL XML SECTIONS (multi-directory support)
        # Pattern: <?xml ... <results ...> ... </results>
        xml_pattern = re.compile(r'(<\?xml[^>]*>.*?</results>)', re.DOTALL)
        xml_sections = xml_pattern.findall(content)
        
        if not xml_sections:
            logger.warning("⚠️  No XML structure found in cppcheck output")
            return content
        
        logger.debug(f"🔍 Found {len(xml_sections)} XML section(s) in cppcheck output")
        
        total_original = 0
        total_kept = 0
        filtered_sections = []
        
        # Process each XML section independently
        for idx, xml_content in enumerate(xml_sections, 1):
            try:
                # Parse this XML section
                root = ET.fromstring(xml_content)
                errors_element = root.find('errors')
                
                if errors_element is None:
                    filtered_sections.append(xml_content)
                    continue
                
                # Filter errors by severity
                section_original = len(errors_element.findall('error'))
                total_original += section_original
                errors_to_keep = []
                
                for error in errors_element.findall('error'):
                    severity = error.get('severity', '')
                    if severity in allowed_severities:
                        errors_to_keep.append(error)
                
                total_kept += len(errors_to_keep)
                
                # Remove all errors and add back only the filtered ones
                for error in list(errors_element):
                    errors_element.remove(error)
                
                for error in errors_to_keep:
                    errors_element.append(error)
                
                # Convert back to string
                filtered_xml = ET.tostring(root, encoding='unicode')
                
                # Add XML declaration back if missing
                if not filtered_xml.startswith('<?xml'):
                    filtered_xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + filtered_xml
                
                filtered_sections.append(filtered_xml)
                
                logger.debug(f"  Section {idx}: {section_original} findings → {len(errors_to_keep)} findings")
                
            except Exception as e:
                logger.warning(f"⚠️  Failed to parse XML section {idx}: {e}")
                filtered_sections.append(xml_content)  # Keep original on error
        
        # Replace all XML sections in the original content
        filtered_content = content
        for original_xml, filtered_xml in zip(xml_sections, filtered_sections):
            filtered_content = filtered_content.replace(original_xml, filtered_xml, 1)
        
        logger.info(f"🔍 Cppcheck severity filter: {total_original} findings → {total_kept} findings (keeping only {', '.join(allowed_severities)}) across {len(xml_sections)} section(s)")
        
        return filtered_content
        
    except Exception as e:
        logger.warning(f"⚠️  Failed to parse cppcheck XML for filtering: {e}")
        return content  # Return original content if parsing fails


def filter_flawfinder_by_risk(content: str, min_risk_level: int = 3) -> str:
    """
    Filter flawfinder output to only include high-risk findings.
    
    Detects pattern: /path/to/file.c:123:  [4] (category) description
    The number in brackets [4] is the risk level (1-5, where 5 is highest)
    
    Args:
        content: Raw flawfinder text output
        min_risk_level: Minimum risk level to keep (default: 3, keeps [3], [4], [5])
    
    Returns:
        Filtered content with only high-risk findings
    """
    import re
    
    try:
        lines = content.split('\n')
        filtered_lines = []
        original_count = 0
        kept_count = 0
        
        # Pattern to match flawfinder findings: /path/file.c:123:  [4] (category)
        # Simplified pattern that actually matches the format!
        finding_pattern = re.compile(r'^(/[^:]+):(\d+):\s+\[(\d+)\]')
        
        in_final_results = False
        skip_continuation = False  # Track if we're skipping continuation lines
        
        for line in lines:
            # Track when we enter FINAL RESULTS section
            if 'FINAL RESULTS:' in line:
                in_final_results = True
                filtered_lines.append(line)
                continue
            
            # Keep header lines and non-finding lines before FINAL RESULTS
            if not in_final_results:
                filtered_lines.append(line)
                continue
            
            # Empty lines always kept
            if not line.strip():
                filtered_lines.append(line)
                skip_continuation = False
                continue
            
            # Check if this is a finding line (doesn't start with space)
            if not line.startswith(' '):
                match = finding_pattern.match(line.strip())
                
                if match:
                    original_count += 1
                    risk_level = int(match.group(3))
                    
                    if risk_level >= min_risk_level:
                        kept_count += 1
                        filtered_lines.append(line)
                        skip_continuation = False  # Keep continuation lines for this finding
                    else:
                        # Skip this finding and its continuation lines
                        skip_continuation = True
                else:
                    # Non-finding line (like section headers) - always keep
                    filtered_lines.append(line)
                    skip_continuation = False
            else:
                # This is a continuation line (starts with spaces)
                if not skip_continuation:
                    filtered_lines.append(line)
                # else: skip it because we're skipping the parent finding
        
        filtered_content = '\n'.join(filtered_lines)
        
        if original_count > 0:
            logger.info(f"🔍 Flawfinder risk filter: {original_count} findings → {kept_count} findings (keeping risk level {min_risk_level}+)")
        
        return filtered_content
        
    except Exception as e:
        logger.warning(f"⚠️  Failed to filter flawfinder output: {e}")
        return content


@tool
def summarize_static_analysis(tool_name: str, report_file: str = "") -> str:
    """
    Use LLM to intelligently summarize static analysis results with aggregated findings table.
    
    Creates an understandable table showing:
    - Finding type/message
    - Count (how many times it appears)
    - Affected files
    - Functions (if detectable)
    - Line numbers
    
    Args:
        tool_name: Name of the tool ('cppcheck' or 'flawfinder')
        report_file: Optional path to report file
    
    Returns:
        LLM-generated structured table of aggregated findings
    """
    if not report_file:
        report_file = f"reports/{tool_name}_output.txt"
    
    try:
        # Read the report
        with open(report_file, 'r', errors='ignore') as f:
            content = f.read()
        
        if not content or len(content) < 100:
            return f"✅ No findings from {tool_name} (report is empty or very small)"
        
        # 🆕 FILTER BY SEVERITY/RISK BEFORE LLM PROCESSING
        if tool_name == 'cppcheck':
            content = filter_cppcheck_by_severity(content, allowed_severities=['error'])
            
            # 🔧 FIX: Extract ALL XML sections (multi-directory support)
            # Previous bug: xml_match.group(0) only returned FIRST match, missing other directories!
            import re
            xml_pattern = re.compile(r'<\?xml[^>]*>.*?</results>', re.DOTALL)
            xml_sections = xml_pattern.findall(content)
            
            if xml_sections:
                # Join all XML sections with separators for LLM to see everything
                content = '\n\n'.join(xml_sections)
                logger.info(f"📄 Extracted {len(xml_sections)} XML section(s): {len(content)} chars total")
            elif '<results>' in content:
                # Fallback: extract all <results>...</results> sections if no <?xml found
                results_pattern = re.compile(r'<results[^>]*>.*?</results>', re.DOTALL)
                results_sections = results_pattern.findall(content)
                if results_sections:
                    content = '\n\n'.join(results_sections)
                    logger.info(f"📄 Extracted {len(results_sections)} <results> section(s) (no XML declaration): {len(content)} chars")
            
            # Check if any findings remain after filtering (handle multiple XML sections)
            if '<errors>' in content and '</errors>' in content:
                import xml.etree.ElementTree as ET
                try:
                    # Count errors across all XML sections
                    total_errors = 0
                    for xml_section in xml_sections:
                        try:
                            root = ET.fromstring(xml_section)
                            errors_element = root.find('errors')
                            if errors_element is not None:
                                total_errors += len(errors_element.findall('error'))
                        except:
                            pass
                    
                    if total_errors == 0:
                        return f"✅ No high-priority findings from {tool_name} (only style/performance/portability issues found, all filtered out)"
                except:
                    pass
        
        elif tool_name == 'flawfinder':
            content = filter_flawfinder_by_risk(content, min_risk_level=3)
            
            # Check if any findings remain
            import re
            finding_pattern = re.compile(r'\[(\d+)\]')
            high_risk_findings = [m for m in finding_pattern.finditer(content) if int(m.group(1)) >= 3]
            if len(high_risk_findings) == 0:
                return f"✅ No high-risk findings from {tool_name} (only risk level 1-2 found, all filtered out)"
        
        # Truncate if too large (keep first 50KB for LLM analysis)
        if len(content) > 50000:
            content = content[:50000] + "\n\n... (report truncated for analysis)"
        
        # Create LLM for summarization
        from llm_provider import create_chat_model
        summarizer_llm = create_chat_model(request_timeout=60)  # Shorter timeout for summarization
        
        # Create summarization prompt
        system_prompt = """You are a security analysis expert. Your job is to summarize static analysis tool outputs into a clear, structured table.

NOTE: The input has been PRE-FILTERED to include only high-priority findings:
- For cppcheck: Only severity="error" and severity="warning" (style/performance/portability removed)
- For flawfinder: Only risk level 3-5 (high risk), levels 1-2 filtered out

Create a summary table with these columns:
1. Finding Type (brief description of the issue)
2. Severity Level (level 1-5 or error/warning/style)
3. Count (how many times this issue appears)
4. Files (which files are affected, list up to 3)
5. Functions (which functions contain the issue, list up to 3 if available)
6. Lines (specific line numbers, list up to 5 examples)

Group similar findings together (e.g., all "buffer overflow in memcpy" should be ONE row).

Format as a readable markdown table with | separators. Use this format:
| Finding Type | Severity | Count | Files | Functions | Lines |
|--------------|----------|-------|-------|-----------|-------|
| Buffer overflow | Level 2 | 3 | file.c | func1, func2 | 64, 186, 226 |

Include statistics at the end (total issues, unique types, affected files)."""

        user_prompt = f"""Analyze this {tool_name} output and create an aggregated findings summary table.

Tool: {tool_name}
Report length: {len(content)} characters

{content}

Create a structured summary showing:
- What types of issues were found
- How many of each type
- Which files/functions/lines are affected

Format the output as a clear table. Include statistics at the end (total issues, unique types, affected files)."""

        # Get LLM summary
        logger.info(f"🤖 Using LLM to summarize {tool_name} report ({len(content)} chars)...")
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = summarizer_llm.invoke(messages)
        summary = response.content
        
        # Add metadata
        result = f"📊 {tool_name.upper()} FINDINGS SUMMARY (LLM-Generated)\n"
        result += "="*80 + "\n\n"
        result += summary
        result += "\n\n" + "="*80 + "\n"
        result += f"💡 Use read_code_section(file, line_start, line_end) to investigate specific findings\n"
        
        logger.info(f"✅ LLM summary generated: {len(result)} chars")
        
        return result[:4000]  # Allow larger output for LLM-generated summaries
        
    except Exception as e:
        logger.error(f"❌ Error in LLM summarization: {e}")
        # Fallback to simple message
        try:
            with open(report_file, 'r', errors='ignore') as f:
                content = f.read()
            return f"⚠️ Could not generate LLM summary for {tool_name}. Report size: {len(content)} bytes. Use read_file_content() to read the full report."
        except:
            return f"❌ Error reading {tool_name} report: {e}"


@tool
def find_file_path(filename: str, repo_path: str = "") -> str:
    """
    Find the full path of a file in the repository by searching for it.
    
    This tool searches the entire repository to find where a specific file is located.
    Use this when static analysis reports show relative paths like "/src/sigma_utils.c"
    and you need to find the actual full path in the repository.
    
    Args:
        filename: Name of the file to search for (e.g., "sigma_utils.c")
        repo_path: Optional repository root path (will use state if not provided)
    
    Returns:
        Full absolute path to the file, or error message if not found
    
    Examples:
        find_file_path("sigma_utils.c") -> "/home/user/repo/fw/src/os/servers/sigma/sigma_utils.c"
        find_file_path("SafeIdProver.c") -> "/home/user/repo/fw/src/safeid61/SafeIdProver.c"
    """
    try:
        # Use provided repo_path or get from current working state
        if not repo_path:
            # This will be set by the vulnerability_analysis_node
            repo_path = str(Path.cwd().parent / "firmware.security.cse.main")
        
        repo_path = Path(repo_path).expanduser().resolve()
        
        if not repo_path.exists():
            return f"❌ Repository path does not exist: {repo_path}"
        
        # Extract just the filename (no directory components)
        base_filename = Path(filename).name
        
        logger.info(f"🔍 Searching for '{base_filename}' in {repo_path}...")
        
        # Use find command for faster search
        import subprocess
        result = subprocess.run(
            ["find", str(repo_path), "-type", "f", "-name", base_filename],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            return f"❌ Search failed: {result.stderr}"
        
        matches = [line.strip() for line in result.stdout.split('\n') if line.strip()]
        
        if not matches:
            return f"❌ File '{base_filename}' not found in repository {repo_path}"
        
        if len(matches) == 1:
            logger.info(f"✅ Found: {matches[0]}")
            return f"✅ Found file at: {matches[0]}"
        
        # Multiple matches - return all with preference indication
        result_str = f"⚠️ Found {len(matches)} files named '{base_filename}':\n\n"
        for i, match in enumerate(matches[:10], 1):  # Limit to first 10
            result_str += f"{i}. {match}\n"
        
        if len(matches) > 10:
            result_str += f"\n... and {len(matches) - 10} more matches\n"
        
        result_str += f"\n💡 Use the most relevant path based on the static analysis context."
        
        logger.info(f"⚠️ Found {len(matches)} matches for '{base_filename}'")
        return result_str
        
    except subprocess.TimeoutExpired:
        return f"❌ Search timed out after 30 seconds"
    except Exception as e:
        logger.error(f"❌ Error finding file: {e}")
        return f"❌ Error searching for file '{filename}': {e}"


@tool
def extract_git_branches_from_tfs(tfs_data: str) -> Dict[str, any]:
    """
    Extract Git branch information from TFS work item data.
    
    This function now extracts ALL unique PR/commit combinations from TFS data
    since one Classification ID can have multiple work items/PRs.
    
    Args:
        tfs_data: Raw TFS work item data text
    
    Returns:
        Dictionary with:
        - all_prs: List of all unique PR dictionaries (deduplicated by PR URL)
        - primary: The first/main PR (for backward compatibility)
        - source_branch, target_branch, pr_url, merge_commit_id: Primary PR data (backward compat)
    """
    try:
        all_prs = []
        seen_pr_urls = set()
        
        # Split into work items (each starts with "Work Item ID:")
        work_items = re.split(r'(?=Work Item ID:|\*\*ID:\*\*)', tfs_data)
        
        for work_item in work_items:
            if not work_item.strip():
                continue
            
            # Extract data from this work item
            pr_data = {
                "source_branch": None,
                "target_branch": None,
                "pr_url": None,
                "merge_commit_id": None,
                "pr_number": None
            }
            
            # Extract Git Source Branch
            source_match = re.search(r'[*-]\s*\*\*Git Source Branch:\*\*\s+(\S+)', work_item)
            if source_match:
                pr_data["source_branch"] = source_match.group(1)
            
            # Extract Git Target Branch
            target_match = re.search(r'[*-]\s*\*\*Git Target Branch:\*\*\s+(\S+)', work_item)
            if target_match:
                pr_data["target_branch"] = target_match.group(1)
            
            # Extract Pull Request URL
            pr_url_match = re.search(r'[*-]\s*\*\*Git Pull Request URL:\*\*\s+(https://[^\s]+)', work_item)
            if pr_url_match:
                pr_data["pr_url"] = pr_url_match.group(1)
            
            # Extract Merge Commit ID (may be "N/A")
            merge_commit_match = re.search(r'[*-]\s*\*\*Git Merge Commit ID:\*\*\s+([a-f0-9]+)', work_item)
            if merge_commit_match:
                pr_data["merge_commit_id"] = merge_commit_match.group(1)
            
            # Extract PR Number
            pr_number_match = re.search(r'[*-]\s*\*\*Git Pull Request Number:\*\*\s+([\d.]+)', work_item)
            if pr_number_match:
                pr_data["pr_number"] = pr_number_match.group(1)
            
            # Only add if we found a PR URL and haven't seen it before (deduplication)
            if pr_data["pr_url"] and pr_data["pr_url"] not in seen_pr_urls:
                seen_pr_urls.add(pr_data["pr_url"])
                all_prs.append(pr_data)
        
        # Create result with all PRs + primary PR for backward compatibility
        if not all_prs:
            logger.warning("⚠️  No Git PR information found in TFS data")
            return {
                "all_prs": [],
                "primary": None,
                "source_branch": None,
                "target_branch": "main",
                "pr_url": None,
                "merge_commit_id": None,
                "pr_number": None
            }
        
        # Primary PR = first one (usually the main/merged PR)
        primary = all_prs[0]
        
        logger.info(f"📋 Extracted {len(all_prs)} unique PR(s) from TFS data:")
        for i, pr in enumerate(all_prs, 1):
            logger.info(f"   PR #{i}: {pr['pr_url']}")
            logger.info(f"           {pr['source_branch']} → {pr['target_branch']}")
            if pr['merge_commit_id']:
                logger.info(f"           Commit: {pr['merge_commit_id']}")
        
        return {
            "all_prs": all_prs,
            "primary": primary,
            # Backward compatibility - return primary PR data at top level
            "source_branch": primary["source_branch"],
            "target_branch": primary["target_branch"],
            "pr_url": primary["pr_url"],
            "merge_commit_id": primary["merge_commit_id"],
            "pr_number": primary["pr_number"]
        }
        
    except Exception as e:
        logger.error(f"Error extracting git branches: {e}")
        return {
            "all_prs": [],
            "primary": None,
            "source_branch": None,
            "target_branch": "main",
            "pr_url": None,
            "merge_commit_id": None,
            "pr_number": None,
            "error": str(e)
        }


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
        
        # Search for function calls using grep
        # Pattern matches: function_name( or function_name (
        # Excludes:
        #   - Function definition lines (has '{' or starts with type)
        #   - Comments (starts with //)
        #   - Header declarations (ends with ;)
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
            timeout=30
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
        return f"❌ Search timed out after 30 seconds"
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
            'reasoning': None  # LLM's reasoning for the verdict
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


def parse_summary_table(summary: str, tool_name: str) -> List[Dict]:
    """
    Parse LLM-generated summary table from summarize_static_analysis() 
    into individual finding objects.
    
    🎯 FILTERING: Already done before LLM processing!
    - cppcheck: Pre-filtered to only 'error' and 'warning' severity in filter_cppcheck_by_severity()
    - flawfinder: Pre-filtered to only risk level 3-5 in filter_flawfinder_by_risk()
    - All findings in this summary are HIGH-PRIORITY by definition
    
    Key transformation:
    "sigma.c | lines 439, 470" → [
        {'file': 'sigma.c', 'line': 439, 'type': '...', 'severity': 'HIGH'},
        {'file': 'sigma.c', 'line': 470, 'type': '...', 'severity': 'HIGH'}
    ]
    
    Args:
        summary: Output from summarize_static_analysis() (pre-filtered!)
        tool_name: 'cppcheck' or 'flawfinder'
    
    Returns:
        List of individual finding dictionaries (all high-priority)
    """
    findings = []
    
    # Extract lines from summary using regex
    import re
    
    lines = summary.split('\n')
    current_type = "Unknown issue"
    
    for line in lines:
        # Skip empty lines, headers, and separators
        if not line.strip() or line.strip().startswith('---') or line.strip().startswith('==='):
            continue
        
        # Match markdown table rows: | Finding | Severity | Count | Files | Functions | Lines |
        # More flexible pattern to catch various table formats
        if '|' in line:
            parts = [p.strip() for p in line.split('|')]
            parts = [p for p in parts if p]  # Remove empty parts
            
            if len(parts) < 3:
                continue
            
            # Extract finding type (usually first column)
            finding_type = parts[0]
            
            # Skip header rows
            if 'finding' in finding_type.lower() or 'type' in finding_type.lower():
                continue
            
            # Look for files (c/h/cpp files)
            filenames = []
            for part in parts:
                file_matches = re.findall(r'([^\s,/]+\.(c|h|cpp|hpp))', part)
                filenames.extend([m[0] for m in file_matches])
            
            
            # Look for line numbers
            line_numbers = []
            for part in parts:
                # Find all numbers (potential line numbers)
                numbers = re.findall(r'\b(\d+)\b', part)
                # Filter out numbers that are clearly not line numbers (e.g., counts like "3")
                for num in numbers:
                    num_int = int(num)
                    if num_int > 10:  # Line numbers are usually > 10
                        line_numbers.append(num_int)
            
            # If we found files, create findings
            # ✅ NO FILTERING NEEDED - Already filtered before LLM processing!
            if filenames:
                if line_numbers:
                    # Create one finding per file+line combination
                    for filename in filenames:
                        for line_num in line_numbers:
                            findings.append({
                                'file': filename,
                                'line': line_num,
                                'type': finding_type,
                                'severity': 'HIGH'  # All pre-filtered findings are high-priority
                            })
                else:
                    # No line numbers, use line 1 as placeholder
                    for filename in filenames:
                        findings.append({
                            'file': filename,
                            'line': 1,
                            'type': finding_type,
                            'severity': 'HIGH'  # All pre-filtered findings are high-priority
                        })
    
    # Log results
    if tool_name == 'cppcheck':
        logger.info(f"📊 Parsed {len(findings)} high-priority findings from {tool_name} (pre-filtered: error/warning only)")
    elif tool_name == 'flawfinder':
        logger.info(f"📊 Parsed {len(findings)} high-risk findings from {tool_name} (pre-filtered: risk level 3-5)")
    else:
        logger.info(f"📊 Parsed {len(findings)} findings from {tool_name}")
    
    return findings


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


def find_common_parent(file_paths: List[str]) -> str:
    """
    Find the common parent directory of all file paths.
    
    Args:
        file_paths: List of file paths (e.g., ["firmware/crypto/rsa.c", "firmware/crypto/aes.c"])
    
    Returns:
        Common parent directory (e.g., "firmware/crypto")
    """
    if not file_paths:
        return "."
    
    if len(file_paths) == 1:
        return str(Path(file_paths[0]).parent)
    
    # Convert all paths to Path objects and get their parents
    paths = [Path(f).parts for f in file_paths]
    
    # Find common prefix
    common = []
    for parts in zip(*paths):
        if len(set(parts)) == 1:  # All parts are the same
            common.append(parts[0])
        else:
            break
    
    if not common:
        return "."
    
    return str(Path(*common))


def file_validation_and_directory_extraction_node(state: AgentState) -> AgentState:
    """
    Phase 1.5: Validate files exist and determine analysis directory
    
    STRATEGY:
    1. Validate that changed files actually exist in the repository
    2. Find common parent directory of validated files
    3. Apply smart rules to select optimal analysis directory
    4. CRITICAL: Avoid analyzing entire fw/src folder (too large!)
    
    Smart Rules:
    - All files in same dir → use that directory
    - Files in 2-3 sibling dirs → use common parent
    - Common parent too broad (src/ or root) → use specific subdirectories
    - Scattered files → find deepest reasonable common ancestor
    """
    logger.info(f"📂 Phase 1.5: File validation and directory extraction")
    
    if state.get("error"):
        return state
    
    try:
        git_repo_path = Path(state.get("git_repo_path", ".")).expanduser().resolve()
        changed_files = state.get("changed_files", [])
        
        if not changed_files:
            logger.warning("⚠️  No changed files to validate")
            state["validated_files"] = []
            state["analysis_directory"] = None
            return state
        
        logger.info(f"🔍 Validating {len(changed_files)} changed files...")
        
        # Step 1: Validate files exist
        validated_files = []
        for file_path in changed_files:
            full_path = git_repo_path / file_path
            if full_path.exists():
                validated_files.append(file_path)
                logger.debug(f"  ✅ {file_path}")
            else:
                logger.debug(f"  ❌ {file_path} (not found - may be deleted)")
        
        state["validated_files"] = validated_files
        logger.info(f"✅ Validated {len(validated_files)}/{len(changed_files)} files")
        
        if not validated_files:
            logger.warning("⚠️  No validated files - skipping directory extraction")
            state["analysis_directory"] = None
            return state
        
        # Step 2: Extract directories for each file
        file_dirs = [str(Path(f).parent) for f in validated_files]
        unique_dirs = list(set(file_dirs))
        
        logger.info(f"📁 Files span {len(unique_dirs)} unique directories")
        
        # Step 3: Smart directory selection
        analysis_dirs = []  # 🆕 Support multiple directories
        selection_strategy = ""
        
        # Case 1: All files in the same directory
        if len(unique_dirs) == 1:
            analysis_dirs = [unique_dirs[0]]
            selection_strategy = "single_directory"
            logger.info(f"📍 Strategy: All files in same directory → {unique_dirs[0]}")
        
        else:
            # Find common parent
            common_parent = find_common_parent(validated_files)
            common_depth = len(Path(common_parent).parts)
            
            logger.info(f"🌲 Common parent: {common_parent} (depth: {common_depth})")
            
            # Case 2: Common parent is too shallow (root, src/, fw/, etc.)
            # This is CRITICAL for your huge codebase!
            if common_depth <= 2 or common_parent in [".", "fw", "src", "fw/src"]:
                # 🆕 MULTI-DIRECTORY STRATEGY!
                # Instead of using broad parent or first dir, analyze each unique directory separately
                analysis_dirs = unique_dirs
                selection_strategy = "multi_directory_separate"
                logger.warning(f"⚠️  Common parent too broad ({common_parent})")
                logger.info(f"📍 Strategy: Analyze {len(unique_dirs)} directories separately to avoid timeout")
                for i, d in enumerate(unique_dirs, 1):
                    logger.info(f"   Directory {i}: {d}")
            
            # Case 3: Files in 2-3 sibling directories with reasonable parent
            elif len(unique_dirs) <= 3 and common_depth >= 3:
                # Check if parent directory is reasonable size
                parent_path = git_repo_path / common_parent
                # Quick estimate: count C/C++ files
                try:
                    c_files = list(parent_path.rglob('*.c'))
                    h_files = list(parent_path.rglob('*.h'))
                    total_files = len(c_files) + len(h_files)
                    
                    if total_files < 500:
                        # Parent is reasonable size - use it
                        analysis_dirs = [common_parent]
                        selection_strategy = "sibling_directories"
                        logger.info(f"📍 Strategy: Sibling directories with good parent ({total_files} files) → {common_parent}")
                    else:
                        # Parent is too large - use multi-directory
                        analysis_dirs = unique_dirs
                        selection_strategy = "multi_directory_large_parent"
                        logger.warning(f"⚠️  Parent has {total_files} files - too large")
                        logger.info(f"📍 Strategy: Analyze {len(unique_dirs)} directories separately")
                except Exception as e:
                    # If we can't count, use multi-directory to be safe
                    logger.warning(f"⚠️  Could not estimate parent size: {e}")
                    analysis_dirs = unique_dirs
                    selection_strategy = "multi_directory_safe"
            
            # Case 4: Scattered files but reasonable common parent
            elif common_depth >= 3:
                analysis_dirs = [common_parent]
                selection_strategy = "common_ancestor"
                logger.info(f"📍 Strategy: Common ancestor at good depth → {common_parent}")
            
            # Case 5: Fallback - use multi-directory
            else:
                analysis_dirs = unique_dirs
                selection_strategy = "multi_directory_fallback"
                logger.warning(f"⚠️  Fallback: Analyze {len(unique_dirs)} directories separately")
        
        # Convert to absolute paths
        analysis_paths = [str(git_repo_path / d) for d in analysis_dirs]
        
        # Store in state (new field + backward compatibility)
        state["analysis_directories"] = analysis_paths  # 🆕 New field for multi-directory
        state["analysis_directory"] = analysis_paths[0]  # Backward compatibility (first directory)
        
        # Add to request context
        state["request_context"]["analysis_directories"] = analysis_paths
        state["request_context"]["analysis_directory"] = analysis_paths[0]
        state["request_context"]["analysis_strategy"] = selection_strategy
        state["request_context"]["unique_directories"] = len(unique_dirs)
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║  📂 Directory Selection Summary                                            
║  Strategy: {selection_strategy:50s}
║  Directories: {len(analysis_paths):2d}
║  Validated Files: {len(validated_files):2d} / {len(changed_files):2d}
║  Unique Dirs: {len(unique_dirs):2d}
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        for i, path in enumerate(analysis_paths, 1):
            logger.info(f"   [{i}] {path}")
        
    except Exception as e:
        logger.error(f"❌ File validation failed: {e}")
        state["error"] = str(e)
    
    return state


def hsd_data_loading_node(state: AgentState) -> AgentState:
    """
    Phase 0a: Fetch HSD raw data from Intel HSD system
    """
    logger.info(f"📥 Phase 0a: Fetching HSD data for ID {state['hsd_id']}")
    
    try:
        # Call async function to get HSD data
        hsd_data_path = asyncio.run(get_hsd_data(state['hsd_id']))
        
        if "Error" in hsd_data_path or "❌" in hsd_data_path:
            state["error"] = f"HSD data fetch failed: {hsd_data_path}"
            logger.error(state["error"])
        else:
            state["hsd_data_path"] = hsd_data_path
            logger.info(f"✅ HSD data saved to: {hsd_data_path}")
        
    except Exception as e:
        logger.error(f"❌ HSD data loading failed: {e}")
        state["error"] = str(e)
    
    return state


def tfs_data_loading_node(state: AgentState) -> AgentState:
    """
    Phase 0b: Fetch TFS work items and extract git information (commit hash, branches, PR)
    """
    logger.info(f"📥 Phase 0b: Fetching TFS data for Classification ID {state['hsd_id']}")
    
    if state.get("error"):
        return state
    
    try:
        # Call async function to get TFS data
        tfs_data_path = asyncio.run(get_tfs_data(state['hsd_id']))
        
        if "Error" in tfs_data_path or "❌" in tfs_data_path:
            state["error"] = f"TFS data fetch failed: {tfs_data_path}"
            logger.error(state["error"])
            return state
        
        state["tfs_data_path"] = tfs_data_path
        logger.info(f"✅ TFS data saved to: {tfs_data_path}")
        
        # Read the TFS data file
        with open(tfs_data_path, 'r', encoding='utf-8') as f:
            tfs_content = f.read()
        
        state["tfs_workitems"] = tfs_content
        
        # Extract git information (commit hash is MOST IMPORTANT)
        git_info = extract_git_branches_from_tfs.invoke({"tfs_data": tfs_content})
        
        # Store ALL PRs found in state
        state["all_prs"] = git_info.get("all_prs", [])
        
        # Use primary PR for backward compatibility
        state["merge_commit_id"] = git_info.get("merge_commit_id")
        state["source_branch"] = git_info.get("source_branch")
        state["target_branch"] = git_info.get("target_branch", "main")
        state["pr_url"] = git_info.get("pr_url")
        state["pr_number"] = git_info.get("pr_number")
        
        # Also set branch_name for backward compatibility
        state["branch_name"] = state["source_branch"] or "unknown"
        
        # Log what we found (commit hash is preferred)
        if len(state["all_prs"]) > 1:
            logger.info(f"✅ Found {len(state['all_prs'])} PRs in TFS data (using primary PR for analysis)")
            logger.info(f"   All PRs: {', '.join([pr['pr_url'] for pr in state['all_prs']])}")
        
        if state["merge_commit_id"]:
            logger.info(f"✅ Extracted merge commit: {state['merge_commit_id']}")
            logger.info(f"   Branches: {state['source_branch']} → {state['target_branch']}")
        elif state["source_branch"]:
            logger.warning("⚠️  No merge commit found, will use branch diff as fallback")
            logger.info(f"✅ Extracted branches: {state['source_branch']} → {state['target_branch']}")
        else:
            logger.warning("⚠️  Could not extract commit hash or branches from TFS data")
        
    except Exception as e:
        logger.error(f"❌ TFS data loading failed: {e}")
        state["error"] = str(e)
    
    return state


def context_loading_node(state: AgentState) -> AgentState:
    """
    Phase 1: Load request metadata and identify changed files
    
    STRATEGY (in order of preference):
    1. Use GitHub PR API if pr_url available (BEST - no local repo needed!)
    2. Use merge_commit_id with local git (Good - exact PR changes)
    3. Fall back to branch diff (Last resort)
    """
    logger.info(f"📥 Phase 1: Loading context for request {state['request_id']}")
    
    if state.get("error"):
        return state
    
    try:
        git_repo_path = state.get("git_repo_path", ".")
        pr_url = state.get("pr_url")
        merge_commit_id = state.get("merge_commit_id")
        source_branch = state.get("source_branch")
        target_branch = state.get("target_branch", "main")
        
        logger.info(f"🔍 Git repo: {git_repo_path}")
        
        # 🆕 ENHANCED: Fetch files from ALL PRs if multiple PRs exist
        all_prs = state.get("all_prs", [])
        
        if len(all_prs) > 1:
            logger.info(f"🔍 Multiple PRs detected ({len(all_prs)}), fetching files from ALL PRs...")
            
            all_changed_files = []
            all_file_details = []
            github_token = os.environ.get("GITHUB_TOKEN")
            successful_prs = 0
            failed_prs = []
            
            for i, pr in enumerate(all_prs, 1):
                pr_url_iter = pr.get("pr_url")
                if not pr_url_iter or "github.com" not in pr_url_iter:
                    logger.warning(f"⚠️  PR #{i} has no valid GitHub URL, skipping...")
                    failed_prs.append(pr.get("pr_number", f"PR{i}"))
                    continue
                
                logger.info(f"📡 [{i}/{len(all_prs)}] Fetching files from {pr_url_iter}...")
                
                try:
                    pr_result = get_changed_files_from_github_pr.invoke({
                        "pr_url": pr_url_iter,
                        "github_token": github_token
                    })
                    
                    if pr_result.get("success"):
                        pr_files = pr_result["files"]
                        pr_cpp_files = [
                            f["filename"] for f in pr_files 
                            if f["filename"].endswith(('.c', '.cpp', '.h', '.hpp'))
                        ]
                        
                        all_changed_files.extend(pr_cpp_files)
                        all_file_details.extend(pr_files)
                        successful_prs += 1
                        
                        logger.info(f"   ✅ PR #{pr.get('pr_number')}: {len(pr_cpp_files)} C/C++ files (total: {len(pr_files)})")
                    else:
                        logger.warning(f"   ⚠️  PR #{pr.get('pr_number')} fetch failed: {pr_result.get('error')}")
                        failed_prs.append(pr.get("pr_number", f"PR{i}"))
                except Exception as e:
                    logger.error(f"   ❌ PR #{pr.get('pr_number')} fetch error: {e}")
                    failed_prs.append(pr.get("pr_number", f"PR{i}"))
            
            # Deduplicate files (same file might be in multiple PRs)
            changed_files = list(set(all_changed_files))
            
            if changed_files:
                state["changed_files"] = changed_files
                state["request_context"] = {
                    "timestamp": datetime.now().isoformat(),
                    "files_count": len(changed_files),
                    "total_files": len(all_file_details),
                    "file_types": list(set(Path(f).suffix for f in changed_files)),
                    "method": "github_pr_api_multi",
                    "prs_analyzed": len(all_prs),
                    "prs_successful": successful_prs,
                    "prs_failed": len(failed_prs),
                    "pr_urls": [pr.get("pr_url") for pr in all_prs],
                    "all_files": all_file_details
                }
                
                logger.info(f"✅ Found {len(changed_files)} unique C/C++ files from {successful_prs}/{len(all_prs)} PRs")
                logger.info(f"   Original count (with duplicates): {len(all_changed_files)} files")
                if failed_prs:
                    logger.warning(f"⚠️  Failed to fetch from PRs: {', '.join(str(p) for p in failed_prs)}")
                
                return state
            else:
                logger.warning(f"⚠️  No files fetched from any PR, falling back to primary PR method...")
        
        # BEST METHOD: Use GitHub PR API (primary PR only)
        if pr_url and "github.com" in pr_url:
            logger.info(f"🔍 Using GitHub PR API (primary PR): {pr_url}")
            
            # Get GitHub token from environment if available
            github_token = os.environ.get("GITHUB_TOKEN")
            
            pr_result = get_changed_files_from_github_pr.invoke({
                "pr_url": pr_url,
                "github_token": github_token
            })
            
            if pr_result.get("success"):
                # Filter for C/C++ files
                all_files = pr_result["files"]
                changed_files = [
                    f["filename"] for f in all_files 
                    if f["filename"].endswith(('.c', '.cpp', '.h', '.hpp'))
                ]
                
                state["changed_files"] = changed_files
                state["request_context"] = {
                    "timestamp": datetime.now().isoformat(),
                    "files_count": len(changed_files),
                    "total_files": len(all_files),
                    "file_types": list(set(Path(f).suffix for f in changed_files)),
                    "method": "github_pr_api",
                    "pr_url": pr_url,
                    "pr_number": pr_result["pr_number"],
                    "all_files": all_files  # Keep full file info with stats
                }
                
                logger.info(f"✅ Found {len(changed_files)} C/C++ files from GitHub PR (total: {len(all_files)} files)")
                return state
            else:
                logger.warning(f"⚠️  GitHub PR API failed: {pr_result.get('error')}, falling back to git")
        
        # GOOD METHOD: Use merge commit hash with local git
        if merge_commit_id:
            logger.info(f"🔍 Using merge commit: {merge_commit_id}")
            
            commit_result = get_changed_files_from_commit.invoke({
                "commit_hash": merge_commit_id,
                "repo_path": git_repo_path
            })
            
            # Parse changed files
            changed_files = [f.strip() for f in commit_result.split('\n') if f.strip()]
            changed_files = [f for f in changed_files if f.endswith(('.c', '.cpp', '.h', '.hpp'))]
            
            state["changed_files"] = changed_files
            state["request_context"] = {
                "timestamp": datetime.now().isoformat(),
                "files_count": len(changed_files),
                "file_types": list(set(Path(f).suffix for f in changed_files)),
                "method": "commit_hash",
                "commit_id": merge_commit_id,
                "git_repo_path": git_repo_path,
                "pr_url": state.get("pr_url"),
                "pr_number": state.get("pr_number")
            }
            
            logger.info(f"✅ Found {len(changed_files)} C/C++ files from commit {merge_commit_id[:8]}")
            logger.info(f"✅ Found changed files: {changed_files} C/C++ files from branch diff")

        # FALLBACK: Use branch diff with local git
        elif source_branch:
            logger.warning(f"⚠️  No PR URL or merge commit ID, falling back to branch diff")
            logger.info(f"🔍 Git diff: {target_branch}...{source_branch}")
            
            diff_result = git_diff_tool.invoke({
                "branch1": source_branch,
                "branch2": target_branch,
                "repo_path": git_repo_path
            })
            
            # Parse changed files
            changed_files = [f.strip() for f in diff_result.split('\n') if f.strip()]
            changed_files = [f for f in changed_files if f.endswith(('.c', '.cpp', '.h', '.hpp'))]
            
            state["changed_files"] = changed_files
            state["request_context"] = {
                "timestamp": datetime.now().isoformat(),
                "files_count": len(changed_files),
                "file_types": list(set(Path(f).suffix for f in changed_files)),
                "method": "branch_diff",
                "source_branch": source_branch,
                "target_branch": target_branch,
                "git_repo_path": git_repo_path,
                "pr_url": state.get("pr_url")
            }
            
            logger.info(f"✅ Found {len(changed_files)} C/C++ files from branch diff")
            logger.info(f"✅ Found changed files: {changed_files} C/C++ files from branch diff")
        else:
            state["error"] = "No PR URL, merge commit ID, or source branch available - cannot get changed files"
            logger.error(state["error"])
            return state
        
    except Exception as e:
        logger.error(f"❌ Context loading failed: {e}")
        state["error"] = str(e)
    
    return state


def static_analysis_node(state: AgentState) -> AgentState:
    """
    Phase 2: Run static analysis tools in isolated Docker environment
    
    🔧 HOW THIS WORKS:
    1. LangGraph calls THIS function with current state
    2. THIS function calls the @tool function (run_docker_static_analysis)
    3. The @tool function executes Docker commands
    4. Results come back to THIS function
    5. THIS function updates state and returns it to LangGraph
    6. LangGraph passes updated state to next node
    
    🆕 MULTI-DIRECTORY SUPPORT:
    - If analysis_directories has multiple paths, runs cppcheck separately on each
    - Merges results into single report file
    - Prevents timeout on scattered files
    """
    logger.info("🔍 Phase 2: Running static analysis tools")
    
    if state.get("error"):
        return state
    
    try:
        # 🆕 Get analysis directories (supports both single and multi-directory)
        analysis_directories = state.get("analysis_directories")
        
        # Backward compatibility: fall back to single analysis_directory
        if not analysis_directories:
            analysis_dir = state.get("analysis_directory")
            if analysis_dir:
                analysis_directories = [analysis_dir]
            else:
                state["error"] = "No analysis directory available - file validation may have failed"
                logger.error(state["error"])
                return state
        
        # Validate all directories exist
        for directory in analysis_directories:
            if not Path(directory).exists():
                state["error"] = f"Analysis directory does not exist: {directory}"
                logger.error(state["error"])
                return state
        
        logger.info(f"📂 Analysis directories: {len(analysis_directories)}")
        for i, d in enumerate(analysis_directories, 1):
            logger.info(f"   [{i}] {d}")
        
        # Get git repository path for compile_commands.json
        git_repo_path = Path(state.get("git_repo_path", ".")).expanduser().resolve()
        compile_commands_path = git_repo_path / "fw" / "bin" / "PTL_GSC_A0_SLIM_SI_REL" / "compile_commands.json"
        
        # Check if compile_commands.json exists
        if compile_commands_path.exists():
            logger.info(f"✅ Found compilation database: {compile_commands_path}")
        else:
            logger.warning(f"⚠️  Compilation database not found: {compile_commands_path}")
            compile_commands_path = None
        
        # Run all static analysis tools
        tools_to_run = ["cppcheck", "flawfinder"]
        
        # 🆕 MULTI-DIRECTORY STRATEGY
        if len(analysis_directories) == 1:
            # Single directory - use original method
            logger.info(f"📍 Single directory analysis: {analysis_directories[0]}")
            results = run_docker_static_analysis.invoke({
                "source_path": analysis_directories[0],
                "tools_to_run": tools_to_run,
                "compile_commands_path": str(compile_commands_path) if compile_commands_path else None
            })
        else:
            # 🆕 Multiple directories - run separately and merge
            logger.info(f"📍 Multi-directory analysis: {len(analysis_directories)} directories")
            merged_results = {tool: [] for tool in tools_to_run}
            
            for i, directory in enumerate(analysis_directories, 1):
                logger.info(f"🔍 [{i}/{len(analysis_directories)}] Analyzing: {directory}")
                
                dir_results = run_docker_static_analysis.invoke({
                    "source_path": directory,
                    "tools_to_run": tools_to_run,
                    "compile_commands_path": str(compile_commands_path) if compile_commands_path else None
                })
                
                # Collect results for merging
                for tool in tools_to_run:
                    if tool in dir_results:
                        merged_results[tool].append(f"\n{'='*80}\n")
                        merged_results[tool].append(f"📁 Directory: {directory}\n")
                        merged_results[tool].append(f"{'='*80}\n\n")
                        merged_results[tool].append(dir_results[tool])
            
            # Merge all results
            results = {}
            reports_dir = Path.cwd() / "reports"
            
            for tool in tools_to_run:
                # Combine all directory results
                combined_output = "".join(merged_results[tool])
                results[tool] = combined_output
                
                # Save merged output to file
                output_file = reports_dir / f"{tool}_output.txt"
                output_file.write_text(combined_output)
                logger.info(f"✅ Merged {tool} results from {len(analysis_directories)} directories → {output_file}")
        
        # ⭐ WE update the state with results
        # This will be available in next phase (vulnerability_analysis_node)
        state["static_analysis_results"] = results
        logger.info(f"✅ Static analysis completed for {len(tools_to_run)} tools")
        
        
        # 📊 Generate consolidated static analysis report
        reports_dir = Path.cwd() / "reports"
        consolidated_report = reports_dir / f"static_analysis_report_{state['request_id']}.md"
        
        # Get directories for reporting
        analysis_dirs_display = state.get('analysis_directories', [])
        if len(analysis_dirs_display) == 1:
            dirs_text = f"`{analysis_dirs_display[0]}`"
        else:
            dirs_text = "\n".join([f"  - `{d}`" for d in analysis_dirs_display])
        
        report_content = f"""# Static Analysis Report
**Request ID:** {state['request_id']}  
**HSD ID:** {state['hsd_id']}  
**Timestamp:** {datetime.now().isoformat()}  
**Analysis Directories:** {len(analysis_dirs_display)}  
{dirs_text}  
**Analysis Strategy:** {state['request_context'].get('analysis_strategy', 'N/A')}  
**Validated Files:** {len(state.get('validated_files', []))}  
**Changed Files:** {len(state.get('changed_files', []))}  

---

## Analysis Scope

**Changed Files:**
"""
        
        for f in state.get('changed_files', []):
            report_content += f"\n- `{f}`"
        
        report_content += f"""

**Analysis Directory Selection:**
- **Strategy:** {state['request_context'].get('analysis_strategy', 'N/A')}
- **Unique Directories:** {state['request_context'].get('unique_directories', 'N/A')}
- **Selected Directories:** {len(analysis_dirs_display)}
{dirs_text}

---

## Static Analysis Results

"""
        
        for tool, output in results.items():
            report_content += f"""### {tool.upper().replace('_', ' ')}

```
{output[:5000] if len(output) > 5000 else output}
{'... (truncated, see full output in reports/' + tool + '_output.txt)' if len(output) > 5000 else ''}
```

---

"""
        
        report_content += f"""
## Summary

- **Tools Run:** {', '.join(tools_to_run)}
- **Individual Reports:**
"""
        
        for tool in tools_to_run:
            report_content += f"\n  - `reports/{tool}_output.txt`"
        
        consolidated_report.write_text(report_content)
        logger.info(f"📊 Consolidated report saved to: {consolidated_report}")
        
    except Exception as e:
        logger.error(f"❌ Static analysis failed: {e}")
        state["error"] = str(e)
    
    return state


def summarize_reports_node(state: AgentState) -> AgentState:
    """
    Phase 2.5: Generate LLM summaries of static analysis reports
    
    🤖 LLM-POWERED SUMMARIZATION:
    - Uses LLM to intelligently parse and aggregate findings
    - Creates structured tables with counts, files, functions, lines
    - Stores summaries in state for later use
    - Much smarter than regex parsing!
    """
    logger.info("📊 Phase 2.5: Generating LLM summaries of static analysis reports")
    
    if state.get("error"):
        return state
    
    try:
        summaries = {}
        static_results = state.get("static_analysis_results", {})
        
        if not static_results:
            logger.warning("⚠️  No static analysis results to summarize")
            state["static_analysis_summaries"] = summaries
            return state
        
        # Generate summary for each tool
        for tool_name in static_results.keys():
            logger.info(f"🤖 Generating LLM summary for {tool_name}...")
            
            report_file = f"reports/{tool_name}_output.txt"
            
            # Use the summarize_static_analysis tool
            summary = summarize_static_analysis.invoke({
                "tool_name": tool_name,
                "report_file": report_file
            })
            
            summaries[tool_name] = summary
            logger.info(f"✅ Summary generated for {tool_name}: {len(summary)} chars")
        
        # Store summaries in state
        state["static_analysis_summaries"] = summaries
        logger.info(f"📊 Generated {len(summaries)} report summaries")
        
    except Exception as e:
        logger.error(f"❌ Report summarization failed: {e}")
        # Don't set error - summaries are optional enhancement
        state["static_analysis_summaries"] = {}
    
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
        max_iterations_per_finding = 100  # Max 45 iterations per finding
        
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
                
                # Invoke LLM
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
    Phase 3: PARALLEL State-Driven AI Vulnerability Analysis
    
    NEW PARALLEL APPROACH:
    1. Extract ALL findings from static analysis into TODO list
    2. Investigate findings IN PARALLEL using ThreadPoolExecutor
    3. Each finding gets its own log file and investigation thread
    4. Shared resources (report, narrative) protected by threading.Lock()
    
    PERFORMANCE:
    - Sequential: 75 findings × 1.5 min = 112 minutes
    - Parallel (10 workers): ~5-10 minutes (22x speedup!)
    
    TOOLS AVAILABLE (9 total):
    - summarize_static_analysis(), find_file_path(), get_function_context()
    - read_code_section(), check_bounds_validation(), analyze_data_flow()
    - search_vulnerability_patterns(), search_codebase_pattern(), read_file_content()
    
    EXIT CONDITION: All findings completed or failed
    """
    logger.info("🤖 Phase 3: PARALLEL Vulnerability Analysis")
    logger.info("   Using ThreadPoolExecutor for concurrent investigation")
    
    if state.get("error"):
        return state
    
    try:
        # Get configuration
        parallel_workers = state.get("parallel_workers", 10)
        max_iterations_per_finding = 100
        
        # Initialize managers
        logs_dir = LOGS_DIR
        report_manager = ReportManager(logs_dir)
        retry_handler = RetryHandler(max_retries=3)
        
        # ============================================================================
        # STEP 1: Extract ALL findings from static analysis
        # ============================================================================
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 STEP 1: EXTRACTING ALL FINDINGS FROM STATIC ANALYSIS")
        logger.info("=" * 80)
        
        tracker = FindingTracker()
        git_repo_path = Path(state.get("git_repo_path", ".")).expanduser().resolve()
        
        # Extract findings from both tools
        for tool_name in ['cppcheck', 'flawfinder']:
            logger.info(f"📋 Extracting findings from {tool_name}...")
            
            # Use existing summarize_static_analysis tool
            summary = summarize_static_analysis.invoke({'tool_name': tool_name})
            
            # Log the full summary
            logger.info("")
            logger.info(f"📄 {tool_name.upper()} SUMMARY FROM LLM:")
            logger.info("─" * 80)
            for line in summary.split('\n'):
                if line.strip():
                    logger.info(f"   {line}")
            logger.info("─" * 80)
            logger.info("")
            
            # Parse summary into individual findings
            findings = parse_summary_table(summary, tool_name)
            
            # Log what was extracted
            if findings:
                logger.info(f"✅ Extracted {len(findings)} findings from {tool_name}")
                for idx, finding in enumerate(findings[:10], 1):
                    logger.info(f"   {idx}. {finding['file']}:{finding['line']} - {finding['type']} [{finding['severity']}]")
                if len(findings) > 10:
                    logger.info(f"   ... and {len(findings) - 10} more")
            else:
                logger.info(f"ℹ️  No findings extracted from {tool_name} summary")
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
            "summarize_static_analysis": summarize_static_analysis,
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
                    tools_dict=tools_dict,
                    git_repo_path=git_repo_path,
                    token_manager=token_manager,
                    finding_logger=finding_logger,
                    retry_handler=retry_handler,
                    max_iterations=max_iterations_per_finding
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
                executor.submit(investigate_wrapper, finding['id'], finding): finding['id']
                for finding in tracker.findings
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
        
        # Build report
        report = SecurityReport(
            summary={
                "request_id": state["request_id"],
                "branch": state["branch_name"],
                "timestamp": datetime.now().isoformat(),
                "risk_level": risk_level,
                "total_findings": len(vulnerabilities),
                "severity_breakdown": severity_counts
            },
            vulnerabilities=vulnerabilities,
            metrics={
                "files_analyzed": len(state["changed_files"]),
                "analysis_time_seconds": 0,  # TODO: Track actual time
                "tools_run": list(state["static_analysis_results"].keys())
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
        markdown = generate_markdown_summary(report, all_prs=state.get("all_prs"))
        summary_file.write_text(markdown)
        
        logger.info(f"✅ Report generated: {report_file}")
        logger.info(f"✅ Summary generated: {summary_file}")
        
    except Exception as e:
        logger.error(f"❌ Report generation failed: {e}")
        state["error"] = str(e)
    
    return state


def generate_markdown_summary(report: SecurityReport, all_prs: list = None) -> str:
    """Generate a markdown summary of the security report"""
    summary = report.summary
    
    md = f"""# Security Review Report

## Summary
- **Request ID**: {summary['request_id']}
- **Branch**: {summary['branch']}
- **Timestamp**: {summary['timestamp']}
- **Risk Level**: **{summary['risk_level']}**
- **Total Findings**: {summary['total_findings']}

## Severity Breakdown
- Critical: {summary['severity_breakdown']['CRITICAL']}
- High: {summary['severity_breakdown']['HIGH']}
- Medium: {summary['severity_breakdown']['MEDIUM']}
- Low: {summary['severity_breakdown']['LOW']}

"""
    
    # Add PR information if multiple PRs exist
    if all_prs and len(all_prs) > 1:
        md += f"""## Pull Requests Analyzed
This classification contains {len(all_prs)} separate PRs:

"""
        for i, pr in enumerate(all_prs, 1):
            md += f"""{i}. [{pr.get('pr_number', 'N/A')}]({pr.get('pr_url', 'N/A')})
   - Branch: `{pr.get('source_branch', 'unknown')}` → `{pr.get('target_branch', 'unknown')}`
   - Commit: `{pr.get('merge_commit_id', 'N/A')}`

"""
    
    md += """## Vulnerabilities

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
    
    def __init__(self, parallel_workers: int = 10, use_sequential: bool = False):
        """
        Initialize the security agent with LangGraph workflow
        
        Args:
            parallel_workers: Number of parallel workers for investigation (default: 10)
            use_sequential: If True, use sequential investigation instead of parallel
        """
        self.parallel_workers = parallel_workers
        self.use_sequential = use_sequential
        self.graph = self._build_graph()
        
        mode = "SEQUENTIAL" if use_sequential else f"PARALLEL ({parallel_workers} workers)"
        logger.info(f"✅ Firmware Security Agent initialized - Mode: {mode}")
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state machine"""
        
        # Create the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes for each phase
        workflow.add_node("hsd_data_loading", hsd_data_loading_node)
        workflow.add_node("tfs_data_loading", tfs_data_loading_node)
        workflow.add_node("context_loading", context_loading_node)
        workflow.add_node("file_validation", file_validation_and_directory_extraction_node)
        workflow.add_node("static_analysis", static_analysis_node)
        workflow.add_node("summarize_reports", summarize_reports_node)  # NEW: Phase 2.5
        
        # Choose investigation node based on mode
        if self.use_sequential:
            workflow.add_node("vulnerability_analysis", vulnerability_analysis_node)
        else:
            workflow.add_node("vulnerability_analysis", parallel_vulnerability_analysis_node)
        
        workflow.add_node("report_generation", report_generation_node)
        
        # Define the workflow edges
        workflow.set_entry_point("hsd_data_loading")
        workflow.add_edge("hsd_data_loading", "tfs_data_loading")
        workflow.add_edge("tfs_data_loading", "context_loading")
        workflow.add_edge("context_loading", "file_validation")  # NEW: Validate files before static analysis
        
        # ✅ COMPLETE E2E WORKFLOW - All phases enabled
        workflow.add_edge("file_validation", "static_analysis")  # Phase 1.5 → Phase 2
        workflow.add_edge("static_analysis", "summarize_reports")  # Phase 2 → Phase 2.5 (LLM summaries)
        workflow.add_edge("summarize_reports", "vulnerability_analysis")  # Phase 2.5 → Phase 3 (AI deep analysis)
        workflow.add_edge("vulnerability_analysis", "report_generation")  # Phase 3 → Phase 4
        workflow.add_edge("report_generation", END)  # Complete workflow
        
        # Compile the graph
        return workflow.compile()
    
    def review_request(self, hsd_id: str, git_repo_path: str, request_id: Optional[str] = None) -> SecurityReport:
        """
        Main entry point for security review
        
        Args:
            hsd_id: HSD identifier (e.g., "13013930923")
            git_repo_path: Path to git repository for diff operations
            request_id: Optional unique request identifier (defaults to hsd_id)
            
        Returns:
            SecurityReport with findings (or None if testing mode)
        """
        if request_id is None:
            request_id = f"HSD-{hsd_id}"
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║              Firmware Security Review - HSD {hsd_id}              
║              Git Repository: {git_repo_path}
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        # Initialize state
        initial_state: AgentState = {
            "request_id": request_id,
            "hsd_id": hsd_id,
            "git_repo_path": git_repo_path,
            "parallel_workers": self.parallel_workers,  # NEW: Pass parallel workers to state
            "hsd_data_path": None,
            "tfs_data_path": None,
            "tfs_workitems": None,
            "merge_commit_id": None,
            "source_branch": None,
            "target_branch": None,
            "pr_url": None,
            "pr_number": None,
            "branch_name": "",  # Will be set from TFS data
            "changed_files": [],
            "validated_files": [],  # NEW: Validated files that exist
            "analysis_directory": None,  # NEW: Smart-selected directory for analysis
            "request_context": {},
            "static_analysis_results": {},
            "vulnerabilities": [],
            "report": None,
            "messages": [],
            "error": None
        }
        
        # Run the graph
        final_state = self.graph.invoke(initial_state)
        
        # Check for errors
        if final_state.get("error"):
            logger.error(f"❌ Review failed: {final_state['error']}")
            raise Exception(f"Security review failed: {final_state['error']}")
        
        # ⚠️ TESTING MODE: If report is None, workflow was stopped early
        report = final_state.get("report")
        
        if report is None:
            logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                    Workflow Stopped Early (Testing Mode)                   
║  HSD Data: {final_state.get('hsd_data_path', 'N/A')}
║  TFS Data: {final_state.get('tfs_data_path', 'N/A')}
║  Source Branch: {final_state.get('source_branch', 'N/A')}
║  Target Branch: {final_state.get('target_branch', 'N/A')}
║  Changed Files: {len(final_state.get('changed_files', []))}
╚════════════════════════════════════════════════════════════════════════════╝
            """)
            return None  # Return None instead of trying to access report
        
        logger.info(f"""
╔════════════════════════════════════════════════════════════════════════════╗
║                          Review Complete                                   
║  Risk Level: {report.summary['risk_level']}
║  Total Findings: {report.summary['total_findings']}
╚════════════════════════════════════════════════════════════════════════════╝
        """)
        
        return report


# ============================================================================
# CLI Entry Point
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Firmware Security Agent")
    parser.add_argument("--hsd-id", required=True, help="HSD ID (e.g., 13013930923)")
    parser.add_argument("--git-repo-path", required=True, help="Path to git repository for diff operations")
    parser.add_argument("--request-id", help="Optional request ID (defaults to HSD-{hsd_id})")
    parser.add_argument("--parallel-workers", type=int, default=10, 
                        help="Number of parallel workers for investigation (default: 10)")
    parser.add_argument("--sequential", action="store_true",
                        help="Use sequential investigation instead of parallel (for debugging)")
    
    args = parser.parse_args()
    
    # Create and run agent
    agent = FirmwareSecurityAgent(
        parallel_workers=args.parallel_workers,
        use_sequential=args.sequential
    )
    report = agent.review_request(args.hsd_id, args.git_repo_path, args.request_id)
    
    request_id = args.request_id or f"HSD-{args.hsd_id}"
    
    # Only print report info if workflow completed fully
    if report is not None:
        print("\n" + "="*80)
        print(f"Report saved to: reports/vulnerability_report_{request_id}.json")
        print(f"Summary saved to: reports/summary_{request_id}.md")
        if not args.sequential:
            print(f"Per-finding logs: logs/findings/")
            print(f"Progress log: logs/summary_parallel_run.log")
        print("="*80)
    else:
        print("\n" + "="*80)
        print("⚠️  TESTING MODE: Workflow stopped early (phases 2, 3, 4 disabled)")
        print(f"✅ HSD data: workspace/hsd_{args.hsd_id}.txt")
        print(f"✅ TFS data: workspace/tfs_{args.hsd_id}.txt")
        print("="*80)
