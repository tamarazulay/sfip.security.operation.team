# Firmware Security Code Review - AI-Powered Agent

Automated security code review system for firmware using LangGraph, Azure OpenAI, and static analysis tools (cppcheck, flawfinder).

## 🚀 Quick Start

### Basic Usage (Parallel Mode - Default)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main
```

This will:
- Fetch HSD and TFS data
- Run static analysis (cppcheck, flawfinder)
- Investigate findings **in parallel** (10 workers)
- Generate security report
- **Estimated Time:** ~5-10 minutes for 75 findings ⚡

---

## 📋 Command Line Options

### Sequential Mode (Original - for Debugging)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --sequential
```
**Note:** Sequential mode takes significantly longer (~2 hours for 75 findings)

### Conservative Parallel (5 Workers)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --parallel-workers 5
```
**Best for:** Lower Azure OpenAI quotas or testing

### Optimal Parallel (10 Workers - Default)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --parallel-workers 10
```
**Best for:** Balanced performance and stability

### Aggressive Parallel (20 Workers)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --parallel-workers 20
```
**Warning:** May hit Azure OpenAI rate limits (429 errors), but includes automatic retry logic

### All Arguments
```bash
python ai/security_agent.py \
  --hsd-id <HSD_ID> \
  --git-repo-path <PATH_TO_REPO> \
  [--request-id <CUSTOM_ID>] \
  [--parallel-workers <N>] \
  [--sequential]
```

---

## 📊 Performance Comparison

| Mode | Workers | Findings | Time | Speedup |
|------|---------|----------|------|---------|
| Sequential | 1 | 75 | ~112 min | 1x baseline |
| Parallel | 5 | 75 | ~15 min | 7x faster |
| **Parallel (Default)** | **10** | **75** | **~5-10 min** | **22x faster** ⚡ |
| Parallel | 20 | 75 | ~3-5 min | 35x faster* |

*May encounter rate limits

---

## 📂 Output Files

### Reports
```
reports/
├── vulnerability_report_HSD-{id}.json    # Structured JSON report
└── summary_HSD-{id}.md                   # Human-readable summary
```

### Logs
```
logs/
├── review.log                            # Main orchestration log
├── investigation_narrative.log           # Human-readable investigation story
├── summary_parallel_run.log              # Real-time progress (parallel mode only)
└── findings/                             # Per-finding detailed logs (parallel mode only)
    ├── cppcheck_1_investigation.log
    ├── cppcheck_2_investigation.log
    ├── flawfinder_1_investigation.log
    └── ...
```

---

## 🔍 Monitoring During Execution

### Watch Real-Time Progress (Parallel Mode)
```bash
# Terminal 1: Run investigation
python ai/security_agent.py --hsd-id 13010330617 --git-repo-path ~/firmware.security.cse.main

# Terminal 2: Monitor progress
tail -f logs/summary_parallel_run.log

# Terminal 3: Count completed findings
watch -n 1 'ls logs/findings/ 2>/dev/null | wc -l'
```

### Check for Errors
```bash
# Main log
grep -i "error\|failed" logs/review.log

