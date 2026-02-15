#!/usr/bin/env python3
"""
Parallel Investigation Module for Firmware Security Agent
Enables concurrent investigation of multiple findings using ThreadPoolExecutor
"""

import logging
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from threading import Lock
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

logger = logging.getLogger(__name__)


# ============================================================================
# Per-Finding Logger
# ============================================================================

class FindingLogger:
    """
    Individual logger for each finding investigation
    Creates dedicated log file: logs/findings/{finding_id}_investigation.log
    """
    
    def __init__(self, finding_id: str, logs_dir: Path):
        self.finding_id = finding_id
        self.log_file = logs_dir / "findings" / f"{finding_id}_investigation.log"
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize log file
        with open(self.log_file, 'w', encoding='utf-8') as f:
            f.write(f"{'='*80}\n")
            f.write(f"Investigation Log: {finding_id}\n")
            f.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*80}\n\n")
    
    def log(self, message: str, level: str = "INFO"):
        """Write log message to finding-specific log file"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(f"[{timestamp}] {level}: {message}\n")
    
    def iteration(self, iteration: int, max_iterations: int):
        """Log iteration start"""
        self.log(f"\n{'─'*80}")
        self.log(f"Iteration {iteration}/{max_iterations}")
        self.log(f"{'─'*80}")
    
    def llm_thinking(self, content: str):
        """Log LLM's reasoning"""
        self.log(f"\n💭 LLM THINKING:")
        for line in content.split('\n'):
            self.log(f"   {line}")
    
    def tool_call(self, tool_name: str, args: Dict, result: str):
        """Log tool execution"""
        self.log(f"\n🛠️  TOOL: {tool_name}")
        self.log(f"   Arguments: {args}")
        result_preview = result[:200] if len(result) > 200 else result
        self.log(f"   Result: {result_preview}{'...' if len(result) > 200 else ''}")
    
    def verdict(self, verdict: str, reasoning: str, evidence: str):
        """Log final verdict"""
        self.log(f"\n{'='*80}")
        self.log(f"🎯 VERDICT: {verdict}")
        self.log(f"{'='*80}")
        self.log(f"Reasoning: {reasoning}")
        self.log(f"Evidence: {evidence}")
        self.log(f"{'='*80}\n")
    
    def error(self, error: str):
        """Log error"""
        self.log(f"\n❌ ERROR: {error}", level="ERROR")
    
    def complete(self, iterations_used: int):
        """Mark investigation complete"""
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(f"\n{'='*80}\n")
            f.write(f"Investigation completed in {iterations_used} iterations\n")
            f.write(f"Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*80}\n")


# ============================================================================
# Thread-Safe Report Manager
# ============================================================================

class ReportManager:
    """
    Thread-safe manager for shared resources:
    - vulnerability_report.json (findings verdicts)
    - investigation_narrative.log (human-readable summary)
    """
    
    def __init__(self, logs_dir: Path):
        self.logs_dir = logs_dir
        self.report_lock = Lock()
        self.narrative_lock = Lock()
        self.narrative_file = logs_dir / "investigation_narrative.log"
        
        # Initialize narrative log
        with open(self.narrative_file, 'w', encoding='utf-8') as f:
            f.write(f"{'='*100}\n")
            f.write(f"📖 PARALLEL SECURITY CODE REVIEW - INVESTIGATION NARRATIVE\n")
            f.write(f"{'='*100}\n")
            f.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"This log explains the AI's investigation in human-readable language.\n")
            f.write(f"Each finding is investigated in parallel by a separate worker.\n")
            f.write(f"{'='*100}\n\n")
    
    def update_narrative(self, finding_id: str, finding_info: Dict, verdict: str, reasoning: str):
        """Thread-safe update to narrative log"""
        with self.narrative_lock:
            with open(self.narrative_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'─'*100}\n")
                f.write(f"📍 Finding: {finding_id}\n")
                f.write(f"{'─'*100}\n")
                f.write(f"  File: {finding_info['file']}:{finding_info['line']}\n")
                f.write(f"  Type: {finding_info['type']}\n")
                f.write(f"  Severity: {finding_info['severity']}\n")
                f.write(f"  Tool: {finding_info['tool']}\n\n")
                
                if verdict == "REAL_VULNERABILITY":
                    f.write(f"🔍 FINDING: REAL VULNERABILITY CONFIRMED\n")
                else:
                    f.write(f"💡 DECISION: Marked as {verdict}\n")
                
                f.write(f"   Reason: {reasoning}\n")
                f.write(f"{'─'*100}\n\n")
    
    def update_vulnerability_report(self, finding_id: str, verdict_data: Dict):
        """Thread-safe update to vulnerability report structure"""
        # This would update the actual report JSON
        # For now, we'll just log it
        with self.report_lock:
            logger.info(f"✅ [{finding_id}] Verdict: {verdict_data['verdict']}")


