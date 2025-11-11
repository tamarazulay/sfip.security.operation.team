#!/usr/bin/env python3
"""
Custom Pattern Scanner for Firmware Security Analysis
Detects security vulnerabilities using regex patterns that automated tools miss
"""

import re
import sys
import json
from pathlib import Path
from typing import List, Dict, Tuple

# Security patterns based on init_project.json
SECURITY_PATTERNS = {
    "hardcoded_credentials": {
        "patterns": [
            r'(password|passwd|pwd)\s*=\s*"[^"]+"',
            r'(api_key|apikey|api-key)\s*=\s*"[^"]+"',
            r'(secret|secret_key)\s*=\s*"[^"]+"',
            r'(token|auth_token|access_token)\s*=\s*"[^"]+"',
            r'(key)\s*=\s*"[0-9a-fA-F]{16,}"',
        ],
        "severity": "HIGH",
        "cwe": "CWE-798",
        "description": "Hardcoded credentials detected"
    },
    
    "dangerous_functions": {
        "patterns": [
            r'\b(strcpy|strcat|sprintf|gets|scanf)\s*\(',
            r'\bscanf\s*\([^,]+,\s*"%s"',
        ],
        "severity": "HIGH",
        "cwe": "CWE-120",
        "description": "Dangerous function usage - potential buffer overflow"
    },
    
    "integer_overflow": {
        "patterns": [
            r'(int|unsigned|size_t|uint32_t|uint16_t)\s+\w+\s*=\s*\w+\s*[\+\*]\s*[0-9]+',
            r'(int|unsigned)\s+\w+\s*=\s*\w+\s*[\+\*]\s*\w+',
        ],
        "severity": "MEDIUM",
        "cwe": "CWE-190",
        "description": "Potential integer overflow - no overflow checking"
    },
    
    "weak_crypto": {
        "patterns": [
            r'\brand\s*\(',
            r'\bsrand\s*\(',
            r'\b(MD5|SHA1|DES|RC4)\b',
            r'EVP_(md5|des|rc4)',
        ],
        "severity": "HIGH",
        "cwe": "CWE-327",
        "description": "Weak cryptographic algorithm usage"
    },
    
    "memory_issues": {
        "patterns": [
            r'free\s*\([^)]+\)\s*;(?!\s*\w+\s*=\s*NULL)',
        ],
        "severity": "MEDIUM",
        "cwe": "CWE-416",
        "description": "Pointer not set to NULL after free - potential use-after-free"
    },
    
    "null_pointer_risk": {
        "patterns": [
            r'\*\w+\s*(?!&&|\|\||if)',  # Dereferencing without null check
            r'(\w+)->(\w+)(?!\s*&&|\s*if)',  # Arrow operator without null check
        ],
        "severity": "MEDIUM",
        "cwe": "CWE-476",
        "description": "Potential null pointer dereference"
    },
    
    "interrupt_safety": {
        "patterns": [
            r'\bvolatile\b.*\bISR\b',
            r'interrupt_handler.*(?!volatile)',
            r'__interrupt.*(?!volatile)',
        ],
        "severity": "MEDIUM",
        "cwe": "CWE-362",
        "description": "Interrupt handler safety issue - missing volatile"
    },
    
    "format_string": {
        "patterns": [
            r'\bprintf\s*\(\s*[^"]\w+',  # printf with variable format
            r'\bsprintf\s*\([^,]+,\s*[^"]\w+',
            r'\bfprintf\s*\([^,]+,\s*[^"]\w+',
        ],
        "severity": "HIGH",
        "cwe": "CWE-134",
        "description": "Format string vulnerability"
    }
}


class SecurityFinding:
    def __init__(self, file_path: str, line_num: int, line_content: str, 
                 pattern_name: str, pattern_info: Dict):
        self.file_path = file_path
        self.line_num = line_num
        self.line_content = line_content.strip()
        self.pattern_name = pattern_name
        self.severity = pattern_info["severity"]
        self.cwe = pattern_info["cwe"]
        self.description = pattern_info["description"]
    
    def to_dict(self) -> Dict:
        return {
            "file": self.file_path,
            "line": self.line_num,
            "code": self.line_content,
            "vulnerability": self.pattern_name,
            "severity": self.severity,
            "cwe": self.cwe,
            "description": self.description
        }
    
    def __str__(self) -> str:
        return (f"[{self.severity}] {self.file_path}:{self.line_num}\n"
                f"  {self.cwe}: {self.description}\n"
                f"  Code: {self.line_content}\n")