# Individual finding logs
grep -i "error" logs/findings/*.log

# View specific finding
cat logs/findings/flawfinder_4_investigation.log
```

---

## 🏗️ Architecture

### Workflow Phases
1. **Phase 0a:** HSD Data Loading (fetch HSD data)
2. **Phase 0b:** TFS Data Loading (fetch TFS work items, extract git info)
3. **Phase 1:** Context Loading (git diff analysis)
4. **Phase 1.5:** File Validation (verify changed files exist)
5. **Phase 2:** Static Analysis (cppcheck, flawfinder)
6. **Phase 2.5:** Report Summarization (LLM-powered summaries)
7. **Phase 3:** Vulnerability Analysis (AI investigation - **parallel or sequential**)
8. **Phase 4:** Report Generation (JSON + Markdown output)

### Parallel Investigation Features
- **ThreadPoolExecutor:** Concurrent investigation of findings
- **Thread-Safe Logging:** Individual logs per finding + mutex for shared files
- **Retry Logic:** Exponential backoff for Azure OpenAI rate limits (1s, 2s, 4s)
- **Progress Tracking:** Real-time updates showing completion status
- **Error Handling:** Graceful failure - one finding fails, others continue

---

## 📋 Prerequisites

### Environment Variables
```bash
# Azure OpenAI Configuration
export AZURE_OPENAI_API_KEY="your-api-key"
export AZURE_OPENAI_ENDPOINT="https://your-endpoint.openai.azure.com/"
export AZURE_OPENAI_DEPLOYMENT="your-deployment-name"
export AZURE_OPENAI_API_VERSION="2024-07-01-preview"
```

Or use `.env` file:
```
AZURE_OPENAI_API_KEY=your-api-key
AZURE_OPENAI_ENDPOINT=https://your-endpoint.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=your-deployment-name
AZURE_OPENAI_API_VERSION=2024-07-01-preview
```

### Python Dependencies
```bash
pip install -r requirements.txt
```

### Static Analysis Tools
```bash
# Ubuntu/Debian
sudo apt-get install cppcheck flawfinder

# macOS
brew install cppcheck
pip install flawfinder
```

---

## 🧪 Testing

### Run Test with Existing HSD ID
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --parallel-workers 5
```

### Compare Sequential vs. Parallel
```bash
# Sequential (baseline)
time python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --sequential

# Parallel (optimized)
time python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --parallel-workers 10
```

---

## 🔧 Troubleshooting

### Rate Limit Errors (429)
**Symptom:** `⚠️ Rate limit hit, retrying in Xs...`

**Solutions:**
1. Reduce workers: `--parallel-workers 5`
2. Wait for automatic retry (max 3 attempts per finding)
3. Increase Azure OpenAI quota
4. Use sequential mode: `--sequential`

### Missing Findings
**Check:**
1. `logs/summary_parallel_run.log` - Shows how many completed
2. `logs/findings/` - Count individual log files
3. `logs/review.log` - Search for "Extracted X findings"

### Slow Performance
**Parallel mode not working?**
- Verify you're NOT using `--sequential` flag
- Check `logs/review.log` for "PARALLEL" confirmation
- Monitor `logs/summary_parallel_run.log` for progress

### Investigation Stuck
**If no progress after 5 minutes:**
```bash
# Check if process is running
ps aux | grep security_agent

# Check last log entry
tail -20 logs/review.log

# Check for deadlocks
grep -i "deadlock\|timeout\|stuck" logs/review.log
```

---

## 📚 Additional Documentation

- **[PARALLEL_IMPLEMENTATION_SUMMARY.md](PARALLEL_IMPLEMENTATION_SUMMARY.md)** - Detailed parallel architecture docs
- **[REFACTORING_SUMMARY.md](REFACTORING_SUMMARY.md)** - FindingTracker refactoring details
- **[DEEP_ANALYSIS_AI_ANALYZER.md](DEEP_ANALYSIS_AI_ANALYZER.md)** - AI analyzer deep dive

---

## 🎯 Examples

### Example 1: Quick Security Review (Default)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main
```
**Output:** `reports/vulnerability_report_HSD-13010330617.json`

### Example 2: Custom Request ID
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --request-id CUSTOM-2025-001
```
**Output:** `reports/vulnerability_report_CUSTOM-2025-001.json`

### Example 3: Maximum Speed (20 Workers)
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --parallel-workers 20
```
**Note:** May encounter rate limits, but includes auto-retry

### Example 4: Debugging/Comparison Mode
```bash
python ai/security_agent.py \
  --hsd-id 13010330617 \
  --git-repo-path ~/firmware.security.cse.main \
  --sequential
```
**Use when:** Need to compare results or debug investigation logic

---

## 📊 Understanding the Output

### Vulnerability Report JSON Structure
```json
{
  "summary": {
    "request_id": "HSD-13010330617",
    "risk_level": "MEDIUM",
    "total_findings": 3,
    "severity_breakdown": {
      "CRITICAL": 0,
      "HIGH": 0,
      "MEDIUM": 3,
      "LOW": 0
    }
  },
  "vulnerabilities": [
    {
      "id": "flawfinder_1",
      "type": "Buffer Overflow",
      "severity": "MEDIUM",
      "file": "widi.c",
      "line": 362,
      "description": "...",
      "recommendation": "..."
    }
  ]
}
```

### Investigation Narrative Log
Human-readable explanation of each finding:
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 Finding: flawfinder_4
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  File: widi_perf.h:60
  Type: Statically-sized char array may overflow
  Severity: LOW

💡 DECISION: Marked as FALSE_POSITIVE
   Reason: Uses snprintf with explicit size limit, preventing overflow.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 🚦 Exit Codes

- `0` - Success, report generated
- `1` - Error during execution (check `logs/review.log`)

---

## 💡 Tips

### For Best Performance
1. **Use default parallel mode** (10 workers)
2. **Monitor progress** in real-time with `tail -f logs/summary_parallel_run.log`
3. **Check individual findings** in `logs/findings/` if needed

### For Debugging
1. **Use sequential mode** to isolate issues
2. **Check `logs/review.log`** for detailed execution flow
3. **Review specific finding logs** in `logs/findings/{finding_id}_investigation.log`

### For Production
1. **Start with 5 workers** to test rate limits
2. **Gradually increase** to 10 or 20 based on results
3. **Monitor Azure OpenAI quota** usage

---

## 🤝 Contributing

Improvements and suggestions welcome! Key areas:
- Additional static analysis tools integration
- Enhanced LLM prompts for investigation
- Performance optimizations
- Additional output formats

---

## 📝 License

Internal Intel tool - Confidential

---

## 📞 Support

For issues or questions:
1. Check `logs/review.log` for errors
2. Review troubleshooting section above
3. Contact the security tools team

---

**Last Updated:** November 11, 2025
**Version:** 2.0 (Parallel Investigation)