# ============================================================================
# Progress Tracker
# ============================================================================

class ProgressTracker:
    """
    Real-time progress tracking for parallel investigations
    Writes to logs/summary_parallel_run.log
    """
    
    def __init__(self, total_findings: int, logs_dir: Path):
        self.total_findings = total_findings
        self.completed = 0
        self.in_progress = set()
        self.failed = set()
        self.start_time = time.time()
        self.lock = Lock()
        self.log_file = logs_dir / "summary_parallel_run.log"
        
        # Initialize progress log
        with open(self.log_file, 'w', encoding='utf-8') as f:
            f.write(f"{'='*80}\n")
            f.write(f"Parallel Investigation Progress Tracker\n")
            f.write(f"{'='*80}\n")
            f.write(f"Total Findings: {total_findings}\n")
            f.write(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"{'='*80}\n\n")
    
    def start_finding(self, finding_id: str):
        """Mark finding as in progress"""
        with self.lock:
            self.in_progress.add(finding_id)
            self._update_log()
    
    def complete_finding(self, finding_id: str, success: bool = True):
        """Mark finding as completed"""
        with self.lock:
            if finding_id in self.in_progress:
                self.in_progress.remove(finding_id)
            
            if success:
                self.completed += 1
            else:
                self.failed.add(finding_id)
            
            self._update_log()
    
    def _update_log(self):
        """Update progress log file"""
        elapsed = time.time() - self.start_time
        avg_time = elapsed / self.completed if self.completed > 0 else 0
        remaining = self.total_findings - self.completed - len(self.failed)
        eta = avg_time * remaining if avg_time > 0 else 0
        
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(f"\n[{datetime.now().strftime('%H:%M:%S')}] Progress Update\n")
            f.write(f"  Completed: {self.completed}/{self.total_findings} ({self.completed/self.total_findings*100:.1f}%)\n")
            f.write(f"  In Progress: {len(self.in_progress)}\n")
            f.write(f"  Failed: {len(self.failed)}\n")
            f.write(f"  Elapsed: {elapsed:.1f}s\n")
            f.write(f"  Avg Time/Finding: {avg_time:.1f}s\n")
            f.write(f"  ETA: {eta:.1f}s\n")
            
            if self.in_progress:
                f.write(f"  Currently Investigating: {', '.join(list(self.in_progress)[:5])}")
                if len(self.in_progress) > 5:
                    f.write(f" ... and {len(self.in_progress) - 5} more")
                f.write("\n")
    
    def get_summary(self) -> str:
        """Get final summary"""
        with self.lock:
            elapsed = time.time() - self.start_time
            return f"""
╔════════════════════════════════════════════════════════════════════════════╗
║  ✅ Parallel Investigation Complete                                         
║  Total Findings: {self.total_findings:3d}
║  Completed: {self.completed:3d}
║  Failed: {len(self.failed):3d}
║  Total Time: {elapsed:.1f}s
║  Avg Time/Finding: {elapsed/self.completed if self.completed > 0 else 0:.1f}s
╚════════════════════════════════════════════════════════════════════════════╝
"""


