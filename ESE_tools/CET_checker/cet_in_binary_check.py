"""
* CET checker is a tool designed to if CET is enabled on the final binary.
    > This is done by checking for:
        > CR4.CET = 1 (Bit 23 on CR4) <-- This will enabled the CET
        > Check that SHSTK and ENDBR prediction is enabled in Ring0, by checking Bit 0 & Bit 3 in value being
            |- writing to MSR IA32_S_CET (0x6A2) <-- This will enabled SHSTK (Bit 0 - SH_STK_EN , Bit 2 ENDBR_EN)
        > Check that SHSTK and ENDBR prediction is enabled in Ring3, the same as the above, but the value
            |- is writen to MSR IA32_U_CET (0x6A0)

Author: Yossef Itzchak Kuszer
Updated to be compatible with ESE by Idan Mashriki
"""


# region Imports

import argparse
import re
import os
import sys
import time
from dataclasses import dataclass

import_path = os.path.join(os.path.dirname(__file__), '..')
sys.path.append(import_path)

from INCLUDE import tools
from INCLUDE import logger as log
from INCLUDE.send_email import SendErrorEmail

# endregion


# region Globals

# Tester related things
TEST = True

LOG_PATH = os.path.join(os.path.dirname(__file__), '..', 'LOGS', 'cet_checker.log')
PATH_TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), "TOOLS"))
PATH_DUMP = os.path.abspath(os.path.join(os.path.dirname(__file__), "DUMP"))
PATH_REPORT = os.path.abspath(os.path.join(os.path.dirname(__file__), "REPORTS"))

PATH_TO_EFW_ELF = ""
PATH_TO_EFW_ASM = ""

# global flags
DEBUG = False
INPUT_TYPE_IS_ELF = True  # what means we need to do an objdump of the files first, else is ASM

# Code pattern related things

ENTRY_FUNCTION_NAME = "init_sub_systems"     # In ESE

# CET Related things
CR4_CET_MASK = 0x800000  # Bit 23

MSR_IA32_U_CET = 0x6A0
MSR_IA32_S_CET = 0x6A2
MSR_IA32_PL3_CET = 0x6A7
MSR_IA32_PL0_CET = 0x6A4

MSR_SHSTK_ENDBR_ENABLED_MASK = 0x5  # Bit 0 and Bit 2


# region Regex

regex_function_definition = re.compile(r"<(.+)>:")

regex_cr4_being_set = re.compile(r".+mov\s+%cr4,%eax\s*\n"
                                 r".+or\s+\$(0x[0-9a-fA-F]+),%eax\s*\n"
                                 r".+mov\s+%eax,%cr4\s*\n")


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

    return re.compile(rf".+mov\s+(.+)\s*,\s*{reg}")


def regex_xor_reg(reg):
    """
        This method returns a regex that will match 3 cases:
            1. xor <value>, reg
            2. xor other_reg, reg
            3. xor reg, reg
        :param reg: The right operand to search for
        :return: The regex
    """
    return re.compile(rf".+xor\s+(.+)\s*,\s*{reg}")

# endregion

# endregion


# region Classes

@dataclass
class wrmsr_data:
    """
    https://www.felixcloutier.com/x86/wrmsr
    Write the value in EDX:EAX to MSR specified by ECX.
    """
    edx_value_high: int = 0
    eax_value_low: int = 0
    ecx_msr_2_write_2: int = 0


@dataclass
class CETEnabledCtx:
    """
    Save what is being enabled by the process
    CR4.CET             <- If set to 1 enabled CET (not enough to check, need to configure for each process)
    IA32_U_CET          <- If value has bit 0 and 2 on, it will enable the CET for ring 3 (VALUE AND 5)
    IA32_S_CET          <- If value has bit 0 and 2 on, it will enable the CET for ring 0 (VALUE AND 5)

    """
    CR4_CET: bool = False
    CET_ENABLED_RING_3: bool = False
    CET_ENABLED_RING_0: bool = False

# endregion


# region Tests

def check_cet_ctx_result(cet_enabled_ctx):
    """ Return true if all the values in the CTX are true"""
    return cet_enabled_ctx.CR4_CET and cet_enabled_ctx.CET_ENABLED_RING_3 and cet_enabled_ctx.CET_ENABLED_RING_0


