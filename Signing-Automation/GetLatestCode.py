import subprocess
import os
import requests
from github import Github
import logger as log
from send_email import SendInfoEmail

PATH_FILES = os.path.join(os.path.dirname(__file__), 'Files')
REPO = r'firmware.security.cse.main'
PATH_TEMPLATE = os.path.join(PATH_FILES, REPO)

proxies = {
    "http": 'http://proxy02.iil.intel.com:911/',
    "https": 'http://proxy02.iil.intel.com:912/'
}

# Set environment variables for the proxy settings
os.environ["HTTP_PROXY"] = proxies["http"]
os.environ["HTTPS_PROXY"] = proxies["https"]

# Initialize GitHub with token from environment variable
github_token = os.getenv('GITHUB_TOKEN')
if not github_token:
    raise ValueError("GITHUB_TOKEN environment variable is required but not set")
g = Github(github_token)

# Set the session to use the proxy
session = requests.Session()
session.proxies = proxies


def execute_cmd(cmd, pwd, shell=False):
    try:
        print()
        log.info(cmd)
        print()
        subprocess.run(cmd.split(), text=True, cwd=pwd, check=True, shell=shell)
    except subprocess.CalledProcessError as e:
        log.exception(f"Error executing command: {e}")
        return False
    return True


def get_base_target_branch(pr_num):
    repo = g.get_repo("intel-restricted/firmware.security.cse.main")
    pr = repo.get_pull(pr_num)

    return pr.base.ref, pr.head.ref


def is_valid_hash(hash_to_check):
    try:
        repo = g.get_repo("intel-restricted/firmware.security.cse.main")
        commit = repo.get_commit(hash_to_check)
        return commit is not None
    except:
        return False


def create_worktree(data):
    base, private = get_base_target_branch(int(data["pr_number"]))
    data['base_branch'] = base
    data['private_branch'] = private

    log.info(f'PR number: {data["pr_number"]}')

    if not is_valid_hash(data['last_sec_sign']):
        log_msg = f"Hash: {data['last_sec_sign']} is not valid"
        log.exception(log_msg)

        return {
            'title': "Hash not valid",
            'more_info': f"<br>{log_msg}<br>Please follow the instructions and open a new ticket<br>Sender: {data['sender']}",
            'error': True
        }

    pr_path = os.path.join(PATH_FILES, str(data["pr_number"]))
    worktree_path_left = os.path.join(pr_path, data["base_branch"])
    worktree_path_right = os.path.join(pr_path, 'private')

    try:
        os.makedirs(pr_path)
    except FileExistsError:
        log_msg = 'PR already downloaded'
        log.exception(log_msg)

        return {
            'title': log_msg,
            'more_info': f"<br>PR Number {data['pr_number']} already downloaded and exist in Files/{data['pr_number']}",
            'error': False
        }

    cmd = f'git pull'
    if not execute_cmd(cmd, PATH_TEMPLATE):
        return {
            'title': 'Error Executing Command',
            'more_info': f"Error Executing Command: {cmd}",
            'error': True
        }

    cmd = f"git worktree add {worktree_path_left} {data['last_sec_sign']}"
    if not execute_cmd(cmd, PATH_TEMPLATE):
        return {
            'title': 'Error Executing Command',
            'more_info': f"Error Executing Command: {cmd}",
            'error': True
        }

    cmd = f'git worktree add {worktree_path_right} {data["private_branch"]}'
    if not execute_cmd(cmd, PATH_TEMPLATE):
        return {
            'title': 'Error Executing Command',
            'more_info': f"Error Executing Command: {cmd}",
            'error': True
        }

    cmd_bc = f"BCompare {os.path.join(worktree_path_left, 'fw', 'src')} {os.path.join(worktree_path_right, 'fw', 'src')}"
    cmd = f'start cmd /k "code {worktree_path_right} && {cmd_bc} && exit"'
    try:
        print()
        log.info(cmd)
        print()
        subprocess.run(cmd, text=True, cwd=PATH_TEMPLATE, check=True, shell=True)
    except subprocess.CalledProcessError as e:
        log.exception(f"Error executing command: {e}")
        return {
            'title': 'Error Executing Command',
            'more_info': f"Error Executing Command: {cmd}",
            'error': True
        }

    return {
        'title': f"Ready To Review",
        'error': False
    }