# ============================================================================
# Retry Logic with Exponential Backoff
# ============================================================================

class RetryHandler:
    """
    Handles retries for Azure OpenAI rate limits
    Implements exponential backoff: 1s, 2s, 4s
    """
    
    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
    
    def execute_with_retry(self, func, *args, **kwargs):
        """Execute function with exponential backoff retry"""
        for attempt in range(1, self.max_retries + 1):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_str = str(e).lower()
                
                # Check if it's a rate limit error
                if '429' in error_str or 'rate limit' in error_str or 'too many requests' in error_str:
                    if attempt < self.max_retries:
                        wait_time = 2 ** (attempt - 1)  # 1s, 2s, 4s
                        logger.warning(f"⚠️  Rate limit hit, retrying in {wait_time}s... (attempt {attempt}/{self.max_retries})")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"❌ Rate limit exceeded after {self.max_retries} retries")
                        raise
                else:
                    # Not a rate limit error, raise immediately
                    raise
        
        raise Exception(f"Failed after {self.max_retries} retries")


# ============================================================================
# Single Finding Investigation (Core Logic)
# ============================================================================

def investigate_single_finding(
    finding_id: str,
    finding_data: Dict,
    llm_with_tools,
    llm,  # LLM without tools for forcing verdict
    tools_dict: Dict,
    git_repo_path: Path,
    token_manager,
    finding_logger: FindingLogger,
    retry_handler: RetryHandler,
    max_iterations: int = 30,
    force_verdict_at: int = 25  # After this many iterations, call LLM without tools
) -> Tuple[str, str, str, str, int]:
    """
    Investigate a single finding in isolation (thread-safe, no shared state)
    
    Args:
        finding_id: Unique identifier for finding
        finding_data: Dict with file, line, type, severity, tool
        llm_with_tools: LLM instance with tools bound
        llm: LLM instance without tools (for forcing verdict)
        tools_dict: Dictionary mapping tool names to tool functions
        git_repo_path: Path to git repository
        token_manager: Token-aware conversation manager
        finding_logger: Dedicated logger for this finding
        retry_handler: Retry handler for rate limits
        max_iterations: Maximum iterations per finding
    
    Returns:
        Tuple of (finding_id, verdict, reasoning, evidence, iterations_used)
    """
    finding_logger.log(f"Starting investigation of {finding_id}")
    finding_logger.log(f"File: {finding_data['file']}:{finding_data['line']}")
    finding_logger.log(f"Type: {finding_data['type']}")
    finding_logger.log(f"Severity: {finding_data['severity']}")
    
    # Create focused prompt for this finding
    investigation_prompt = f"""🎯 INVESTIGATE THIS SPECIFIC FINDING

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🔍 CURRENT FINDING TO INVESTIGATE:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ID: {finding_id}
File: {finding_data['file']}
Line: {finding_data['line']}
Type: {finding_data['type']}
Severity: {finding_data['severity']}
Tool: {finding_data['tool']}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📋 YOUR TASK - INVESTIGATE THIS ONE FINDING COMPLETELY:

1. **Locate File**: 
   - Use find_file_path("{finding_data['file']}") to get full path in repository
   
2. **Read Code**:
   - Use get_function_context(full_path, {finding_data['line']}) to see complete function
   
3. **Check for Header File (.h)**:
   - If file ends with .h or .hpp:
     → Check if this line is just a struct field declaration
     → If yes: VERDICT = FALSE_POSITIVE (not executable code, just a data structure definition)
     → Example: `char name[36];` in a struct → FALSE_POSITIVE
     → If no: Continue investigation

4. **🆕 INTER-PROCEDURAL ANALYSIS - CRITICAL FOR NULL POINTER ISSUES!**
   
   ⚠️ COMMON FALSE POSITIVE: "Null dereference before validation"
   
   Pattern:
   - Function dereferences pointer at line X
   - Function validates pointer at line Y (Y > X)  
   - Static analyzer flags: "Redundant null-check or possible null dereference"
   
   BUT THIS MIGHT BE FALSE POSITIVE IF:
   → ALL callers validate the parameter BEFORE calling this function
   → Function has implicit contract: "callers must validate"
   
   🔍 INVESTIGATION STEPS FOR NULL POINTER ISSUES:
   
   a) First confirm the local issue exists:
      - Does function dereference pointer before checking null? 
      - Use check_bounds_validation(full_path, {finding_data['line']})
   
   b) Extract function name from get_function_context() result
   
   c) 🆕 **CHECK CALLER CONTEXT** (NEW CAPABILITY!):
      - Use find_function_callers(function_name) to find who calls this function
      - For EACH caller found, use get_function_context(caller_file, caller_line)
      - Check if callers validate parameters BEFORE calling
      
   d) Make informed verdict:
      - ALL callers validate → FALSE_POSITIVE (caller contract pattern)
      - SOME/NO callers validate → TRUE_POSITIVE (real vulnerability)
      - No callers found → Likely FALSE_POSITIVE (internal/static function)
   
   💡 SHORTCUT: Use check_caller_validation(function_name, parameter_name) 
      for automatic analysis!

5. **Verify Vulnerability** (if not header file and not false positive from callers):
   - Use analyze_data_flow(full_path, variable_name, {finding_data['line']}) if needed
   - Check for bounds validation, sanitization, error handling
   
6. **Make Verdict**:
   - Is this a REAL_VULNERABILITY? (exploitable security issue with no validation anywhere)
   - Or FALSE_POSITIVE? (not dangerous / has protections / validated by callers / header file)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚠️  CRITICAL RULES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ DO: Investigate THIS finding completely and thoroughly
✅ DO: Use ALL necessary tools to make a confident verdict
✅ DO: Call tools to gather evidence before making verdict
✅ DO: 🆕 Check caller context for null pointer issues!
✅ DO: Consider inter-procedural contracts and calling conventions

❌ DON'T: Investigate other findings (you'll get them one at a time)
❌ DON'T: Ask for permission - just investigate
❌ DON'T: Say "I'll check other findings" - focus ONLY on this one
❌ DON'T: Mark as vulnerable without checking if callers validate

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

🚀 START INVESTIGATION OF THIS FINDING NOW!
"""
    
    # Investigation loop
    messages = [
        SystemMessage(content="You are a security researcher. Investigate the specific finding provided and determine if it's a real vulnerability or false positive."),
        HumanMessage(content=investigation_prompt)
    ]
    
    finding_iteration = 0
    verdict_found = False
    verdict = "INCOMPLETE"
    reasoning = ""
    evidence = ""
    
    # Tool result deduplication cache: {result_hash: (iteration, tool_name, args)}
    tool_result_cache = {}
    
    while finding_iteration < max_iterations and not verdict_found:
        finding_iteration += 1
        finding_logger.iteration(finding_iteration, max_iterations)
        
        # FORCE VERDICT: After force_verdict_at iterations, call LLM WITHOUT tools
        if finding_iteration >= force_verdict_at:
            finding_logger.log(f"🚨 FORCING VERDICT: Iteration {finding_iteration} - calling LLM without tools")
            
            # Create a verdict-only prompt
            verdict_prompt = f"""
🚨 INVESTIGATION LIMIT REACHED - PROVIDE VERDICT NOW 🚨

You have spent {finding_iteration} iterations investigating this finding.
You MUST provide a verdict NOW based on what you have learned.

Finding: {finding_id}
File: {finding_data['file']}:{finding_data['line']}
Type: {finding_data['type']}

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
            
            try:
                # Call LLM WITHOUT tools to force verdict
                response = retry_handler.execute_with_retry(
                    llm.invoke,  # Note: llm without tools
                    messages
                )
                
                # Log and check for verdict
                if hasattr(response, 'content') and response.content:
                    finding_logger.llm_thinking(response.content[:500])
                    
                    if "VERDICT:" in response.content:
                        content_lines = response.content.split('\n')
                        verdict_line = [line for line in content_lines if line.strip().startswith('VERDICT:')]
                        
                        if verdict_line:
                            verdict = verdict_line[0].replace('VERDICT:', '').strip()
                            
                            if "REASONING:" in response.content:
                                parts = response.content.split('REASONING:')
                                if len(parts) > 1:
                                    reasoning_part = parts[1].split('EVIDENCE:')[0] if 'EVIDENCE:' in parts[1] else parts[1]
                                    reasoning = reasoning_part.strip()
                            
                            if "EVIDENCE:" in response.content:
                                evidence = response.content.split('EVIDENCE:')[1].strip()
                            
                            finding_logger.verdict(verdict, reasoning, evidence)
                            verdict_found = True
                            break
            except Exception as e:
                finding_logger.error(f"Forced verdict failed: {e}")
            
            # If still no verdict after forced attempt, continue loop
            continue
        
        # Soft verdict prompts - encourage verdict without forcing (except near limit)
        if finding_iteration == 5:
            finding_logger.log(f"💡 SOFT CHECKPOINT: {finding_iteration}/{max_iterations} iterations. LLM can provide verdict if ready.")
            messages.append(HumanMessage(content=f"""💡 Progress Check ({finding_iteration}/{max_iterations} iterations)