def get_reg_value(reg, entry_function_lines_list, line_number):
    """
    This function gets a register, searches for its value and returns it
    :param reg: The reg to search his value
    :param entry_function_lines_list: The function to search
    :param line_number: The current line in function
    :return: The value of reg
    """
    regex_mov = regex_mov_val_or_reg2_to_reg(reg)
    regex_xor = regex_xor_reg(reg)

    # Search the register value in the lines before current line
    for line_back in range(line_number, 0, -1):
        mov_instruction = regex_mov.findall(entry_function_lines_list[line_back])

        if mov_instruction:
            left_operand = mov_instruction[0]

            if DEBUG:
                log.debug(f"Searching {reg}'s value")
                log.debug(f"Line:\t{' '.join(entry_function_lines_list[line_back].strip().split()[-2:])}")
                log.debug(f'Left operand: {left_operand}\n')

            # In case: mov <value>, reg -> return <value>
            if left_operand.startswith('$'):
                return int(left_operand[1:], 16)

            # In case: mov other_reg, reg -> return other_reg's value recursively
            return get_reg_value(left_operand, entry_function_lines_list, line_back)

        xor_instruction = regex_xor.findall(entry_function_lines_list[line_back])

        if xor_instruction:
            left_operand = xor_instruction[0]

            if DEBUG:
                log.debug(f"Searching {reg}'s value")
                log.debug(f"Line:\t{' '.join(entry_function_lines_list[line_back].strip().split()[-2:])}")
                log.debug(f'Left operand: {left_operand} -> 0\n')

            # In case: xor reg, reg -> return 0
            if left_operand == reg:
                return 0

            # In case: xor <value>, reg -> return (<value> ^ reg's value)
            if left_operand.startswith('$'):
                return int(left_operand[1:], 16) ^ get_reg_value(reg, entry_function_lines_list, line_back - 1)

            # In case: xor other_reg, reg -> return (other_reg's value) ^ (reg's value)
            left_op_value = get_reg_value(left_operand, entry_function_lines_list, line_back - 1)
            right_op_value = get_reg_value(reg, entry_function_lines_list, line_back - 1)

            return left_op_value ^ right_op_value

    # An exception in case there is no prior assigning to reg
    raise Exception("We should never reach here - exception just in case of some weird bug - ID:1")


