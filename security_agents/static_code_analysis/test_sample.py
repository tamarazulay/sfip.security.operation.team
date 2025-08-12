#!/usr/bin/env python3
"""
Test sample code with various security issues for SafeDep Vet testing
"""
import os
import subprocess
import hashlib

# Hardcoded secrets (security issue)
API_KEY = "[REDACTED_API_KEY_PATTERN]"
PASSWORD = "[REDACTED_PASSWORD]"
SECRET_TOKEN = "[REDACTED_GITHUB_TOKEN_PATTERN]"

# Weak cryptography (security issue)
def weak_hash(data):
    return hashlib.md5(data.encode()).hexdigest()

# Command injection vulnerability
def run_command(user_input):
    command = f"ls {user_input}"
    os.system(command)  # Dangerous!
    
# SQL injection potential
def query_user(username):
    query = f"SELECT * FROM users WHERE name = '{username}'"
    return query

# Buffer overflow potential (Python is safer but pattern still detectable)
def unsafe_copy():
    data = "A" * 10000
    # This would be problematic in C/C++
    return data

# Use of eval (code injection)
def dynamic_exec(code):
    return eval(code)

# Insecure random
import random
def generate_token():
    return str(random.random())

if __name__ == "__main__":
    print("Test security patterns")
    print(weak_hash("test"))
    print(generate_token())
