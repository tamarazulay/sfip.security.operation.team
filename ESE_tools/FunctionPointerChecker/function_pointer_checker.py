"""
Function Pointer Checker for ESE
This tool designed to verify the final binary do not use any 
function pointer (with one exception).
The tool built for ESE use but may be used for other projects as well.

Author: Idan Mashriki
"""


# region Imports

import argparse
import os
import re
import sys

import_path = os.path.join(os.path.dirname(__file__), '..')
sys.path.append(import_path)

from INCLUDE import tools
from INCLUDE import logger as log
from INCLUDE.send_email import SendErrorEmail

# endregion


# region Globals

DUMP_DEFAULT = os.path.abspath(os.path.join(os.path.dirname(__file__), "DUMP"))

ELF_PATH = None
DUMP_PATH = DUMP_DEFAULT
LOG_PATH = os.path.join(os.path.dirname(__file__), '..', 'LOGS', 'function_pointer_checker.log')
TOOLS_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "TOOLS"))

DELETE_DUMP = False
DEBUG = False
TEST = False

func_ptr = re.compile(r'(call|jmp)\s+\*')

ALLOWED_FUNCS = {'pre_load': 1}

# endregion


# region Tests

def count_functions_with_func_ptr():
    global DUMP_PATH

    for item in os.listdir(DUMP_PATH):
        DUMP_PATH = os.path.join(DUMP_PATH, item)
        break

    if DEBUG:
        log.debug(f"Reading dump file: {DUMP_PATH}")

    try:
        with open(DUMP_PATH, "r") as dump_file:
            dump_contents = dump_file.read()
    except FileNotFoundError as e:
        log.error(f"Error reading dump file: {e}")
        return []
    
    if DEBUG:
        log.debug("Processing dump file...")

    # Split all functions
    functions = [f for f in dump_contents.split("\n\n") if '*' in f]

    # Extract function names
    function_names = [f.split("\n")[0].split("<")[1][:-2] for f in functions]
    
    # Count function pointers in every function
    function_pointers_count = [len(func_ptr.findall(f)) for f in functions]

    # Keep only the functions with function pointers
    function_pointers_dict = {f_name: count for f_name, count in zip(function_names, function_pointers_count) if count > 0}
    
    return function_pointers_dict


def run_test():
    try:
        # Run objdump to generate the dump file
        if not tools.generate_objdump_from_files([ELF_PATH], DUMP_PATH, TOOLS_PATH, verbose=DEBUG):
            return
        
        # Process the dump file to count functions with stars
        function_pointers_dict = count_functions_with_func_ptr()
        
        # Determine if the test passed or failed
        global TEST
        
        num_functions_with_func_ptr = len(function_pointers_dict)
        TEST = (num_functions_with_func_ptr == len(ALLOWED_FUNCS) and
                all(key in ALLOWED_FUNCS and function_pointers_dict[key] == ALLOWED_FUNCS[key] for key in function_pointers_dict.keys()))

        if not TEST or DEBUG:
            print("---------------------------------------")
            log.debug(f"Function pointers expected: {ALLOWED_FUNCS}")
            print("---------------------------------------")
            log.debug(f"Function pointers found:    {function_pointers_dict}")
            print("---------------------------------------\n")

    except Exception as e:
        log.error(f"Error running test: {e}")
    finally:
        # Clean up the dump file (if it exists and the flag is set)
        if os.path.exists(DUMP_PATH) and DELETE_DUMP:
            try:
                if DEBUG:
                    log.info(f"Deleting dump file: {DUMP_PATH}")
                os.remove(DUMP_PATH)
            except OSError as e:
                log.exception(f"Error deleting dump file: {e}")

# endregion


# region Main

def argparser():
    parser = argparse.ArgumentParser()
    parser.add_argument("elf_path", help="path to the elf file to be analyzed")
    parser.add_argument("-dp", "--dump_path", help="path to the dump file to be generated and analyzed",
                        default=DUMP_DEFAULT)
    parser.add_argument("-dd", "--delete-dump", action="store_true",
                        help="delete the dump file after the test completes")
    parser.add_argument("--debug", action="store_true", help="enable debug output")

    args = None
    try:
        args = parser.parse_args()
    except Exception as e:
        log.error(e)

    global ELF_PATH
    global DUMP_PATH
    global DELETE_DUMP
    global DEBUG

    if args.elf_path and os.path.exists(args.elf_path):
        ELF_PATH = args.elf_path
    else:
        log.error("elf path is missing!")

    if args.dump_path:
        DUMP_PATH = args.dump_path
    
    if args.delete_dump:
        DELETE_DUMP = args.delete_dump

    if args.debug:
        DEBUG = args.debug


def main():
    print("=======================================\n")
    log.info("Function Pointer Checker for ESE")
    print("\n=======================================\n\n")

    argparser()

    run_test()

    if not TEST:
        SendErrorEmail('ESE', 'Function Pointer Checker')


if __name__ == "__main__":
    log.init_logger(LOG_PATH)
    main()
    log.raise_exit_code(TEST)

# endregion
