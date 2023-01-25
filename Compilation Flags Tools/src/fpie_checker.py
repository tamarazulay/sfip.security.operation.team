"""
This script parses the .elf files in the Bin folder in order to analyze and determine which libs compiled w\o 'fpie' flag.
The output is in the log file in 'output' folder.

The analyze searches for the fpie indicator inside the objdump of each .elf file.

Written by Idan Mashriki, October 22
"""

import argparse
import log_wrapper as log
import tools
import os
from os.path import exists as file_exists

FPIE_IND = '.get_pc_thunk.'
THRESHOLD = 5
DUMP_PATH = os.path.join('..', 'dump')
TOOLS_PATH = os.path.join('..', 'tools')
ELF_PATH = os.path.join('..', 'input', 'REL')

BUILD_OPTIONS_PATH = os.path.join('..', 'input', 'build_options.txt')

# Modules that will be checked for having 'fpie' enabled
fpie_required = [
    'amt',
    'loadmgr',
    'kernel',
    'wlan_drv'
]

# Modules that will be allow to compile without 'fpie' enabled
fpie_whitelist = [
    'pavp',
    'amt',
    'idlm'
]

# Projects to check
projects = [
    'ADL',
    'DG1',
    'DG2',
    'DG3',
    'eaglestream',
    'LNL',
    'MTL',
    'RPL',
    'TGL'


    "CFL",
    "CNL",
    "WHL",
    "ICL",
    "LKF",
    "CML",
    "JSL",
    "CMPV",
    "whitley",
    "eaglestream"
]

def fpie_check():
    objdump()


    # Analyze all dump files
    enabled_in = []
    not_enabled_in = []

    for filename in os.scandir(DUMP_PATH):
        if filename.is_file():
            if isFpieEnabled(filename.path):
                enabled_in.append(filename.path[8:-8])
                # log.add_info_message(f'| [!] fpie is enabled in {filename.path[8:-8]} !')
            else:
                not_enabled_in.append(filename.path[8:-8])
                # log.add_exception_message(f'| [!] fpie is not enabled in {filename.path[8:-8]} !')
    

    # Compare the analyze with whitelist
    not_enabled_in = list(set(not_enabled_in) - set(fpie_whitelist))
    for module in not_enabled_in: 
        log.add_exception_message(f'| [!] fpie is not enabled in {module} !')

    for module in enabled_in: 
        log.add_info_message(f'| [!] fpie is enabled in {module} !')

    # Analyze only 'fpie_required' modules
    '''
    for mod in fpie_required:
        filename = os.path.join(DUMP_PATH, f'{mod}.elf.asm')
        if file_exists(filename):
            if not isFpieEnabled(filename):
                log.add_exception_message(f'| [X] fpie is not enabled in {mod}!')
            else:
                log.add_exception_message(f'| [V] fpie is enabled in {mod}!')
    '''


def objdump():
    """
    This method finds all .elf files that listed in "fpie_required" and generating an objdump for each.
    """
    elfs_list = []

    # Add all elf files in Bin
    for filename in os.scandir(ELF_PATH):
        if filename.is_file():
            if filename.path.endswith('.elf'):
                elfs_list.append(filename.path)
    # Add only 'fpie_required' elf files
    '''
    for mod in fpie_required:
        filename = os.path.join(ELF_PATH, f'{mod}.elf')
        if file_exists(filename):
            elfs_list.append(filename)
        else:
            log.add_info_message(f'| [-] {mod}.elf not exist')
    '''

    tools.generate_objdump_from_files(elfs_list, DUMP_PATH, TOOLS_PATH, verbose=True)


def isFpieEnabled(file):
    """
    This method decides if module's 'fpie' is Enabled/Disabled.
    Input: Path of .asm file of the module
    """
    try:
        with open(file, 'r') as f:
            data = f.read()
            occurs = data.count(FPIE_IND)
    except:
        log.add_error_message(f'| [!] cant open file {file}')
        log.raise_exit_code()

    return occurs > THRESHOLD


def getProj():
    with open(BUILD_OPTIONS_PATH) as build_options:
        for line in build_options:
            if line.startswith("PROJ="):
                project=line.split("=")[1].strip()
    return project


if __name__ == "__main__":
    arg_parser = argparse.ArgumentParser(description='Parse Bin folder in order to verify fpie is enabled in relevant modules')
    arg_parser.add_argument('-ELF_PATH', metavar="Path to ELF files", type=str, help="Path to ELF files to be analyzed", default=ELF_PATH)
    args = arg_parser.parse_args()

    ELF_PATH = args.ELF_PATH
    if not os.path.exists(ELF_PATH):
        log.add_error_message('[!] ELF path not exists')
    # print(getProj())
    fpie_check()
    log.raise_exit_code()
