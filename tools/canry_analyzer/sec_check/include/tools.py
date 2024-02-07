#!/usr/bin/env python
# INTEL CONFIDENTIAL
#
# Copyright (C) 2023 Intel Corporation
#
# This software and the related documents are Intel copyrighted materials,
# and your use of them is governed by the express license under which
# they were provided to you ("License").
# Unless the License provides otherwise, you may not use, modify, copy,
# publish, distribute, disclose or transmit this software or the related
# documents without Intel's prior written permission.
#
# This software and the related documents are provided as is,
# with no express or implied warranties,
# other than those that are expressly stated in the License.

"""
Some help functions for security tests
"""

import re
import logging
import argparse
import subprocess
from dataclasses import dataclass
from pathlib import Path

PATH_ROOT = Path(__file__).resolve().parent.parent
DUMP_DEFAULT = PATH_ROOT / "dump"
LOG_PATH = PATH_ROOT / 'logs'


@dataclass
class GlobalParameters:
    """
    Contains all global variables
    """
    elf_path = None
    dump_path = DUMP_DEFAULT
    dump_file = None

    delete_dump = False
    debug = False
    test_passed = False


class ObjdumpWrapper():
    """Manages the work with objdump"""
    def __init__(self, elf_path, dump_folder=DUMP_DEFAULT) -> None:
        self.elf_path = elf_path
        self.dump_folder = dump_folder

        self.dump_path = self.generate_objdump_from_files()
        self.functions = self.split_to_functions()

    def generate_objdump_from_files(self, verbose=False):
        """ Run objdump and generate a dump file for each ELF file on the folder
        files generate will have the same values as the original with but with the concatenation
        of ".dump" at the end of the file

        Arguments: [1] Elf file path to dump
                [2] The path to save the dump file

        Return: The path to the dump file
        """
        elf_path = Path(self.elf_path)
        path_to_dump = Path(self.dump_folder)

        if verbose:
            print("=======================================")
            print("| Generating objdump of file")
            print("---------------------------------------")

        # verify this is elf file
        if elf_path.suffix != ".elf":
            raise ValueError("This is not .elf file!")

        # checking that the file exists:
        if not elf_path.exists():
            raise FileNotFoundError(f"{elf_path} does not exist!")

        if verbose:
            print(f"| [*] File: {elf_path}")

        # creating path to save objdump files if not exist
        if not path_to_dump.exists():
            path_to_dump.mkdir(parents=True, exist_ok=True)
            if verbose:
                print("| [*] Creating path: ", path_to_dump)

        if verbose:
            print("| [-] Preparing to objdump ELF files into folder")
            print("| [-] Files dump will be save in: ", path_to_dump)
            print("| [*] Starting the objdump...")

        # create objdump command
        out_file = path_to_dump / f"{elf_path.name}.asm"
        objdump_command = f"objdump -d {elf_path} > {out_file}"
        if verbose:
            print(f"| [-] Creating objdump of file: {elf_path}")
            print(f"| [-] As: {elf_path}.asm")

        result = subprocess.run(objdump_command, shell=True, check=True)

        if result.returncode != 0:
            print("---------------------------------------")
            print(f"Command: {objdump_command}")
            print("=======================================")
            raise SystemError(f"Something failed with return code {result.returncode}"
                              " on the current command!")

        if verbose:
            print("| [*] All files were dumped successfully !!!")
            print("=======================================\n")

        return out_file

    def delete_dump(self):
        """remove dump files"""
        dump_folder_path = Path(self.dump_folder)

        if not dump_folder_path.exists():
            return

        try:
            for file in dump_folder_path.iterdir():
                if file.is_file():
                    file.unlink()
            dump_folder_path.rmdir()

        except FileNotFoundError:
            print(f"Error: Some files in '{self.dump_folder}' were not found.")
        except IsADirectoryError:
            print(f"Error: '{self.dump_folder}' is not empty. Remove its contents manually.")
        except OSError as os_error:
            print(f"Error: An OS-related error occurred: {os_error}")

    def split_to_functions(self):
        """
        Returns a dictionary of all functions in the dump file
        Example: {function_name: function lines}
        """
        re_function_pattern = re.compile(r'^\w+ <(.*)>:')

        with open(self.dump_path, "r", encoding="utf-8") as file:
            dump_contents = file.read()

        functions = {}
        for f in dump_contents.split('\n\n'):
            match = re.match(re_function_pattern, f)
            if match:
                name = match.group(1)
                functions[name] = f

        return functions

    def get_all_functions(self):
        """Return all functions"""
        return self.functions

    def get_function_by_name(self, func_name):
        """Return the wanted function or None if not exist"""
        return self.functions.get(func_name, None)

    def get_functions_by_content(self, content):
        """Return dictionary with functions containing 'content'"""
        return {name: func for name, func in self.functions.items() if content in func}