You have completed {finding_iteration} iterations of investigation.

If you have gathered SUFFICIENT evidence to make a confident determination, please provide your verdict now.
If you still need more context or verification, you may continue investigating with additional tool calls.

When ready, respond with:
VERDICT: REAL_VULNERABILITY or FALSE_POSITIVE
REASONING: <explain your decision>
EVIDENCE: <key findings>
"""))
        elif finding_iteration == 10:
            finding_logger.log(f"⚠️ SOFT CHECKPOINT: {finding_iteration}/{max_iterations}. Encouraging verdict if evidence is clear.")
            messages.append(HumanMessage(content=f"""⚠️ Midpoint Check ({finding_iteration}/{max_iterations} iterations)

You've used {finding_iteration} iterations. Most findings can be resolved by now.

Please CONSIDER providing a verdict if you have clear evidence:
- FALSE_POSITIVE: If validation/bounds checks exist or the issue cannot be exploited
- REAL_VULNERABILITY: If there's a clear exploitable path

If you genuinely need more investigation, you may continue. But avoid redundant reads of the same code sections.
"""))
        elif finding_iteration >= max_iterations - 2:
            finding_logger.log(f"🚨 FINAL CHECKPOINT: Iteration {finding_iteration}/{max_iterations}. Must provide verdict.")
            messages.append(HumanMessage(content=f"""🚨 FINAL CHECKPOINT - Iteration {finding_iteration}/{max_iterations}

