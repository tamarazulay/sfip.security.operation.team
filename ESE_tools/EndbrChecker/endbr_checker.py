"""
endbr32 Checker for ESE
This tool designed to verify the final binary do not use any
endbr32 (with exceptions).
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
LOG_PATH = os.path.join(os.path.dirname(__file__), '..', 'LOGS', 'endbr32_checker.log')
TOOLS_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "TOOLS"))

DELETE_DUMP = False
DEBUG = False
TEST = True

# The list of all the functions which allowed to have endbr32
endbr32_whitelist = ["_next_instr", "_start", "__load_cs", "_init"]
endbr32_whitelist_starts_with = ["__isr_"]

# Define a regular expression pattern to match function names
function_pattern = r'^\w+ <(.*)>:$'

# endregion


# region Tests

def get_functions_with_endbr32():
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

    if DEBUG:
        log.debug("Processing dump file...")

    # Get index of all lines containing 'endbr32'
    lines = dump_contents.split('\n')
    endbr32_lines = [i for i, line in enumerate(lines) if 'endbr32' in line]

    functions = []
    # Get the function names every line is in
    for endbr_line_num in endbr32_lines:
        for i in range(endbr_line_num, -1, -1):
            match = re.match(function_pattern, lines[i])
            if match:
                functions.append(match.group(1))
                break

    if DEBUG:
        print("---------------------------------------")
        log.debug(f"functions with endbr32 found:")
        [log.debug(f'\t{item}') for item in functions]
        print("---------------------------------------\n")

    return functions


def run_test():
    try:
        # Run objdump to generate the dump file
        if not tools.generate_objdump_from_files([ELF_PATH], DUMP_PATH, TOOLS_PATH, verbose=DEBUG):
            return

        # Process the dump file to count functions with endbr32
        functions_with_endbr32 = get_functions_with_endbr32()

        # Determine if the test passed or failed
        global TEST

        funcs = []
        for func in functions_with_endbr32:
            if all(whitelist_item != func for whitelist_item in endbr32_whitelist) and \
                    all(not func.startswith(whitelist_item) for whitelist_item in endbr32_whitelist_starts_with):
                TEST = False
                funcs.append(func)

        if not TEST:
            print("\n---------------------------------------")
            log.exception(f"Found this un-allowed functions with endbr32:")
            [log.exception(f'\t{item}') for item in funcs]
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
    parser.add_argument("elf_path", help="Path to the .elf file to be analyzed")
    parser.add_argument("-dp", "--dump_path", help="Path to the dump file to be generated and analyzed",
                        default=DUMP_DEFAULT)
    parser.add_argument("-dd", "--delete-dump", action="store_true",
                        help="Delete the dump file after the test completes")
    parser.add_argument("--debug", action="store_true", help="Enable debug output")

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
    log.info("ENDBR32 Checker for ESE")
    print("\n=======================================\n\n")

    argparser()

    run_test()

    if not TEST:
        SendErrorEmail('ESE', 'Endbr32 Checker')


if __name__ == "__main__":
    log.init_logger(LOG_PATH)
    main()
    log.raise_exit_code(TEST)

# endregion