def init_logger(checker_name, global_vars=None):
    """Initialize logger"""
    # In case this logger already initialized
    exist_logger = logging.getLogger(checker_name)
    if exist_logger and exist_logger.handlers:
        return exist_logger

    log_file = Path(LOG_PATH) / f'{checker_name}.log'

    dir_path = log_file.parent
    dir_path.mkdir(parents=True, exist_ok=True)

    # Create the logger
    logger = logging.getLogger(checker_name)
    logger.setLevel(logging.DEBUG)

    # Create a FileHandler to save logs to a file with a different format
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)  # Set the file handler level

    # Define format for file handler
    file_format = logging.Formatter('[%(name)s] %(levelname)s - %(message)s')
    file_handler.setFormatter(file_format)  # Set the format for the file handler
    logger.addHandler(file_handler)

    root_script = 'security_master_script'
    if root_script != checker_name:
        root_logger = logging.getLogger(root_script)
        if root_logger and root_logger.handlers:
            # Add the root logger as a handler to the second logger
            logger.addHandler(root_logger)

    else:
        # Create a StreamHandler to print logs to the console with a different format
        console_handler = logging.StreamHandler()
        level = logging.DEBUG if global_vars and global_vars.debug else logging.INFO
        console_handler.setLevel(level)             # Set the console handler level
        console_handler.setFormatter(file_format)   # Set the format for the console handler

        logger.addHandler(console_handler)

    return logger


def arg_parser():
    """
    Argument Parser
    """
    parser = argparse.ArgumentParser()

    parser.add_argument("elf_path", help="Path to the elf file to be analyzed")
    parser.add_argument("-dp", "--dump_path", help="Path to the dump file to be \
                        generated and analyzed", default=DUMP_DEFAULT)
    parser.add_argument("-dd", "--delete-dump", action="store_true",
                        help="Delete the dump file after the test completes")
    parser.add_argument("--debug", action="store_true", help="Enable debug output")

    args = parser.parse_args()

    if not Path(args.elf_path).exists():
        raise FileExistsError("The specified elf path does not exist!")

    global_vars = GlobalParameters()
    global_vars.__dict__.update(args.__dict__)

    return global_vars


def regex_mov_val_or_reg2_to_reg(reg):
    """
    This method returns a regex that will match 2 cases:
        1. mov <value>, reg
        2. mov other_reg, reg
    :param reg: The right operand to search for
    :return: The regex
    """

    # add escape characters to include in the regex special characters
    add_escape = reg.find('(')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    add_escape = reg.find(')')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    return re.compile(rf".+movl?\s+(.+)\s*,\s*{reg}$")


def regex_add_val_or_reg2_to_reg(reg):
    """
    This method returns a regex that will match 2 cases:
        1. add <value>, reg
        2. add other_reg, reg
    :param reg: The right operand to search for
    :return: The regex
    """

    # add escape characters to include in the regex special characters
    add_escape = reg.find('(')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    add_escape = reg.find(')')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    return re.compile(rf".+add\s+(.+)\s*,\s*{reg}$")


def regex_xor_reg(reg):
    """
        This method returns a regex that will match 3 cases:
            1. xor <value>, reg
            2. xor other_reg, reg
            3. xor reg, reg
        :param reg: The right operand to search for
        :return: The regex
    """
    return re.compile(rf".+xor\s+(.+)\s*,\s*{reg}$")


def regex_lea_address_to_reg(reg):
    """
    This method returns a regex that will match 1 case:
        - lea <address>, reg
    :param reg: The right operand to search for
    :return: The regex
    """

    # add escape characters to include in the regex special characters
    add_escape = reg.find('(')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    add_escape = reg.find(')')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    return re.compile(rf".+lea\s+(.+)\s*,\s*{reg}$")