You are approaching the iteration limit. You MUST provide a verdict now based on available evidence.

Make your best determination with what you've seen:
- If unclear or insufficient evidence → FALSE_POSITIVE (benefit of the doubt)
- If clear vulnerability with exploitation path → REAL_VULNERABILITY

VERDICT: REAL_VULNERABILITY or FALSE_POSITIVE
REASONING: <summarize your analysis>
EVIDENCE: <what you found>
"""))
        
        try:
            # Invoke LLM with retry logic
            response = retry_handler.execute_with_retry(
                llm_with_tools.invoke,
                messages
            )
            
            # Log LLM thinking
            if hasattr(response, 'content') and response.content:
                finding_logger.llm_thinking(response.content[:500])
            
            messages.append(response)
            
            # Check for verdict in response
            if hasattr(response, 'content') and response.content and "VERDICT:" in response.content:
                content_lines = response.content.split('\n')
                verdict_line = [line for line in content_lines if line.strip().startswith('VERDICT:')]
                
                if verdict_line:
                    verdict = verdict_line[0].replace('VERDICT:', '').strip()
                    
                    # Extract reasoning and evidence
                    if "REASONING:" in response.content:
                        parts = response.content.split('REASONING:')
                        if len(parts) > 1:
                            reasoning_part = parts[1].split('EVIDENCE:')[0] if 'EVIDENCE:' in parts[1] else parts[1]
                            reasoning = reasoning_part.strip()
                    
                    if "EVIDENCE:" in response.content:
                        evidence = response.content.split('EVIDENCE:')[1].strip()
                    
                    finding_logger.verdict(verdict, reasoning, evidence)
                    verdict_found = True
                    break
            
            # Execute tools if requested
            if hasattr(response, 'tool_calls') and response.tool_calls:
                for tool_call in response.tool_calls:
                    tool_name = tool_call['name']
                    tool_args = tool_call['args']
                    
                    try:
                        # Execute tool
                        tool_func = tools_dict.get(tool_name)
                        if tool_func:
                            # Add repo_path for find_file_path if missing
                            if tool_name == "find_file_path" and ("repo_path" not in tool_args or not tool_args["repo_path"]):
                                tool_args["repo_path"] = str(git_repo_path)
                            
                            result = retry_handler.execute_with_retry(
                                tool_func.invoke,
                                tool_args
                            )
                            result_str = str(result)
                            
                            # Check for duplicate tool results
                            result_hash = hashlib.md5(result_str.encode()).hexdigest()
                            if result_hash in tool_result_cache:
                                prev_iteration, prev_tool, prev_args = tool_result_cache[result_hash]
                                finding_logger.log(f"⚠️ DUPLICATE: This exact result was already seen in iteration {prev_iteration} (tool: {prev_tool})")
                                result_str = f"[DUPLICATE from iteration {prev_iteration}] {result_str[:500]}..."
                            else:
                                tool_result_cache[result_hash] = (finding_iteration, tool_name, tool_args)
                            
                            # Log tool execution
                            finding_logger.tool_call(tool_name, tool_args, result_str)
                            
                            # Compress result
                            compressed_result = token_manager.compress_tool_result(result_str, tool_name)
                            
                            # Add to messages
                            messages.append(ToolMessage(
                                content=compressed_result,
                                tool_call_id=tool_call['id']
                            ))
                        else:
                            error_msg = f"Unknown tool: {tool_name}"
                            finding_logger.error(error_msg)
                            messages.append(ToolMessage(
                                content=error_msg,
                                tool_call_id=tool_call['id']
                            ))
                    
                    except Exception as tool_error:
                        finding_logger.error(f"Tool {tool_name} failed: {tool_error}")
                        messages.append(ToolMessage(
                            content=f"Error: {tool_error}",
                            tool_call_id=tool_call['id']
                        ))
            
            else:
                # No tools and no verdict - prompt for verdict after 3 iterations
                if finding_iteration >= 3:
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
        
        except Exception as e:
            finding_logger.error(f"Iteration {finding_iteration} failed: {e}")
            # Continue to next iteration unless it's the last one
            if finding_iteration >= max_iterations:
                verdict = "INCOMPLETE"
                reasoning = f"Investigation failed after {finding_iteration} iterations: {str(e)}"
                evidence = "Error occurred during investigation"
                break
    
    # If no verdict after max iterations
    if not verdict_found and verdict == "INCOMPLETE":
        reasoning = f"Could not reach verdict after {max_iterations} iterations"
        evidence = "Investigation timed out"
        finding_logger.error(reasoning)
    
    finding_logger.complete(finding_iteration)
    
    return (finding_id, verdict, reasoning, evidence, finding_iteration)
