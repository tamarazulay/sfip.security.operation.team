"""
Configuration for Firmware Security Agent
Customize security patterns, tool settings, and analysis parameters
"""

# Static Analysis Tool Configuration
STATIC_ANALYSIS_TOOLS = {
    "cppcheck": {
        "enabled": True,
        "flags": [
            "--enable=all",
            "--force",
            "--platform=embedded",
            "--xml",
            "--xml-version=2",
            "--suppress=missingInclude"
        ],
        "timeout": 300  # seconds
    },
    "flawfinder": {
        "enabled": True,
        "flags": [
            "--context",
            "--minlevel=1"
        ],
        "timeout": 180
    },
    "clang_static_analyzer": {
        "enabled": True,
        "checkers": [
            "security",
            "unix",
            "core"
        ],
        "timeout": 300
    },
    "clang_tidy": {
        "enabled": True,
        "checks": [
            "bugprone-*",
            "cert-*",
            "clang-analyzer-*",
            "concurrency-*",
            "cppcoreguidelines-*",
            "performance-*",
            "portability-*",
            "readability-*",
            "security-*"
        ],
        "timeout": 300
    }
}

# Docker Security Configuration
DOCKER_CONFIG = {
    "image_name": "static-analyzer",
    "network": "none",  # No network access
    "read_only": True,  # Read-only filesystem
    "memory_limit": "2g",
    "cpu_limit": "2.0",
    "tmpfs_size": "200m",
    "capabilities": [],  # Drop all capabilities
    "security_opts": ["no-new-privileges"]
}

# Security Pattern Definitions
SECURITY_PATTERNS = {
    "dangerous_functions": {
        "pattern": r"strcpy|strcat|sprintf|gets|scanf",
        "severity": "HIGH",
        "cwe": "CWE-120",
        "description": "Use of dangerous string functions without bounds checking"
    },
    "memory_issues": {
        "pattern": r"malloc.*(?!.*free)|free.*(?!.*=.*NULL)",
        "severity": "MEDIUM",
        "cwe": "CWE-401",
        "description": "Potential memory leak or use-after-free"
    },
    "crypto_weaknesses": {
        "pattern": r"rand\(|MD5|SHA1|DES",
        "severity": "MEDIUM",
        "cwe": "CWE-327",
        "description": "Use of weak cryptographic algorithms"
    },
    "hardcoded_secrets": {
        "pattern": r'password.*=.*"|key.*=.*"|secret.*=.*"',
        "severity": "CRITICAL",
        "cwe": "CWE-798",
        "description": "Hardcoded credentials in source code"
    },
    "format_strings": {
        "pattern": r"printf\s*\([^,)]*\)|sprintf\s*\([^,)]*,\s*[^,)]*\)",
        "severity": "HIGH",
        "cwe": "CWE-134",
        "description": "Potential format string vulnerability"
    },
    "integer_overflow": {
        "pattern": r"unsigned\s+char.*\+\+|int.*\*.*sizeof",
        "severity": "MEDIUM",
        "cwe": "CWE-190",
        "description": "Potential integer overflow"
    }
}

# CWE Mappings for Common Vulnerabilities
CWE_DEFINITIONS = {
    "CWE-120": {
        "name": "Buffer Overflow",
        "description": "Buffer Copy without Checking Size of Input",
        "severity_default": "HIGH"
    },
    "CWE-190": {
        "name": "Integer Overflow",
        "description": "Integer Overflow or Wraparound",
        "severity_default": "MEDIUM"
    },
    "CWE-416": {
        "name": "Use After Free",
        "description": "Use of Memory After Free",
        "severity_default": "HIGH"
    },
    "CWE-362": {
        "name": "Race Condition",
        "description": "Concurrent Execution using Shared Resource",
        "severity_default": "MEDIUM"
    },
    "CWE-798": {
        "name": "Hardcoded Credentials",
        "description": "Use of Hard-coded Credentials",
        "severity_default": "CRITICAL"
    },
    "CWE-78": {
        "name": "Command Injection",
        "description": "OS Command Injection",
        "severity_default": "CRITICAL"
    },
    "CWE-134": {
        "name": "Format String",
        "description": "Use of Externally-Controlled Format String",
        "severity_default": "HIGH"
    },
    "CWE-401": {
        "name": "Memory Leak",
        "description": "Missing Release of Memory after Effective Lifetime",
        "severity_default": "MEDIUM"
    },
    "CWE-327": {
        "name": "Broken Crypto",
        "description": "Use of a Broken or Risky Cryptographic Algorithm",
        "severity_default": "MEDIUM"
    }
}

# LLM Configuration
LLM_CONFIG = {
    "temperature": 0.0,  # Deterministic output
    "max_retries": 3,
    "timeout": 60,  # seconds
    "model_fallback": True  # Try alternate models if primary fails
}

# Analysis Thresholds
ANALYSIS_THRESHOLDS = {
    "min_confidence": 0.5,  # Minimum confidence to report vulnerability
    "max_files": 100,  # Maximum files to analyze in one run
    "max_vulnerabilities": 500,  # Maximum vulnerabilities to report
    "severity_weights": {
        "CRITICAL": 10,
        "HIGH": 5,
        "MEDIUM": 2,
        "LOW": 1
    }
}

# File Extensions to Analyze
SUPPORTED_EXTENSIONS = [
    ".c",
    ".cpp",
    ".cc",
    ".cxx",
    ".h",
    ".hpp",
    ".hh",
    ".hxx"
]

# Excluded Directories
EXCLUDED_DIRS = [
    "test",
    "tests",
    "examples",
    "third_party",
    "external",
    "vendor",
    ".git",
    "__pycache__"
]

# Report Configuration
REPORT_CONFIG = {
    "include_code_snippets": True,
    "snippet_context_lines": 3,
    "include_tool_raw_output": False,
    "generate_markdown": True,
    "generate_json": True,
    "generate_sarif": False,  # Future enhancement
}

# Notification Configuration
NOTIFICATION_CONFIG = {
    "slack": {
        "enabled": False,
        "webhook_url": "",
        "channel": "#security-reviews",
        "notify_on_critical": True
    },
    "email": {
        "enabled": False,
        "smtp_server": "",
        "from_address": "",
        "to_addresses": [],
        "notify_on_critical": True
    }
}

# Logging Configuration
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "security_agent.log",
    "max_size": 10 * 1024 * 1024,  # 10MB
    "backup_count": 5
}
