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
This checker generates an analysis result on the canary scrubbing status of elf file
"""

import re
import os
from sec_check.include.tools import ObjdumpWrapper, get_reg_value


re_newline =        re.compile(r'\n')
re_stack_chk_fail = re.compile(r'\w+:.*call\s+(\w+)\s+<__stack_chk_fail>')
re_instruction =    re.compile(r'\w+:[ \ta-fA-F0-9]*\t(\w+)[ \t]+([^,]*)(,(.*))?\s*')

WHITELIST = ['__stack_chk_fail_local']
CANARY_SCRUBBING_PERCENTAGE = 0.5
DEBUG = False


def check_canary_scrubbing(chk_fail_uses):
    """
    Check that in every function that has canary prolog, there is an appropriate
    canary epilog including canary scrubbing.
    """
    num_of_functions_with_canary_scrubbing = 0
    
    for function_name, function_content in chk_fail_uses.items():
        function_lines = function_content.splitlines()

        for match in re.finditer(re_stack_chk_fail, function_content):
            # Find the line number of the pattern that found
            match_start_line = len(re_newline.findall(function_content, 0, match.start(1)))
            break
        else:
            continue
        
        # Verify there is a 'je' instruction before 'stack_chk_fail' call
        jmp_line = function_lines[match_start_line-1]
        match = re_instruction.search(jmp_line)
        if match and match[1] != 'je':
            if DEBUG:
                print(f'Function name: {function_name}')
                print('-' * 40)
                print(f"Jump instruction: '{match[1]}'")
                print("*** Should be 'je' ***")
            continue

        for line_index in range(match_start_line-2, -1, -1):
            line = function_lines[line_index]
            match = re_instruction.search(line)

            if not match:
                continue

            # Skip non affecting instructions
            instruction = match[1]
            if instruction in ['mov', 'movl', 'pop']:
                continue

            # Verify canary is scrubbed
            if instruction in ['cmp', 'test']:
                if DEBUG:
                    print(f'Function name: {function_name}')
                    print(f"Found instruction that changes the flags: '{instruction}'")
                    print("*** Should be 'xor' ***")
                break

            if instruction == 'xor':
                left_operand = match[2]
                right_operand = match[4]

                try:
                    left_operand_value = get_reg_value(left_operand,
                                                        function_lines,
                                                        line_index - 1,
                                                        debug=DEBUG)
                    right_operand_value = get_reg_value(right_operand,
                                                        function_lines,
                                                        line_index - 1,
                                                        debug=DEBUG)
                except Exception:
                    break

                if left_operand_value != right_operand_value:
                    if DEBUG:
                        print('-' * 40)
                        print(f'Function: {function_name}')
                        print(function_lines[line_index])
                        print(f'left operand: {left_operand} = {left_operand_value}')
                        print(f'right operand: {right_operand} = {right_operand_value}')
                else:
                    # Count this function as canary scrubbing
                    num_of_functions_with_canary_scrubbing += 1

                break

    return num_of_functions_with_canary_scrubbing


def runner(elf_path, ignore_list):
    """Run the test"""
    modules_failed = []
    
    for elf_file in os.listdir(elf_path):
        if elf_file.endswith('.elf'):
            if elf_file.upper() in ignore_list:
                print(f'[-] Ignoring {elf_file}')
                continue
            try:
                dump = ObjdumpWrapper(os.path.join(elf_path, elf_file))
            except Exception as dump_error:
                print(f'Error while trying to dump {elf_file}\n{dump_error}')
                continue
            
            print(f'[-] Now analyzing {elf_file}')
            is_test_passed = False
            
            chk_fail_uses = dump.get_functions_by_content('__stack_chk_fail')

            for func in WHITELIST:
                chk_fail_uses.pop(func, None)

            num_of_functions_using_canary = len(chk_fail_uses)

            num_of_functions_with_canary_scrubbing = check_canary_scrubbing(chk_fail_uses)

            success_rate = 0

            if num_of_functions_using_canary == 0:
                success_rate = 1
                is_test_passed = True

            if num_of_functions_using_canary != 0:
                success_rate = num_of_functions_with_canary_scrubbing / num_of_functions_using_canary
                if success_rate > CANARY_SCRUBBING_PERCENTAGE:
                    is_test_passed = True

            if not is_test_passed:
                print(f'Functions using canary:         {num_of_functions_using_canary}')
                print(f'Function with canary scrubbing: {num_of_functions_with_canary_scrubbing}')
                print(f'{elf_file} failed!\n')
                modules_failed.append(elf_file)

    if modules_failed:
        print(f'Modules failed: {modules_failed}')
    
    return not modules_failed
