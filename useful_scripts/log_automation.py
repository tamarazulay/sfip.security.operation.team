'''
1. Extract list of builds from the log file
2. For each build:
    - Extract console output
    - Parse out tools output
    - For each tool:
        Identify Pass/Fail
'''

import os
import re
import shutil
import json
from jenkinsapi.jenkins import Jenkins
from jenkinsapi.custom_exceptions import NotFound
from pprint import pprint
from pathlib import Path
import sys
from urllib.error import HTTPError
from dotenv import load_dotenv
from dotenv import load_dotenv

load_dotenv()

if len(sys.argv) < 2:
    print("Please provide the path to the log file as an argument.")
    sys.exit(1)

LOG_FILE = sys.argv[1]

OUTPUT_FOLDER = Path(f'./{LOG_FILE.split("/")[-1].split(".")[0]}')
OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

destination_path = OUTPUT_FOLDER / LOG_FILE
shutil.move(LOG_FILE, destination_path)
LOG_FILE = destination_path

jenking_username = os.getenv('JENKINS_USERNAME')
jenkins_tokens = {
    'ipas-sfip-irci1': os.getenv('IPAS_SFIP_IRCI1_TOKEN'),
    'ipas-sfip-irci2': os.getenv('IPAS_SFIP_IRCI2_TOKEN'),
    'ipas-sfip-irci3': os.getenv('IPAS_SFIP_IRCI3_TOKEN'),
    'ipas-sfip-irci4': os.getenv('IPAS_SFIP_IRCI4_TOKEN'),
    'ipas-sfip-irci5': os.getenv('IPAS_SFIP_IRCI5_TOKEN'),
    'ipas-sfip-ci1': os.getenv('IPAS_SFIP_CI1_TOKEN'),
    'ipas-sfip-ci2': os.getenv('IPAS_SFIP_CI2_TOKEN'),
    'ipas-sfip-ci3': os.getenv('IPAS_SFIP_CI3_TOKEN'),
    'ipas-sfip-ci4': os.getenv('IPAS_SFIP_CI4_TOKEN'),
    'ipas-sfip-ci5': os.getenv('IPAS_SFIP_CI5_TOKEN'),
    'ipas-sfip-ci6': os.getenv('IPAS_SFIP_CI6_TOKEN'),
    'ipas-sfip-baas1': os.getenv('IPAS_SFIP_BAAS1_TOKEN'),
    'ipas-sfip-baas2': os.getenv('IPAS_SFIP_BAAS2_TOKEN'),
    'ipas-sfip-baas3': os.getenv('IPAS_SFIP_BAAS3_TOKEN'),
    'ipas-sfip-baas4': os.getenv('IPAS_SFIP_BAAS4_TOKEN'),
}

results_file = OUTPUT_FOLDER / 'tools_results.json'


def extract_builds_from_log():
    '''
    Extracts the build names and URLs from the log file.
    '''

    build_name_pattern = r'Build .+\(Release\).*"|Build .+\(Debug\).*"'
    url_pattern = r'https?://[^\s<>"]+|www\.[^\s<>"]+'

    build_info = {}

    with open(LOG_FILE, 'r') as file:
        for line in file:
            build_name_match = re.search(build_name_pattern, line)
            url_match = re.search(url_pattern, line)
            if build_name_match and url_match:
                build_name = build_name_match.group()[:-1]
                url = url_match.group()
                if build_name not in build_info:
                    build_info[build_name] = url

    return build_info

def analyze_build(build_name, build_url):
    """
    build url ex: 'https://cje-ir-prod01.devtools.intel.com/ipas-sfip-irci3/job/sfip/job/BAAS/468'
    need to parse out and get: 'https://cje-ir-prod01.devtools.intel.com/ipas-sfip-irci3', 'BAAS', '468'
    """
    # Parse out and get the required information from the build_url
    parsed_url = build_url.split('/')
    jenkins_url = '/'.join(parsed_url[:4])
    job_name = 'sfip/BAAS'
    build_number = int(parsed_url[-1])

    # print("Build URL:", build_url)

    ant_target, console_output = get_console_output(build_url, jenkins_url, job_name, build_number)

    if not console_output:
        return

    # if ant_target != build_name:
        # print(f'Ant Target: {ant_target}')
        # print(f'Build Name: {build_name}')
        # print('Ant Target and Build Name do not match.')

    try:
        tools_output = get_tools_output(console_output)

        # Save the build name + tools output to a file
        output_folder = OUTPUT_FOLDER / 'build_outputs'
        output_folder.mkdir(exist_ok=True)

        output_file = output_folder / f'{build_name}.json'
        with open(output_file, 'w') as f:
            json.dump(tools_output, f, indent=4)

        cet, cfi, canary = analyze_tools_output(tools_output)

        # insert the results into a dictioary
        results = {
            'CET': cet,
            'CFI': cfi,
            'Canary': canary
        }

    except Exception:
        results = {
            "manual": f"Can't analyze the build, Please chack manually. {build_url}"
        }

    # Save the results to a file that will hold results of all builds
    if not os.path.isfile(results_file):
        with open(results_file, 'w') as f:
            json.dump({build_name: results}, f, indent=4)
    else:
        with open(results_file, 'r+') as f:
            data = json.load(f)
            data[build_name] = results
            f.seek(0)
            json.dump(data, f, indent=4)
            f.truncate()

