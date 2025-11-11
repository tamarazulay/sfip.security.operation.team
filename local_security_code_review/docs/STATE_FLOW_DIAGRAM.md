# 🔄 LangGraph State Flow - Security Analysis Workflow

## State Architecture

```
AgentState (TypedDict)
├── request_id: str
├── hsd_id: str
├── git_repo_path: str
├── hsd_data_path: Optional[str]
├── tfs_data_path: Optional[str]
├── tfs_workitems: Optional[str]
├── merge_commit_id: Optional[str]
├── source_branch: Optional[str]
├── target_branch: Optional[str]
├── pr_url: Optional[str]
├── pr_number: Optional[str]
├── changed_files: List[str]
├── validated_files: List[str]  ← NEW
├── analysis_directory: Optional[str]  ← NEW
├── request_context: Dict
├── static_analysis_results: Dict[str, str]  ⭐ USED BY VULN ANALYSIS
├── vulnerabilities: List[Vulnerability]
├── report: Optional[SecurityReport]
├── messages: List
└── error: Optional[str]
```

---

## 📊 Phase-by-Phase State Updates

### **Phase 0a: HSD Data Loading**
```python
INPUT:  state["hsd_id"]
OUTPUT: state["hsd_data_path"] = "workspace/hsd_13013930923.txt"
```

### **Phase 0b: TFS Data Loading**
```python
INPUT:  state["hsd_id"]
OUTPUT: state["tfs_data_path"] = "workspace/tfs_13013930923.txt"
        state["tfs_workitems"] = "<raw TFS data>"
        state["merge_commit_id"] = "753faac01bdafec1a1b13aa8dd2c3c1cd1dabedd"
        state["source_branch"] = "private/clugasi/nvl_hx_sigma_flow_update_pp_key"
        state["target_branch"] = "main"
        state["pr_url"] = "https://github.com/.../pull/27112"
        state["pr_number"] = "27112"
```

### **Phase 1: Context Loading (GitHub PR API)**
```python
INPUT:  state["pr_url"]
        state["merge_commit_id"] (fallback)
        state["source_branch"] (fallback)
        state["git_repo_path"]

OUTPUT: state["changed_files"] = [
            "fw/src/os/servers/sigma/sigma_2_2_pub_keys.c"
        ]
        state["request_context"] = {
            "timestamp": "2025-10-29T05:08:37",
            "files_count": 1,
            "method": "github_pr_api",
            "pr_url": "...",
            ...
        }
```

### **Phase 1.5: File Validation & Smart Directory Selection** ✨
```python
INPUT:  state["changed_files"]
        state["git_repo_path"]

PROCESS:
1. Validate each file exists in repository
2. Extract unique directories
3. Apply smart selection strategies
4. Select optimal analysis directory

OUTPUT: state["validated_files"] = [
            "fw/src/os/servers/sigma/sigma_2_2_pub_keys.c"
        ]
        state["analysis_directory"] = "/home/levyi/firmware.security.cse.main/fw/src/os/servers/sigma"
        state["request_context"]["analysis_directory"] = "..."
        state["request_context"]["analysis_strategy"] = "same_directory"
        state["request_context"]["unique_directories"] = 1
```

### **Phase 2: Static Analysis** ⭐
```python
INPUT:  state["analysis_directory"]
        state["git_repo_path"]

TOOLS:  Docker containers running:
        - cppcheck
        - flawfinder

OUTPUT: state["static_analysis_results"] = {
            "cppcheck": "<1279 lines of XML findings>",
            "flawfinder": "<286 lines of security findings>"
        }

FILES CREATED:
        - reports/cppcheck_output.txt
        - reports/flawfinder_output.txt
        - reports/static_analysis_report_HSD-13013930923.md
```

### **Phase 3: Vulnerability Analysis (AI)** 🤖
```python
INPUT:  state["static_analysis_results"]  ⭐ KEY INPUT
        state["changed_files"]
        state["validated_files"]
        state["analysis_directory"]
        state["request_context"]

PROCESS:
1. LLM receives static analysis results
2. LLM can call tools to investigate:
   - search_codebase_pattern(pattern, file_path)
   - read_file_content(file_path, start_line, end_line)
3. LLM analyzes findings
4. LLM returns structured Vulnerability objects

OUTPUT: state["vulnerabilities"] = [
            Vulnerability(
                id="VULN-001",
                type="Format String Vulnerability",
                cwe="CWE-134",
                severity="CRITICAL",
                file="sigma_utils.c",
                line=439,
                description="...",
                recommendation="...",
                tool_source="flawfinder",
                confidence=0.95
            ),
            ...
        ]
        state["messages"] = [<conversation history>]
```

### **Phase 4: Report Generation** 📄
```python
INPUT:  state["vulnerabilities"]
        state["changed_files"]
        state["request_context"]
        state["static_analysis_results"]

OUTPUT: state["report"] = SecurityReport(
            summary={
                "request_id": "HSD-13013930923",
                "risk_level": "CRITICAL",
                "total_findings": 3,
                "severity_breakdown": {...}
            },
            vulnerabilities=[...],
            metrics={
                "files_analyzed": 1,
                "tools_run": ["cppcheck", "flawfinder"]
            }
        )

FILES CREATED:
        - reports/vulnerability_report_HSD-13013930923.json
        - reports/summary_HSD-13013930923.md
```

---

