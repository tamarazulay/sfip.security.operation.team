import requests
from requests.auth import HTTPBasicAuth
import json
import os

# Configuration
quickbuild_url = 'https://sfip-qb.intel.com/'
build_id = '35594350'  # Replace with your actual build ID
username = os.getenv('QB_USERNAME')  # Use environment variable for security
password = os.getenv('QB_PASSWORD')  # Use environment variable for security

if not username or not password:
    raise ValueError("QB_USERNAME and QB_PASSWORD environment variables are required but not set")

# API endpoint to get build logs
log_url = f'{quickbuild_url}/build/{build_id}/log'

# Make the request
# response = requests.get(log_url, auth=HTTPBasicAuth(username, password))

headers = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "en-US,en;q=0.9,he-IL;q=0.8,he;q=0.7",
    "Connection": "keep-alive",
    # SECURITY: Removed real session cookies - implement proper authentication instead
    # "Cookie": "[REDACTED_SESSION_COOKIES_FOR_SECURITY]",
    "Host": "sfip-qb.intel.com",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "sec-ch-ua": "\"Not/A)Brand\";v=\"8\", \"Chromium\";v=\"126\", \"Google Chrome\";v=\"126\"",
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": "\"Windows\""
}

response = requests.get(log_url, headers=headers)

# Check if the request was successful
if response.status_code == 200:
    log_content = response.text
    # Save the log to a file
    with open('build_log.txt', 'w') as log_file:
        log_file.write(log_content)
    print('Log downloaded and saved as build_log.txt')
else:
    print(f'Failed to download log. Status code: {response.status_code}')
    print(f'Response: {response.text}')
