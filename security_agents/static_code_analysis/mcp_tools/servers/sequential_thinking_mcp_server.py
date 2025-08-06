#!/usr/bin/env python3
"""
Sequential Thinking MCP Server - Local Implementation
Provides structured thinking and reasoning tools for Intel-safe code analysis.
"""

import asyncio
import json
import time
from typing import List, Optional, Dict, Any
from mcp import types
from mcp.server import Server, InitializationOptions, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

class SequentialThinkingMCPServer:
    def __init__(self):
        self.server = Server("sequential-thinking")
        self.thinking_sessions: Dict[str, Dict[str, Any]] = {}
        self.current_session = "default"
        
        # Register tools
        self.setup_tools()
    
    def setup_tools(self):
        """Register all sequential thinking tools"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available thinking tools"""
            return [
                Tool(
                    name="start_thinking",
                    description="Start a new thinking session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "topic": {
                                "type": "string",
                                "description": "Topic or problem to think about"
                            },
                            "session_id": {
                                "type": "string",
                                "description": "Session identifier (optional)"
                            }
                        },
                        "required": ["topic"]
                    }
                ),
                Tool(
                    name="add_thought",
                    description="Add a thought or observation to the current thinking session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "thought": {
                                "type": "string",
                                "description": "The thought or observation to add"
                            },
                            "type": {
                                "type": "string",
                                "enum": ["observation", "hypothesis", "analysis", "conclusion", "question"],
                                "description": "Type of thought"
                            },
                            "session_id": {
                                "type": "string",
                                "description": "Session identifier (optional)"
                            }
                        },
                        "required": ["thought", "type"]
                    }
                ),
                Tool(
                    name="analyze_problem",
                    description="Analyze a problem systematically",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "problem": {
                                "type": "string",
                                "description": "Problem description"
                            },
                            "context": {
                                "type": "string",
                                "description": "Additional context (optional)"
                            }
                        },
                        "required": ["problem"]
                    }
                ),
                Tool(
                    name="create_step_plan",
                    description="Create a step-by-step plan",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "goal": {
                                "type": "string",
                                "description": "The goal to achieve"
                            },
                            "constraints": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Any constraints or limitations"
                            }
                        },
                        "required": ["goal"]
                    }
                ),
                Tool(
                    name="evaluate_options",
                    description="Evaluate multiple options or solutions",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "options": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of options to evaluate"
                            },
                            "criteria": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Evaluation criteria"
                            }
                        },
                        "required": ["options"]
                    }
                ),
                Tool(
                    name="get_thinking_summary",
                    description="Get summary of current thinking session",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "session_id": {
                                "type": "string",
                                "description": "Session identifier (optional)"
                            }
                        }
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls"""
            try:
                if name == "start_thinking":
                    return await self.start_thinking(**arguments)
                elif name == "add_thought":
                    return await self.add_thought(**arguments)
                elif name == "analyze_problem":
                    return await self.analyze_problem(**arguments)
                elif name == "create_step_plan":
                    return await self.create_step_plan(**arguments)
                elif name == "evaluate_options":
                    return await self.evaluate_options(**arguments)
                elif name == "get_thinking_summary":
                    return await self.get_thinking_summary(**arguments)
                else:
                    raise ValueError(f"Unknown tool: {name}")
            except Exception as e:
                return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    def _get_session(self, session_id: str = None) -> Dict[str, Any]:
        """Get or create a thinking session"""
        sid = session_id or self.current_session
        if sid not in self.thinking_sessions:
            self.thinking_sessions[sid] = {
                "topic": "",
                "thoughts": [],
                "created": time.time(),
                "last_updated": time.time()
            }
        return self.thinking_sessions[sid]
    
    async def start_thinking(self, topic: str, session_id: str = None) -> List[types.TextContent]:
        """Start a new thinking session"""
        session = self._get_session(session_id)
        session["topic"] = topic
        session["thoughts"] = []
        session["created"] = time.time()
        session["last_updated"] = time.time()
        
        result = f"🧠 Started thinking session: {topic}\n\n"
        result += f"Session ID: {session_id or self.current_session}\n"
        result += f"Created: {time.ctime(session['created'])}\n\n"
        result += "Ready to add thoughts, observations, and analysis."
        
        return [types.TextContent(type="text", text=result)]
    
    async def add_thought(self, thought: str, type: str, session_id: str = None) -> List[types.TextContent]:
        """Add a thought to the thinking session"""
        session = self._get_session(session_id)
        
        thought_entry = {
            "content": thought,
            "type": type,
            "timestamp": time.time(),
            "sequence": len(session["thoughts"]) + 1
        }
        
        session["thoughts"].append(thought_entry)
        session["last_updated"] = time.time()
        
        # Type-specific emojis
        type_emojis = {
            "observation": "👁️",
            "hypothesis": "💭",
            "analysis": "🔬",
            "conclusion": "✅",
            "question": "❓"
        }
        
        emoji = type_emojis.get(type, "💡")
        
        result = f"{emoji} Added {type} #{thought_entry['sequence']}:\n\n"
        result += f"**{type.title()}:** {thought}\n\n"
        result += f"Added to session: {session.get('topic', 'Untitled')}"
        
        return [types.TextContent(type="text", text=result)]
    
    async def analyze_problem(self, problem: str, context: str = None) -> List[types.TextContent]:
        """Analyze a problem systematically"""
        result = f"🔍 **Problem Analysis**\n\n"
        result += f"**Problem Statement:**\n{problem}\n\n"
        
        if context:
            result += f"**Context:**\n{context}\n\n"
        
        result += "**Analysis Framework:**\n\n"
        
        # Break down the problem
        result += "1. **Problem Decomposition:**\n"
        result += "   - What are the key components?\n"
        result += "   - What are the dependencies?\n"
        result += "   - What are the constraints?\n\n"
        
        result += "2. **Root Cause Analysis:**\n"
        result += "   - What might be causing this problem?\n"
        result += "   - Are there underlying issues?\n"
        result += "   - What evidence supports each cause?\n\n"
        
        result += "3. **Impact Assessment:**\n"
        result += "   - Who/what is affected?\n"
        result += "   - What is the severity?\n"
        result += "   - What are the consequences of not solving it?\n\n"
        
        result += "4. **Solution Space:**\n"
        result += "   - What are possible approaches?\n"
        result += "   - What resources are needed?\n"
        result += "   - What are the trade-offs?\n\n"
        
        result += "**Next Steps:**\n"
        result += "- Use `add_thought` to record observations\n"
        result += "- Use `create_step_plan` to plan solution\n"
        result += "- Use `evaluate_options` to compare approaches"
        
        return [types.TextContent(type="text", text=result)]
    
    async def create_step_plan(self, goal: str, constraints: List[str] = None) -> List[types.TextContent]:
        """Create a step-by-step plan"""
        result = f"📋 **Step-by-Step Plan**\n\n"
        result += f"**Goal:** {goal}\n\n"
        
        if constraints:
            result += "**Constraints:**\n"
            for constraint in constraints:
                result += f"- {constraint}\n"
            result += "\n"
        
        result += "**Planning Framework:**\n\n"
        
        result += "**Phase 1: Preparation**\n"
        result += "1. Define success criteria\n"
        result += "2. Identify required resources\n"
        result += "3. Assess risks and mitigation strategies\n"
        result += "4. Set timeline and milestones\n\n"
        
        result += "**Phase 2: Execution**\n"
        result += "5. Break down into smaller tasks\n"
        result += "6. Prioritize tasks by impact/effort\n"
        result += "7. Execute tasks in logical sequence\n"
        result += "8. Monitor progress and adjust\n\n"
        
        result += "**Phase 3: Validation**\n"
        result += "9. Test and validate results\n"
        result += "10. Document lessons learned\n"
        result += "11. Plan for maintenance/iteration\n\n"
        
        result += "**Template for Detailed Steps:**\n"
        result += "```\n"
        result += "Step X: [Action]\n"
        result += "- Objective: [What to achieve]\n"
        result += "- Method: [How to do it]\n"
        result += "- Success criteria: [How to know it's done]\n"
        result += "- Dependencies: [What needs to be done first]\n"
        result += "- Estimated time: [Time estimate]\n"
        result += "```"
        
        return [types.TextContent(type="text", text=result)]
    
    async def evaluate_options(self, options: List[str], criteria: List[str] = None) -> List[types.TextContent]:
        """Evaluate multiple options"""
        result = f"⚖️ **Options Evaluation**\n\n"
        
        if not criteria:
            criteria = ["Feasibility", "Cost", "Time", "Risk", "Impact"]
        
        result += f"**Evaluation Criteria:**\n"
        for i, criterion in enumerate(criteria, 1):
            result += f"{i}. {criterion}\n"
        result += "\n"
        
        result += "**Options to Evaluate:**\n"
        for i, option in enumerate(options, 1):
            result += f"**Option {i}: {option}**\n\n"
            
            result += "| Criterion | Score (1-5) | Notes |\n"
            result += "|-----------|-------------|-------|\n"
            
            for criterion in criteria:
                result += f"| {criterion} | ___ | |\n"
            
            result += "\n**Pros:**\n- \n\n**Cons:**\n- \n\n**Overall Assessment:**\n\n---\n\n"
        
        result += "**Scoring Guide:**\n"
        result += "- 5: Excellent\n"
        result += "- 4: Good\n"
        result += "- 3: Average\n"
        result += "- 2: Below Average\n"
        result += "- 1: Poor\n\n"
        
        result += "**Decision Matrix:**\n"
        result += "Calculate weighted scores to make objective comparison:\n"
        result += "`Total Score = Σ(Criterion Weight × Option Score)`"
        
        return [types.TextContent(type="text", text=result)]
    
    async def get_thinking_summary(self, session_id: str = None) -> List[types.TextContent]:
        """Get summary of thinking session"""
        session = self._get_session(session_id)
        
        if not session["thoughts"]:
            return [types.TextContent(type="text", text="No thoughts recorded in this session yet.")]
        
        result = f"📊 **Thinking Session Summary**\n\n"
        result += f"**Topic:** {session.get('topic', 'Untitled')}\n"
        result += f"**Session:** {session_id or self.current_session}\n"
        result += f"**Created:** {time.ctime(session['created'])}\n"
        result += f"**Last Updated:** {time.ctime(session['last_updated'])}\n"
        result += f"**Total Thoughts:** {len(session['thoughts'])}\n\n"
        
        # Group by type
        by_type = {}
        for thought in session["thoughts"]:
            thought_type = thought["type"]
            if thought_type not in by_type:
                by_type[thought_type] = []
            by_type[thought_type].append(thought)
        
        result += "**Summary by Type:**\n"
        for thought_type, thoughts in by_type.items():
            result += f"- {thought_type.title()}: {len(thoughts)}\n"
        result += "\n"
        
        # Recent thoughts
        result += "**Recent Thoughts:**\n\n"
        recent_thoughts = session["thoughts"][-5:]  # Last 5 thoughts
        
        for thought in recent_thoughts:
            type_emojis = {
                "observation": "👁️",
                "hypothesis": "💭", 
                "analysis": "🔬",
                "conclusion": "✅",
                "question": "❓"
            }
            
            emoji = type_emojis.get(thought["type"], "💡")
            result += f"{emoji} **{thought['type'].title()} #{thought['sequence']}**\n"
            result += f"   {thought['content'][:100]}{'...' if len(thought['content']) > 100 else ''}\n\n"
        
        if len(session["thoughts"]) > 5:
            result += f"... and {len(session['thoughts']) - 5} more thoughts\n\n"
        
        result += "**Next Actions:**\n"
        result += "- Continue adding thoughts with `add_thought`\n"
        result += "- Analyze problems with `analyze_problem`\n"
        result += "- Create plans with `create_step_plan`\n"
        result += "- Evaluate options with `evaluate_options`"
        
        return [types.TextContent(type="text", text=result)]
    
    # Test compatibility method
    async def analyze_step(self, step_description: str, context: str = "") -> Dict[str, Any]:
        """Analyze a specific step (test compatibility method)"""
        try:
            # Use the existing analyze_problem method for the analysis
            result = await self.analyze_problem(step_description, context)
            if result and result[0].text:
                return {"analysis": result[0].text, "step": step_description}
            return {"analysis": "No analysis available", "step": step_description}
        except Exception as e:
            return {"error": str(e), "step": step_description}
    
    async def run(self):
        """Run the MCP server"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="sequential-thinking",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    ),
                ),
            )

async def main():
    """Main entry point"""
    server = SequentialThinkingMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