## 🔗 Complete State Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│  INITIAL STATE                                                      │
│  ─────────────────────────────────────────────────────────────────  │
│  hsd_id: "13013930923"                                             │
│  git_repo_path: "/home/levyi/firmware.security.cse.main"          │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 0a: HSD Data Loading                                        │
│  ─────────────────────────────────────────────────────────────────  │
│  + hsd_data_path                                                    │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 0b: TFS Data Loading                                        │
│  ─────────────────────────────────────────────────────────────────  │
│  + tfs_data_path                                                    │
│  + merge_commit_id ⭐                                               │
│  + source_branch                                                    │
│  + target_branch                                                    │
│  + pr_url                                                           │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 1: Context Loading (GitHub PR API)                          │
│  ─────────────────────────────────────────────────────────────────  │
│  + changed_files: ["fw/src/os/servers/sigma/sigma_2_2_pub_keys.c"]│
│  + request_context                                                  │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 1.5: File Validation & Smart Directory Selection            │
│  ─────────────────────────────────────────────────────────────────  │
│  + validated_files: [...]                                          │
│  + analysis_directory: ".../fw/src/os/servers/sigma" ⭐            │
│  + request_context[analysis_strategy]: "same_directory"            │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 2: Static Analysis (Docker)                                 │
│  ─────────────────────────────────────────────────────────────────  │
│  + static_analysis_results: {                                       │
│      "cppcheck": "<findings>",                                      │
│      "flawfinder": "<findings>"                                     │
│    } ⭐⭐⭐                                                          │
│                                                                     │
│  FILES: reports/cppcheck_output.txt                                │
│         reports/flawfinder_output.txt                               │
│         reports/static_analysis_report_HSD-13013930923.md          │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 3: Vulnerability Analysis (AI + Tools)                      │
│  ─────────────────────────────────────────────────────────────────  │
│  INPUT: static_analysis_results ⬅️ FROM PHASE 2                   │
│         analysis_directory ⬅️ FROM PHASE 1.5                       │
│         changed_files ⬅️ FROM PHASE 1                              │
│         validated_files ⬅️ FROM PHASE 1.5                          │
│                                                                     │
│  PROCESS:                                                           │
│    1. LLM receives all static analysis findings                    │
│    2. LLM calls tools to investigate:                              │
│       - search_codebase_pattern(...)                               │
│       - read_file_content(...)                                     │
│    3. LLM analyzes and verifies vulnerabilities                    │
│                                                                     │
│  + vulnerabilities: [Vulnerability(...), ...]                      │
│  + messages: [conversation history]                                │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  PHASE 4: Report Generation                                        │
│  ─────────────────────────────────────────────────────────────────  │
│  + report: SecurityReport(...)                                     │
│                                                                     │
│  FILES: reports/vulnerability_report_HSD-13013930923.json          │
│         reports/summary_HSD-13013930923.md                         │
└─────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
                            [END]
```

---

## ✅ **State Accessibility Verification**

### ✅ **Phase 3 CAN ACCESS:**

| Data | Source Phase | State Key | ✅ Available |
|------|--------------|-----------|--------------|
| Static Analysis Findings | Phase 2 | `state["static_analysis_results"]` | ✅ YES |
| Analysis Directory | Phase 1.5 | `state["analysis_directory"]` | ✅ YES |
| Changed Files | Phase 1 | `state["changed_files"]` | ✅ YES |
| Validated Files | Phase 1.5 | `state["validated_files"]` | ✅ YES |
| Analysis Strategy | Phase 1.5 | `state["request_context"]["analysis_strategy"]` | ✅ YES |
| Git Info | Phase 0b | `state["merge_commit_id"]`, etc. | ✅ YES |

### 📝 **LLM Prompt Includes:**

```python
user_prompt = f"""
Source Code Path: {analysis_directory}

Analysis Context:
- Analysis Directory: {analysis_directory}
- Analysis Strategy: {state['request_context'].get('analysis_strategy')}
- Files Analyzed: {len(validated_files)} files

Changed Files: {changed_files}
Validated Files: {validated_files}

Static Analysis Results:
CPPCHECK: {analysis_results.get('cppcheck')}
FLAWFINDER: {analysis_results.get('flawfinder')}
...
"""
```

---

## 🎯 **Key Takeaways**

1. ✅ **Static analysis results ARE in state** - `state["static_analysis_results"]`
2. ✅ **Phase 3 DOES receive them** - `analysis_results = state["static_analysis_results"]`
3. ✅ **Phase 3 uses correct analysis directory** - `source_path = state["analysis_directory"]`
4. ✅ **LLM gets complete context** - All findings passed in user_prompt
5. ✅ **State flows through all phases** - Each phase adds data, next phases consume it

---

## 🚀 **Current Workflow Status**

**Testing Mode (Phases 0a, 0b, 1, 1.5, 2):**
- ✅ Phase 0a: HSD data fetched
- ✅ Phase 0b: TFS data fetched + git info extracted
- ✅ Phase 1: GitHub PR API - files identified
- ✅ Phase 1.5: Files validated + directory selected
- ✅ Phase 2: Static analysis complete + results in state

**Ready to Enable (Phases 3, 4):**
- ⏸️ Phase 3: Vulnerability analysis (LLM) - READY (has all data)
- ⏸️ Phase 4: Report generation - READY

**To enable full workflow:**
```python
# In _build_graph():
workflow.add_edge("static_analysis", "vulnerability_analysis")  # Uncomment
workflow.add_edge("vulnerability_analysis", "report_generation")  # Uncomment
workflow.add_edge("report_generation", END)  # Uncomment
```

---

**Last Updated:** 2025-10-29  
**Document:** State Flow Architecture