def get_reg_value(reg, entry_function_lines_list, line_number, debug=False):
    """
    This function gets a register, searches for its value and returns it
    :param reg: The reg to search his value
    :param entry_function_lines_list: The function to search
    :param line_number: The current line in function
    :return: The value of reg
    """
    regex_mov = regex_mov_val_or_reg2_to_reg(reg)
    regex_xor = regex_xor_reg(reg)
    regex_lea = regex_lea_address_to_reg(reg)
    regex_add = regex_add_val_or_reg2_to_reg(reg)

    if debug:
        print('--------------')
        print(f"Searching {reg}'s value")

    # Search the register value in the lines before current line
    for line_back in range(line_number, 0, -1):
        mov_instruction = regex_mov.findall(entry_function_lines_list[line_back])

        if mov_instruction:
            left_operand = mov_instruction[0]

            if left_operand.startswith('(') and left_operand.endswith(')'):
                left_operand = left_operand[1:-1]

            if debug:
                print('Found relevant mov instruction')
                temp = entry_function_lines_list[line_back].strip().split()[-2:]
                print(f"Line:\t{' '.join(temp)}")
                print(f'Left operand: {left_operand}\n')

            # In case: mov <value>, reg -> return <value>
            if left_operand.startswith('$'):
                return int(left_operand[1:], 16)

            if left_operand.startswith('0x'):
                return int(left_operand, 16)

            if left_operand.startswith(r'%gs:'):
                return left_operand
            
            # In case: mov other_reg, reg -> return other_reg's value recursively
            return get_reg_value(left_operand, entry_function_lines_list, line_back, debug)

        xor_instruction = regex_xor.findall(entry_function_lines_list[line_back])

        if xor_instruction:
            left_operand = xor_instruction[0]

            if left_operand.startswith('(') and left_operand.endswith(')'):
                left_operand = left_operand[1:-1]

            if debug:
                print('Found relevant xor instruction')
                temp = entry_function_lines_list[line_back].strip().split()[-2:]
                print(f"Line:\t{' '.join(temp)}")
                print(f'Left operand: {left_operand} -> 0\n')

            # In case: xor reg, reg -> return 0
            if left_operand == reg:
                return 0

            # In case: xor <value>, reg -> return (<value> ^ reg's value)
            if left_operand.startswith('$'):
                return int(left_operand[1:], 16) \
                    ^ get_reg_value(reg, entry_function_lines_list, line_back - 1, debug)

            if left_operand.startswith('0x'):
                return int(left_operand, 16) \
                    ^ get_reg_value(reg, entry_function_lines_list, line_back - 1, debug)

            if left_operand.startswith(r'%gs:'):
                return left_operand

            # In case: xor other_reg, reg -> return (other_reg's value) ^ (reg's value)
            left_op_value = get_reg_value(left_operand, entry_function_lines_list, line_back - 1, debug)
            right_op_value = get_reg_value(reg, entry_function_lines_list, line_back - 1, debug)

            return left_op_value ^ right_op_value
    
        lea_instruction = regex_lea.findall(entry_function_lines_list[line_back])
        
        if lea_instruction:
            left_operand = lea_instruction[0]

            if left_operand.startswith('(') and left_operand.endswith(')'):
                left_operand = left_operand[1:-1]
            
            if debug:
                print('Found relevant lea instruction')
                temp = entry_function_lines_list[line_back].strip().split()[-2:]
                print(f"Line:\t{' '.join(temp)}")
                print(f'Left operand: {left_operand}\n')

            regex_get_reg_with_offset = re.compile(r'(-?0x\w*)\((%\w{3})\)')
            
            reg_with_offset = regex_get_reg_with_offset.findall(left_operand)
            if reg_with_offset:
                offset = reg_with_offset[0][0]
                register = reg_with_offset[0][1]
                
                return int(offset, 16) + get_reg_value(register, entry_function_lines_list, line_back-1, debug)
            
            return left_operand

        add_instruction = regex_add.findall(entry_function_lines_list[line_back])

        if add_instruction:
            left_operand = add_instruction[0]

            if left_operand.startswith('(') and left_operand.endswith(')'):
                left_operand = left_operand[1:-1]

            if debug:
                print('Found relevant add instruction')
                temp = entry_function_lines_list[line_back].strip().split()[-2:]
                print(f"Line:\t{' '.join(temp)}")
                print(f'Left operand: {left_operand}\n')

            # In case: add <value>, reg -> return <value>
            if left_operand.startswith('$'):
                return int(left_operand[1:], 16)

            if left_operand.startswith('0x'):
                return int(left_operand, 16)
            
            # In case: add other_reg, reg -> return other_reg's value recursively
            return get_reg_value(left_operand, entry_function_lines_list, line_back, debug)

    # An exception in case there is no prior assigning to reg
    raise AssertionError("We should never reach here - \
                         exception just in case of some weird bug - ID:1")