def cet_check(elf_path):
    """ Checks that module has CET enabled by checking:
    That SHSTK and ENDBR prediction was enabled for both CPL0 and CPL3

    Check that those operations occur as the first thing in the module (in entry function)

    wrmsr     MSR_IA32_U_CET     MSR_SHSTK_ENDBR_ENABLED_MASK
    wrmsr     MSR_IA32_S_CET     MSR_SHSTK_ENDBR_ENABLED_MASK
    CR4.CET = 1

    What translates to:

    ===================================
    wrmsr     MSR_IA32_U_CET/MSR_IA32_U_CET     MSR_SHSTK_ENDBR_ENABLED_MASK
    -----------------------------------
    ::gASM x86 - order not important

    xor edx, edx
    mov MSR_SHSTK_ENDBR_ENABLED_MASK, $ecx
    mov MSR_IA32_U_CET/MSR_IA32_S_CET, $eax
    wrmsr

    ===================================
    CR4.CET = 1
    -----------------------------------
    ::gASM x86

    mov CR4 eax
    or eax CR4_CET_MASK
    mov eax CR$
    ===================================

    Arguments:
        elf_path: Path to asm file

    Return:
        The function will return a CETEnabledCtx class containing the result of what is enabled
        in the

    """

    print("---------------------------------------")

    if DEBUG:
        log.debug("Starting test to check CET is on code for file:")
        log.debug(f"Path: {elf_path}")
        log.debug("Checking for:")
        log.debug("\tCR4.CET = 1")
        log.debug("\twrmsr  MSR_IA32_U_CET,  MSR_SHSTK_ENDBR_ENABLED_MASK")
        log.debug("\twrmsr  MSR_IA32_S_CET,  MSR_SHSTK_ENDBR_ENABLED_MASK\n")
        print("---------------------------------------")

    cet_ctx = CETEnabledCtx()

    scanning_entry_function_flag = False  # flag to check if we are scanning the entry function
    with open(elf_path) as asm_lines_file:
        entry_function_lines = ""

        asm_lines = asm_lines_file.readlines()

        if DEBUG:
            log.debug("Extracting entry function from whole disassemble")

        # region EXTRACT ENTRY FUNCTION FROM WHOLE OBJDUMP

        for index, line in enumerate(asm_lines):

            function_name = regex_function_definition.findall(line)

            # If we exit the entry function, we should stop, the CET enablement should be in entry function
            if scanning_entry_function_flag and function_name:
                break

            # We are entering entry function
            if len(function_name) > 0 and function_name[0] == ENTRY_FUNCTION_NAME:
                scanning_entry_function_flag = True

            # Get the entry function lines only
            if scanning_entry_function_flag:
                entry_function_lines += line

        # endregion

        # region CHECKING CR4.CET
        if DEBUG:
            log.debug("Searching for enablement of CR4.CET = 1 (Bit 24)")

        cr4_being_set = regex_cr4_being_set.findall(entry_function_lines)

        # In case do not found CET is not enabled or
        if not cr4_being_set:
            cet_ctx.CR4_CET = False
        elif int(cr4_being_set[0], 16) & CR4_CET_MASK:
            cet_ctx.CR4_CET = True
            if DEBUG:
                log.debug("CR4.CET Enabled")
                log.debug("CR4.CET = 1\n")
        else:
            cet_ctx.CR4_CET = False
            if DEBUG:
                log.debug("CR4.CET Disabled")
                log.debug("CR4.CET = 0\n")

        if DEBUG:
            print("---------------------------------------")

        # endregion

        # region CHECKING THAT MSR_IA32_S_CET ANG MSR_IA32_S_CET HAS SHSTK AND ENDBR PREDICTION ENABLED

        # define wrmsr data
        wrmsr_ia32_r3 = wrmsr_data  # MSR_IA32_U_CET
        wrmsr_ia32_r0 = wrmsr_data  # MSR_IA32_S_CET
        wrmsr_temp = wrmsr_data  # temp MSR Data
        entry_function_lines_list = entry_function_lines.splitlines()

        for line_number, entry_function_line in enumerate(entry_function_lines_list):

            # If we found an WRMSR, check the value and address being set
            if "wrmsr" in entry_function_line:
                if DEBUG:
                    log.debug("wrmsr found\n")

                wrmsr_temp.edx_value_high = get_reg_value('%edx', entry_function_lines_list, line_number)
                wrmsr_temp.eax_value_low = get_reg_value('%eax', entry_function_lines_list, line_number)
                wrmsr_temp.ecx_msr_2_write_2 = get_reg_value('%ecx', entry_function_lines_list, line_number)

                # update and check for MSR_IA32_U_CET (0x6A0)
                if wrmsr_temp.ecx_msr_2_write_2 == MSR_IA32_U_CET:
                    wrmsr_ia32_r3.ecx_msr_2_write_2 = wrmsr_temp.ecx_msr_2_write_2
                    wrmsr_ia32_r3.eax_value_low = wrmsr_temp.eax_value_low
                    wrmsr_ia32_r3.edx_value_high = wrmsr_temp.edx_value_high
                    cet_ctx.CET_ENABLED_RING_3 = bool(
                        MSR_SHSTK_ENDBR_ENABLED_MASK == wrmsr_temp.eax_value_low & MSR_SHSTK_ENDBR_ENABLED_MASK
                        and wrmsr_temp.edx_value_high == 0)

                # update and check for MSR_IA32_U_CET (0x6A2)
                if wrmsr_temp.ecx_msr_2_write_2 == MSR_IA32_S_CET:
                    wrmsr_ia32_r0.ecx_msr_2_write_2 = wrmsr_temp.ecx_msr_2_write_2
                    wrmsr_ia32_r0.eax_value_low = wrmsr_temp.eax_value_low
                    wrmsr_ia32_r0.edx_value_high = wrmsr_temp.edx_value_high
                    cet_ctx.CET_ENABLED_RING_0 = bool(
                        MSR_SHSTK_ENDBR_ENABLED_MASK == wrmsr_temp.eax_value_low & MSR_SHSTK_ENDBR_ENABLED_MASK
                        and wrmsr_temp.edx_value_high == 0)

                if DEBUG:
                    log.debug("wrmsr data:")
                    log.debug(f"\tMSR:   {hex(wrmsr_temp.ecx_msr_2_write_2)}")
                    log.debug(f"\tValue: {hex(wrmsr_temp.eax_value_low)}\n")
                    print("---------------------------------------")

                # clear wrmsr_temp for next loop
                wrmsr_temp.eax_value_low = 0
                wrmsr_temp.ecx_msr_2_write_2 = 0
                wrmsr_temp.edx_value_high = 0

        # endregion

        # print result
        log.info("EFW Result:")
        log.info(f"\tCR4.CET enabled:    {cet_ctx.CR4_CET}")
        log.info(f"\tMSR_IA32_S enabled: {cet_ctx.CET_ENABLED_RING_0}")
        log.info(f"\tMSR_IA32_U enabled: {cet_ctx.CET_ENABLED_RING_3}")
        print("=======================================\n")

    return cet_ctx

