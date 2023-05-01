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

g = Github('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')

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
    for item in data:
        base, private = get_base_target_branch(int(data[item]["pr_number"]))
        data[item]['base_branch'] = base
        data[item]['private_branch'] = private

        log.info(f'PR number: {data[item]["pr_number"]}')

        if not is_valid_hash(data[item]['last_sec_sign']):
            log_msg = f"Hash: {data[item]['last_sec_sign']} is not valid"
            log.exception(log_msg)
            email_msg = f"PR Number {data[item]['pr_number']}<br>" + log_msg
            SendInfoEmail(email_msg, error=True)
            continue

        pr_path = os.path.join(PATH_FILES, str(data[item]["pr_number"]))
        worktree_path_left = os.path.join(pr_path, data[item]["base_branch"])
        worktree_path_right = os.path.join(pr_path, 'private')

        try:
            os.makedirs(pr_path)
        except FileExistsError:
            SendInfoEmail(f"PR Number {data[item]['pr_number']} already downloaded and exist in Files/{data[item]['pr_number']}", error=False)
            log.exception('PR already downloaded!')
            continue

        cmd = f'git pull'
        if not execute_cmd(cmd, PATH_TEMPLATE):
            SendInfoEmail(f"PR Number {data[item]['pr_number']}<br>Error Executing Command {cmd}", error=True)
            continue

        cmd = f"git worktree add {worktree_path_left} {data[item]['last_sec_sign']}"
        if not execute_cmd(cmd, PATH_TEMPLATE):
            SendInfoEmail(f"PR Number {data[item]['pr_number']}<br>Error Executing Command {cmd}", error=True)
            continue

        cmd = f'git worktree add {worktree_path_right} {data[item]["private_branch"]}'
        if not execute_cmd(cmd, PATH_TEMPLATE):
            SendInfoEmail(f"PR Number {data[item]['pr_number']}<br>Error Executing Command {cmd}", error=True)
            continue

        cmd_bc = f'BCompare {worktree_path_left} {worktree_path_right}'
        cmd = f'start cmd /k "code {worktree_path_right} && {cmd_bc} && exit"'
        try:
            print()
            log.info(cmd)
            print()
            subprocess.run(cmd, text=True, cwd=PATH_TEMPLATE, check=True, shell=True)
        except subprocess.CalledProcessError as e:
            SendInfoEmail(f"PR Number {data[item]['pr_number']}<br>Error Executing Command {cmd}", error=True)
            log.exception(f"Error executing command: {e}")

        SendInfoEmail(f"PR Number {data[item]['pr_number']} is ready to review", error=False)
