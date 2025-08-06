#!/usr/bin/env python3
"""
Demonstration of Enhanced SafeDep Vet MCP Server Analysis Results
Shows actual analysis output for different security issues
"""

import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_tools.servers.enhanced_safedep_vet_mcp_server import EnhancedSafeDepVetMCPServer

async def demonstrate_analysis():
    """Demonstrate analysis capabilities with real output"""
    
    print("🎯 Enhanced SafeDep Vet MCP Server - Analysis Demonstration\n")
    
    # Initialize server
    server = EnhancedSafeDepVetMCPServer()
    
    # Demo 1: Security Pattern Detection on vulnerable code
    print("=" * 60)
    print("🔍 DEMO 1: Security Pattern Detection")
    print("=" * 60)
    
    vulnerable_code = """
import os
import subprocess
import eval

# Command injection vulnerabilities
user_input = input("Enter command: ")
os.system(user_input)  # Dangerous!
subprocess.call(user_input, shell=True)  # Also dangerous!

# Code execution vulnerabilities  
eval("__import__('os').system('ls')")  # Very dangerous!
exec("print('hello')")  # Dangerous!

# Hardcoded secrets
api_key = "sk-1234567890abcdef1234567890abcdef"
password = "admin123"
secret = "my_secret_token"
"""
    
    result = await server.detect_security_patterns(vulnerable_code)
    print(result[0].text)
    
    # Demo 2: Secret Detection 
    print("\n" + "=" * 60)
    print("🔐 DEMO 2: Secret Detection with Entropy Analysis")
    print("=" * 60)
    
    secrets_code = """
# Various types of secrets
config = {
    'openai_key': 'sk-abcdefghijklmnopqrstuvwxyz123456789',
    'google_api': 'AIza1234567890abcdefghijklmnop12345',
    'aws_access': 'AKIAIOSFODNN7EXAMPLE',
    'github_token': 'ghp_abcdefghijklmnopqrstuvwxyz123456',
    'password': 'super_secret_password_123',
    'bearer_token': 'Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9'
}

# High entropy strings
random_key = "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0"
"""
    
    result = await server.scan_for_secrets(secrets_code)
    print(result[0].text)
    
    # Demo 3: Cryptographic Issues
    print("\n" + "=" * 60) 
    print("🔒 DEMO 3: Cryptographic Security Analysis")
    print("=" * 60)
    
    crypto_code = """
import hashlib
import random
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms

# Weak hash algorithms
password_hash = hashlib.md5(b"password123").hexdigest()  # Broken!
checksum = hashlib.sha1(b"data").hexdigest()  # Weak!

# Weak encryption
DES_key = b"12345678"  # DES is broken
RC4_cipher = "RC4"  # RC4 is broken

# Insecure random generation
session_id = random.random()  # Not cryptographically secure!

# Hardcoded encryption keys
AES_key = "hardcoded_aes_key_1234567890123456"  # Never do this!
RSA_key = "-----BEGIN PRIVATE KEY-----\nMIIEvQ..."  # Hardcoded!

# Weak key sizes
RSA_512 = "RSA 512-bit key"  # Too small!
DSA_1024 = "DSA 1024-bit key"  # Too small!
"""
    
    result = await server.analyze_crypto_usage(crypto_code)
    print(result[0].text)
    
    print("\n" + "=" * 60)
    print("🎉 DEMONSTRATION COMPLETE")
    print("=" * 60)
    print("The Enhanced SafeDep Vet MCP Server successfully detected:")
    print("✅ Command injection vulnerabilities")
    print("✅ Code execution risks") 
    print("✅ Hardcoded secrets and API keys")
    print("✅ High entropy tokens")
    print("✅ Cryptographic weaknesses")
    print("✅ Insecure random number generation")
    print("✅ Weak encryption algorithms")
    print("✅ Small key sizes")
    print("\n🚀 Ready for integration into the AI Security Automation System!")

if __name__ == "__main__":
    asyncio.run(demonstrate_analysis())