# endregion


# region Main

def arg_parser():
    global DEBUG
    global INPUT_TYPE_IS_ELF
    global PATH_REPORT

    global PATH_TO_EFW_ELF
    global PATH_TO_EFW_ASM

    parser = argparse.ArgumentParser(
        description="CET checker is a tool designed to if CET is enabled on the final binary.\n"
                    ">This is done by checking for:\n"
                    "1) CR4.CET = 1 (Bit 23 on CR4) <--[ This will enabled the CET ]\n"
                    "2) Check that SHSTK and ENDBR prediction is enabled in Ring0, by checking Bit 0 & Bit 3 in value "
                    "being writing to MSR IA32_S_CET (0x6A2) <-- [ This will enabled SHSTK (Bit 0 - SH_STK_EN , "
                    "Bit 2 ENDBR_EN) ]\n "
                    "3) Check that SHSTK and ENDBR prediction is enabled in Ring3, the same as the above, "
                    "but the value is writen to MSR IA32_U_CET (0x6A0)\n")

    # path to elf file
    parser.add_argument('elf_path', type=str,
                        help="Path to EFW ELF (or ASM file, need --asm-input flag)\n",
                        )

    # if user is giving ASM or ELF (And we will need to do objdump of files
    parser.add_argument('-asm', '--asm-input', action='store_false',
                        help="If set, the input files would be treated as ASM already generated by objdump, and the"
                             "and the program would not try to disassemble the ELF\n",
                        default="ELF")

    parser.add_argument('-dp', '--dump-path', type=str,
                        help="Path to folder that will/are stored all objdump files, this will only be considered if"
                             "the input type is ELF, else it will be ignored\n",
                        default=PATH_DUMP)

    parser.add_argument('-d', '--debug', action='store_true',
                        help="Debug mode - print every action\n")

    parser.add_argument('-rp', '--report_path', type=str, help="Path to create the report", default=PATH_REPORT)

    try:
        args = parser.parse_args()
        DEBUG = args.debug
        INPUT_TYPE_IS_ELF = args.asm_input
        PATH_REPORT = args.report_path
        if args.elf_path:
            if INPUT_TYPE_IS_ELF:
                PATH_TO_EFW_ELF = os.path.abspath(args.elf_path)
            else:
                PATH_TO_EFW_ASM = os.path.abspath(args.elf_path)
        else:
            log.error("elf path is missing!")

        return True

    except Exception as e:
        log.error(e)


def runner():
    global PATH_TO_EFW_ASM
    global TEST

    if DEBUG:
        print("---------------------------------------")
        log.debug(f"Input type: {'ELF' if INPUT_TYPE_IS_ELF else 'ASM'}")
        log.debug(f"Path to EFW: {PATH_TO_EFW_ELF if INPUT_TYPE_IS_ELF else PATH_TO_EFW_ASM}")

    if INPUT_TYPE_IS_ELF:
        if tools.generate_objdump_from_files([PATH_TO_EFW_ELF], PATH_DUMP, PATH_TOOLS, DEBUG):
            PATH_TO_EFW_ASM = os.path.join(PATH_DUMP, os.path.basename(PATH_TO_EFW_ELF) + ".asm")
        else:
            TEST = False
            return

    print("\n=======================================")
    log.info("Starting EFW test")

    efw_cet_ctx_result = cet_check(PATH_TO_EFW_ASM)
    TEST = check_cet_ctx_result(efw_cet_ctx_result)


def main():
    print("=======================================\n")
    log.info("\tCET Checker for ESE")
    print("\n=======================================\n\n")

    arg_parser()

    runner()

    if not TEST:
        SendErrorEmail('ESE', 'CET Checker')


if __name__ == '__main__':
    log.init_logger(LOG_PATH)
    main()
    log.raise_exit_code(TEST)

# endregion