def scan_file(file_path: Path) -> List[SecurityFinding]:
    """Scan a single C/C++ file for security patterns"""
    findings = []
    
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except Exception as e:
        print(f"Error reading {file_path}: {e}", file=sys.stderr)
        return findings
    
    for pattern_name, pattern_info in SECURITY_PATTERNS.items():
        for pattern_str in pattern_info["patterns"]:
            pattern = re.compile(pattern_str, re.IGNORECASE if pattern_name == "weak_crypto" else 0)
            
            for line_num, line in enumerate(lines, start=1):
                # Skip comments
                if line.strip().startswith('//') or line.strip().startswith('/*'):
                    continue
                
                if pattern.search(line):
                    finding = SecurityFinding(
                        str(file_path),
                        line_num,
                        line,
                        pattern_name,
                        pattern_info
                    )
                    findings.append(finding)
    
    return findings


def scan_directory(directory: Path, extensions: Tuple[str, ...] = ('.c', '.cpp', '.h', '.hpp')) -> List[SecurityFinding]:
    """Scan all C/C++ files in a directory"""
    all_findings = []
    
    for file_path in directory.rglob('*'):
        if file_path.is_file() and file_path.suffix in extensions:
            findings = scan_file(file_path)
            all_findings.extend(findings)
    
    return all_findings


def print_report(findings: List[SecurityFinding], output_format: str = 'text'):
    """Print scan results"""
    if output_format == 'json':
        report = {
            "total_findings": len(findings),
            "findings": [f.to_dict() for f in findings]
        }
        print(json.dumps(report, indent=2))
    
    else:  # text format
        print("=" * 80)
        print("CUSTOM PATTERN SECURITY SCAN RESULTS")
        print("=" * 80)
        print(f"\nTotal findings: {len(findings)}\n")
        
        # Group by severity
        by_severity = {}
        for finding in findings:
            by_severity.setdefault(finding.severity, []).append(finding)
        
        for severity in ['HIGH', 'MEDIUM', 'LOW']:
            if severity in by_severity:
                print(f"\n{'='*80}")
                print(f"{severity} SEVERITY ({len(by_severity[severity])} findings)")
                print('='*80)
                for finding in by_severity[severity]:
                    print(f"\n{finding}")
        
        # Summary by vulnerability type
        print("\n" + "=" * 80)
        print("SUMMARY BY VULNERABILITY TYPE")
        print("=" * 80)
        
        by_type = {}
        for finding in findings:
            by_type.setdefault(finding.pattern_name, []).append(finding)
        
        for vuln_type, vuln_findings in sorted(by_type.items()):
            print(f"\n{vuln_type}: {len(vuln_findings)} findings")
            for finding in vuln_findings:
                print(f"  - {finding.file_path}:{finding.line_num}")


def main():
    if len(sys.argv) < 2:
        print("Usage: custom_pattern_scanner.py <file_or_directory> [--json]")
        print("\nScans C/C++ code for security vulnerabilities using custom patterns")
        print("\nOptions:")
        print("  --json    Output results in JSON format")
        sys.exit(1)
    
    target = Path(sys.argv[1])
    output_format = 'json' if '--json' in sys.argv else 'text'
    
    if not target.exists():
        print(f"Error: {target} does not exist", file=sys.stderr)
        sys.exit(1)
    
    # Scan
    if target.is_file():
        findings = scan_file(target)
    else:
        findings = scan_directory(target)
    
    # Report
    print_report(findings, output_format)
    
    # Exit with error code if high severity findings
    high_severity = [f for f in findings if f.severity == 'HIGH']
    sys.exit(1 if high_severity else 0)


if __name__ == "__main__":
    main()
