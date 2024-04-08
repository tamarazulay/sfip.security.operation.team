import re
import argparse

def extract_data(log_file):
    build_name_pattern = r'Build .+ \(Release\).*"|Build .+ \(Debug\).*"'
    url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'
    build_info = {}

    with open(log_file, 'r') as file:
        for line in file:
            build_name_match = re.search(build_name_pattern, line)
            url_match = re.search(url_pattern, line)
            if build_name_match and url_match:
                build_name = build_name_match.group()[:-1]
                url = url_match.group()
                if build_name not in build_info:
                    build_info[build_name] = url

    return build_info


def fetch_and_extract_data(build_info):
    import requests

    proxy = {
        'https': 'http://proxy-chain.intel.com:911',
    }

    search_patterns = ['build_macros.canary_analyzer:', 'build_macros.cfi_analyzer:', 'build_macros.check.is.release:']
    end_pattern = 'build_macros.check.is.release:'
    data_info = {}

    for build_name, url in build_info.items():
        response = requests.get(url + '/consoleText', proxies=proxy)
        data = response.text.split('\n')
        for pattern in search_patterns:
            data_info[pattern] = []
            start_collecting = False
            for line in data:
                if pattern in line:
                    start_collecting = True
                if start_collecting:
                    data_info[pattern].append(line)
                if end_pattern in line:
                    start_collecting = False

    return data_info

parser = argparse.ArgumentParser(description='Process a log file.')
parser.add_argument('log_file', help='The name of the log file to process.')
args = parser.parse_args()

build_info = extract_data(args.log_file)

with open(f'output_{args.log_file}', 'w') as f:
    for ind, (build_name, url) in enumerate(build_info.items()):
        f.write(f'{ind+1}). Build Name: {build_name}\n\tURL: {url}\n\n')

print('Output file created successfully')

# data_info = fetch_and_extract_data(build_info)

# for pattern, data in data_info.items():
#     print(f'Pattern: {pattern}\nData:')
#     for line in data:
#         print(line)
#     print('\n')