def get_console_output(full_url, jenkins_url, job_name, build_number):
    token = jenkins_tokens.get(jenkins_url.split('/')[-1], None)
    if not token:
        print(f'Token not found for {jenkins_url}, {full_url}')
        return None, None
    try:
        jenkins = Jenkins(jenkins_url, username=jenking_username, password=token)
    except HTTPError:
        print(f'Build Not Found! Please check manually. {full_url}')
        return None, None

    # Get the job
    job = jenkins[job_name]

    try:
        # Get the build
        build = job.get_build(build_number)
        print(build)
    except NotFound:
        print(f'Build Not Found! Please check manually. {full_url}')
        return None, None

    # Get the console output
    console_output = build.get_console().split('\n')

    # Save the console output to a file
    output_folder = OUTPUT_FOLDER / 'console_outputs'
    output_folder.mkdir(exist_ok=True)

    output_file = output_folder / f'{build_name}_console.txt'
    with open(output_file, 'w') as f:
        f.write('\n'.join(console_output))

    json_data = build.get_params()['build_json']
    json_data = json.loads(json_data)

    ant_target = json_data['buildInfo']['antTarget']

    return ant_target, console_output



def get_tools_output(console_output):
    search_patterns = ['build_macros.canary_analyzer:', 'build_macros.cfi_analyzer:', 'build_macros.CET:']
    end_pattern = 'build_macros.check.is.release:'
    data_info = {}

    for pattern in search_patterns:
        data_info[pattern] = []
        start_collecting = False
        for line in console_output:
            if pattern in line:
                start_collecting = True
            if end_pattern in line:
                start_collecting = False                
            if start_collecting:
                data_info[pattern].append(line)

    return data_info

def analyze_tools_output(tools_output):
    cet = analyze_cet(tools_output['build_macros.CET:'])
    cfi = analyze_cfi(tools_output['build_macros.cfi_analyzer:'])
    canary = analyze_canary(tools_output['build_macros.canary_analyzer:'])

    # print(f'CET: {cet}')
    # print(f'CFI: {cfi}')
    # print(f'Canary: {canary}')

    return cet, cfi, canary

def analyze_cet(output):
    return '| The test:  Passed' in '\n'.join(output)

def analyze_cfi(output):
    output = '\n'.join(output)
    if '[!] The test Passed!!!' in output:
        return True

    if 'No need to test this build' in output or\
        'Not testing FOSTHI build' in output:
        return True

    return False

def analyze_canary(output):
    output = '\n'.join(output)
    if '[*] The test passed' in output:
        return True

    if 'No need to test this build' in output or\
        'Not testing FOSTHI build' in output:
        return True

    return False


builds = extract_builds_from_log()
print(f'Found {len(builds)} builds!')
if len(builds) == 0:
    sys.exit(1)

print('Analyzing Canary, CET and CFI for each build...\n')

for i, (build_name, build_url) in enumerate(builds.items()):
    print(f'{i+1}. ', end='')
    analyze_build(build_name, build_url)

print()
print()

if not results_file.exists():
    sys.exit(0)

# analyze tools_results.json and print if some test was failed.
with open(results_file, 'r') as f:
    results = json.load(f)
    failed_tests = []
    for build, result in results.items():
        for tool, status in result.items():
            if tool == 'manual':
                failed_tests.append(f'{build}: {status}')
                continue
            if not status:
                failed_tests.append(f'{tool} in {build} failed. URL: {builds[build]}')
    if not failed_tests:
        print("All tests passed!")
    else:
        print("Some tests failed:")
        for test in failed_tests:
            print(f'\t- {test}')
