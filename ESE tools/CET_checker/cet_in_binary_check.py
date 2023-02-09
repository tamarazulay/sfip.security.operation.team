"""
* CET checker is a tool designed to if CET is enabled on the final binary.
    > This is done by checking for:
        > CR4.CET = 1 (Bit 23 on CR4) <-- This will enabled the CET
        > Check that SHSTK and ENDBR prediction is enabled in Ring0, by checking Bit 0 & Bit 3 in value being
            |- writing to MSR IA32_S_CET (0x6A2) <-- This will enabled SHSTK (Bit 0 - SH_STK_EN , Bit 2 ENDBR_EN)
        > Check that SHSTK and ENDBR prediction is enabled in Ring3, the same as the above, but the value
            |- is writen to MSR IA32_U_CET (0x6A0)

Author: Yossef Itzchak Kuszer
"""

import argparse
import re
from dataclasses import dataclass
import os, sys
from INCLUDE import tools
import time
# TODO return this
# sys.path.append(os.path.join(os.path.dirname(__file__),'..'))
# from canry_analyzer.INCLUDE.report_generator import generate_ci_report

# region Globals

# Tester related things
EXIT_ERROR = 1
EXIT_OK = 0

VERSION = "1.0"
PATH_TOOLS = os.path.abspath(os.path.join(os.path.dirname(__file__), "TOOLS"))
PATH_DUMP = os.path.abspath(os.path.join(os.path.dirname(__file__), "DUMP"))

PATH_TO_ELFS = None
PATH_TO_RBE_ELF = None
PATH_TO_IDLM_ELF = None
PATH_TO_DNX_ELF = None
PATH_TO_KERNEL_ELF = None

PATH_TO_RBE_ASM = None
PATH_TO_IDLM_ASM = None
PATH_TO_DNX_ASM = None
PATH_TO_KERNEL_ASM = None
USE_ENVIRONMENT_TO_GET_PROJECT = None
PATH_REPORT = None
PROJECT = None


# global flags
VERBOSE_MODE = True
INPUT_TYPE_IS_ELF = True  # what means we need to do an objdump of the files first, else is ASM

# TODO is this the function to search in?
# Code patter related things
# MODULE_ENTRY_FUNCTION_NAME = "ModuleEntry"
MODULE_ENTRY_FUNCTION_NAME = "init_sub_systems"

# CET Related things
CR4_CET_MASK = 0x800000  # Bit 23

MSR_IA32_U_CET = 0x6A0
MSR_IA32_S_CET = 0x6A2
MSR_IA32_PL3_CET = 0x6A7
MSR_IA32_PL0_CET = 0x6A4

MSR_SHSTK_ENDBR_ENABLED_MASK = 0x5  # Bit 0 and Bit 2

# Regex
regex_function_definition = re.compile(r"<(.+)>:")

regex_cr4_being_set = re.compile(r".+mov\s+%cr4,%eax\s*\n"
                                 r".+or\s+\$(0x[0-9a-fA-F]+),%eax\s*\n"
                                 r".+mov\s+%eax,%cr4\s*\n")

# TODO regexes: 1. add: xor reg, reg
#               2. change: regex_mov_val_to_eax_ecx regex_mov_val_or_reg2_to_reg


def regex_mov_val_or_reg2_to_reg(reg):
    add_escape = reg.find('(')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    add_escape = reg.find(')')
    if add_escape != -1:
        reg = reg[:add_escape] + '\\' + reg[add_escape:]

    return re.compile(rf".+mov\s+(.+)\s*,\s*{reg}")


def regex_xor_reg_reg(reg): return re.compile(rf".+xor\s+{reg}\s*,\s*{reg}")


NO_HW_CET_PROJECTS = [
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

HW_NO_ROM_CET_PROJECTS = [
    "TGL",
    "DG1"
]

# endregion

# region Argument parsing


def arg_parser():
    global PATH_TO_RBE_ELF
    global PATH_TO_IDLM_ELF
    global PATH_TO_DNX_ELF
    global PATH_TO_KERNEL_ELF

    global PATH_TO_RBE_ASM
    global PATH_TO_IDLM_ASM
    global PATH_TO_DNX_ASM
    global PATH_TO_KERNEL_ASM

    global VERBOSE_MODE
    global INPUT_TYPE_IS_ELF
    global USE_ENVIRONMENT_TO_GET_PROJECT
    global PATH_REPORT
    global PROJECT

    parser = argparse.ArgumentParser(
        description="CET checker is a tool designed to if CET is enabled on the final binary.\n"
                    ">This is done by checking for:\n"
                    "1) CR4.CET = 1 (Bit 23 on CR4) <--[ This will enabled the CET ]\n"
                    "2) Check that SHSTK and ENDBR prediction is enabled in Ring0, by checking Bit 0 & Bit 3 in value "
                    "being writing to MSR IA32_S_CET (0x6A2) <-- [ This will enabled SHSTK (Bit 0 - SH_STK_EN , "
                    "Bit 2 ENDBR_EN) ]\n "
                    "3) Check that SHSTK and ENDBR prediction is enabled in Ring3, the same as the above, "
                    "but the value is writen to MSR IA32_U_CET (0x6A0)\n")

    # path to rbe file
    parser.add_argument('-rbe', '--rbe_path', type=str,
                        help="Path to RBE ELF (or ASM file, need --asm-input flag)\n",
                        )

    # path to rbe kernel
    parser.add_argument('-kernel', '--kernel_path', type=str,
                        help="Path to Kernel ELF (or ASM file, need --asm-input flag)\n",
                        )

    # path to idlm file
    parser.add_argument('-idlm', '--idlm-path', type=str,
                        help="Path to IDLM ELF (or ASM file, need --asm-input flag)\n",
                        default=None)

    # path to dnx file
    parser.add_argument('-dnx', '--dnx-path', type=str,
                        help="Path to DNX ELF (or ASM file, need --asm-input flag)\n",
                        default=None)


    # if user is giving ASM or ELF (And we will need to do objdump of files
    parser.add_argument('-asm', '--asm-input', action='store_false',
                        help="If set, the input files would be treated as ASM already generated by objdump, and the"
                             "and the program would not try to disassemble the ELF\n",
                        default="ELF")

    parser.add_argument('-dp', '--dump-path', type=str,
                        help="Path to folder that will/are stored all objdump files, this will only be considered if"
                             "the input type is ELF, else it will be ignored\n",
                        default=PATH_DUMP)

    # rom cet enabled
    parser.add_argument('-v', '--verbose', action='store_true',
                        help="Verbose mode - print every action\n")

    parser.add_argument('-p', '--project', type=str,
                        help="The project being test.", default="ICL")
    parser.add_argument('-qb', '--get-quickbuild-env-project',
                        help="Get project from environment variable, this flag is set to be used when running with quickbuild, will check for the"
                             "environment ", action='store_true')
    parser.add_argument('-rp', '--report_path', type=str, help="Path to create the report", default=PATH_REPORT)
    try:
        args = parser.parse_args()
        VERBOSE_MODE = args.verbose
        INPUT_TYPE_IS_ELF = args.asm_input
        PATH_REPORT = args.report_path
        USE_ENVIRONMENT_TO_GET_PROJECT = args.get_quickbuild_env_project
        PROJECT = args.project
        if INPUT_TYPE_IS_ELF:
            PATH_TO_RBE_ELF = os.path.abspath(args.rbe_path) if args.rbe_path else None
            PATH_TO_IDLM_ELF = os.path.abspath(args.idlm_path) if args.idlm_path else None
            PATH_TO_DNX_ELF = os.path.abspath(args.dnx_path) if args.dnx_path else None
            PATH_TO_KERNEL_ELF = os.path.abspath(args.kernel_path) if args.kernel_path else None
        else:
            PATH_TO_RBE_ASM = os.path.abspath(args.rbe_path) if args.rbe_path else None
            PATH_TO_IDLM_ASM = os.path.abspath(args.idlm_path) if args.idlm_path else None
            PATH_TO_DNX_ASM = os.path.abspath(args.dnx_path) if args.dnx_path else None
            PATH_TO_KERNEL_ASM = os.path.abspath(args.kernel_path) if args.kernel_path else None
        return True

    except Exception as err:
        print(err)
        return False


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
    IA32_U_CET          <- If value has bit 0 and 2 on, it will enabled the CET for ring 3 (VALUE AND 5)
    IA32_S_CET          <- If value has bit 0 and 2 on, it will enabled the CET for ring 0 (VALUE AND 5)

    """
    CR4_CET: bool = False
    CET_ENABLED_RING_3: bool = False
    CET_ENABLED_RING_0: bool = False


# endregion

# region Functions

def check_cet_ctx_result(cet_enabled_ctx):
    """ Return true if all the values in the CTX are true"""
    return cet_enabled_ctx.CR4_CET and cet_enabled_ctx.CET_ENABLED_RING_3 and cet_enabled_ctx.CET_ENABLED_RING_0


# TODO Review this function
def get_reg_value(reg, module_entry_lines_list, line_number):
    print(f'\n\nEntering function to search value for {reg}\n')

    regex_mov = regex_mov_val_or_reg2_to_reg(reg)
    regex_xor = regex_xor_reg_reg(reg)

    for line_back in range(line_number, 0, -1):
        mov_instruction = regex_mov.findall(module_entry_lines_list[line_back])

        if mov_instruction:
            left_operand = mov_instruction[0]
            print(f'Left operand: {left_operand}')
            print(f'Line: {module_entry_lines_list[line_back]}\n')

            if left_operand.startswith('$'):
                print(f'found mov instruction with value\n')
                return int(left_operand[1:], 16)

            print(f'found mov instruction with register. recursive call\n')
            return get_reg_value(left_operand, module_entry_lines_list, line_back)

        xor_instruction = regex_xor.findall(module_entry_lines_list[line_back])

        if xor_instruction:
            print(f'found xor instruction\n')
            return 0

    raise Exception("We should never reach here - exception just in case of some weird bug - ID:1")


def cet_check(rbe_elf_path):
    """ Checks that module has CET enabled by checking:
    That SHSTK and ENDBR prediction was enabled for both CPL0 and CPL3

    Check that those operations occur as the first thing in the module (in ModuleEntry)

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
        rbe_elf_path: Path to asm file

    Return:
        The function will return a CETEnabledCtx class containing the result of what is enabled
        in the

    """

    print("=======================================")
    print("| Starting test to check CET is on code for file:")
    print("| Path: ", rbe_elf_path)

    if VERBOSE_MODE:
        print("| Checking for:")
        print("| CR4.CET = 1")
        print("| wrmsr  MSR_IA32_U_CET,  MSR_SHSTK_ENDBR_ENABLED_MASK")
        print("| wrmsr  MSR_IA32_S_CET,  MSR_SHSTK_ENDBR_ENABLED_MASK")

    print("=======================================")

    cet_ctx = CETEnabledCtx()

    # region EXTRACT MODULE ENTRY FUNCTION FROM WHOLE OBJDUMP

    scanning_module_entry_flag = False  # flag to check if we are scanning the moduleEntry
    with open(rbe_elf_path) as asm_lines_file:
        module_entry_lines = ""

        asm_lines = asm_lines_file.readlines()

        if VERBOSE_MODE:
            print("| [!]  Extracting module entry from whole disassemble   ")

        # extract the module entry from the whole objdump

        for index, line in enumerate(asm_lines):

            function_name = regex_function_definition.findall(line)

            # If we exit the module entry, we should stop, the CET enablement should be in module entry
            if scanning_module_entry_flag is True and function_name:
                break

            # We are entering moduleEntry
            if len(function_name) > 0 and function_name[0] == MODULE_ENTRY_FUNCTION_NAME:
                scanning_module_entry_flag = True

            # Get the module entry line only
            if scanning_module_entry_flag:
                module_entry_lines += line

        if VERBOSE_MODE:
            print("=======================================")
            print("|  Printing ModuleEntry               |")
            print("---------------------------------------")
            print(module_entry_lines)
            print("=======================================")

        # endregion

        # region CHECKING CR4.CET
        if VERBOSE_MODE:
            print("| [!] Searching for enablement of CR4.CET = 1 (Bit 24)   ")

        cr4_being_set = regex_cr4_being_set.findall(module_entry_lines)

        # if do not found CET is not enabled or
        if not cr4_being_set:
            cet_ctx.CR4_CET = False
        elif int(cr4_being_set[0], 16) & CR4_CET_MASK:
            cet_ctx.CR4_CET = True
            if VERBOSE_MODE:
                print("| [!] CR4.CET Enabled")
                print("| CR4.CET = 1")
        else:
            cet_ctx.CR4_CET = False
            if VERBOSE_MODE:
                print("| [!] CR4.CET Disabled")
                print("| CR4.CET = 0")

        if VERBOSE_MODE:
            print("---------------------------------------")

        # endregion

        # region CHECKING THAT MSR_IA32_S_CET ANG MSR_IA32_S_CET HAS SHSTK AND ENDBR PREDICTION ENABLED

        # define wrmsr data
        wrmsr_ia32_r3 = wrmsr_data  # MSR_IA32_U_CET
        wrmsr_ia32_r0 = wrmsr_data  # MSR_IA32_S_CET
        wrmsr_temp = wrmsr_data  # temp MSR Dara
        module_entry_lines_list = module_entry_lines.splitlines()

        for line_number, module_entry_line in enumerate(module_entry_lines_list):

            # If we found an WRMSR, check the value and address being set
            if "wrmsr" in module_entry_line:

                wrmsr_temp.edx_value_high = get_reg_value('%edx', module_entry_lines_list, line_number)
                wrmsr_temp.eax_value_low = get_reg_value('%eax', module_entry_lines_list, line_number)
                wrmsr_temp.ecx_msr_2_write_2 = get_reg_value('%ecx', module_entry_lines_list, line_number)

                # update and check for MSR_IA32_U_CET
                if wrmsr_temp.ecx_msr_2_write_2 == MSR_IA32_U_CET:

                    # TODO why this is wrong? ESE DOES THIS
                    # if wrmsr_ia32_r3.eax_value_low == 0:
                    #     raise Exception("We shuold never have two definitions of this instant, to better handle this"
                    #                     " latter, or never!")

                    # TODO added edx assign + check
                    wrmsr_ia32_r3.ecx_msr_2_write_2 = wrmsr_temp.ecx_msr_2_write_2
                    wrmsr_ia32_r3.eax_value_low = wrmsr_temp.eax_value_low
                    wrmsr_ia32_r3.edx_value_high = wrmsr_temp.edx_value_high
                    cet_ctx.CET_ENABLED_RING_3 = bool(
                        MSR_SHSTK_ENDBR_ENABLED_MASK == wrmsr_temp.eax_value_low & MSR_SHSTK_ENDBR_ENABLED_MASK
                        and wrmsr_temp.edx_value_high == 0)

                # update and check for MSR_IA32_U_CET
                if wrmsr_temp.ecx_msr_2_write_2 == MSR_IA32_S_CET:

                    # TODO why this is wrong? ESE DOES THIS
                    # if wrmsr_ia32_r0.eax_value_low == 0:
                    #     raise Exception("We shuold never have two definitions of this instant, to better handle this"
                    #                     " latter, or never!")

                    wrmsr_ia32_r0.ecx_msr_2_write_2 = wrmsr_temp.ecx_msr_2_write_2
                    wrmsr_ia32_r0.eax_value_low = wrmsr_temp.eax_value_low
                    wrmsr_ia32_r0.edx_value_high = wrmsr_temp.edx_value_high
                    cet_ctx.CET_ENABLED_RING_0 = bool(
                        MSR_SHSTK_ENDBR_ENABLED_MASK == wrmsr_temp.eax_value_low & MSR_SHSTK_ENDBR_ENABLED_MASK
                        and wrmsr_temp.edx_value_high == 0)

                if VERBOSE_MODE:
                    print("| [!] wrmsr found")
                    print("| MSR:   ", hex(wrmsr_temp.ecx_msr_2_write_2))
                    print("| Value: ", hex(wrmsr_temp.eax_value_low))
                    print("---------------------------------------")

                # clear wrmsr_temp for next loop
                wrmsr_temp.eax_value_low = 0
                wrmsr_temp.ecx_msr_2_write_2 = 0
                wrmsr_temp.edx_value_high = 0

        # endregion

        # print result
        print("| Result:")
        print("| CR4.CET enabled: ", cet_ctx.CR4_CET)
        print("| MSR_IA32_S enabled: ", cet_ctx.CET_ENABLED_RING_0)
        print("| MSR_IA32_U enabled: ", cet_ctx.CET_ENABLED_RING_3)
        print("=======================================")

    return cet_ctx


# endregion


def runner(start_time):

    global PATH_TO_RBE_ELF
    global PATH_TO_IDLM_ELF
    global PATH_TO_DNX_ELF
    global PATH_TO_KERNEL_ELF

    global PATH_TO_RBE_ASM
    global PATH_TO_IDLM_ASM
    global PATH_TO_DNX_ASM
    global PATH_TO_KERNEL_ASM

    global USE_ENVIRONMENT_TO_GET_PROJECT
    global PATH_REPORT
    global PROJECT
    global VERBOSE_MODE
    global INPUT_TYPE_IS_ELF

    print("=======================================")
    print("|        CET Enabled check v" + VERSION + "       |")
    print("|    The target of this tools is to   |")
    print("|     check if certain modules where  |")
    print("|          compiled with CET          |")
    print("---------------------------------------")

    if not arg_parser():
        print("| an error occour when trying to parse the arguments")
        print("| The test failed")
        print("=======================================")
        return EXIT_ERROR

    all_modules = [PATH_TO_RBE_ELF, PATH_TO_DNX_ELF, PATH_TO_IDLM_ELF, PATH_TO_KERNEL_ELF]
    failures_messages = {}
    if USE_ENVIRONMENT_TO_GET_PROJECT:
        bin_folder = os.path.join(os.path.dirname(PATH_TO_RBE_ELF), "..")
        with open(os.path.join(bin_folder,"build_options.txt")) as build_options:
            for line in build_options:
                if line.startswith("PROJ="):
                    PROJECT=line.split("=")[1].strip()
                    project=line.split("=")[1].strip()

        with open(os.path.join(bin_folder,"CSE_CONF_Values.csv")) as conf_values:
            for line in conf_values.readlines():
                if line.strip() == "system,DEBUG,NOT_SET,1":
                    print('DEBUG mode is not be checked')
                    # TODO return this
                    # generate_ci_report('cet_in_binary_check', PATH_REPORT, EXIT_OK,start_time, failures_messages)
                    return EXIT_OK
    else:
        project=PROJECT

    if project in NO_HW_CET_PROJECTS:
        print('{} is not in HW CFI PROJECTS'.format(project))
        # TODO return this
        # generate_ci_report('cet_in_binary_check',PATH_REPORT, EXIT_OK, start_time, failures_messages)
        return EXIT_OK
    elif project not in HW_NO_ROM_CET_PROJECTS:
        # After TGL only need to test CET in RBE and Kernel
        PATH_TO_DNX_ELF = None
        PATH_TO_IDLM_ELF = None

    available_modules = [module for module in all_modules if module and os.path.exists(module)]

    # no available module - we should fail
    if not len(available_modules):
        print("| No module was selected to test")
        print("| The test failed")
        print("=======================================")
        return EXIT_ERROR

    if VERBOSE_MODE:
        print("| Input type: ", "ELF" if INPUT_TYPE_IS_ELF else "ASM")
        print("| Path to RBE: ", PATH_TO_RBE_ELF if INPUT_TYPE_IS_ELF else PATH_TO_RBE_ASM)
        print("| Path to IDLM: ", PATH_TO_IDLM_ELF if INPUT_TYPE_IS_ELF else PATH_TO_IDLM_ASM)
        print("| Path to DNX: ", PATH_TO_DNX_ELF if INPUT_TYPE_IS_ELF else PATH_TO_DNX_ASM)
        print("| Path to Kernel: ", PATH_TO_KERNEL_ELF if INPUT_TYPE_IS_ELF else PATH_TO_KERNEL_ASM)

    if INPUT_TYPE_IS_ELF:
        if tools.generate_objdump_from_files(available_modules,
                                             PATH_DUMP,
                                             PATH_TOOLS,
                                             VERBOSE_MODE):

            if PATH_TO_RBE_ELF:
                PATH_TO_RBE_ASM = os.path.join(PATH_DUMP, os.path.basename(PATH_TO_RBE_ELF) + ".asm")

            if PATH_TO_IDLM_ELF:
                PATH_TO_IDLM_ASM = os.path.join(PATH_DUMP, os.path.basename(PATH_TO_IDLM_ELF) + ".asm")

            if PATH_TO_DNX_ELF:
                PATH_TO_DNX_ASM = os.path.join(PATH_DUMP, os.path.basename(PATH_TO_DNX_ELF) + ".asm")

            if PATH_TO_KERNEL_ELF:
                PATH_TO_KERNEL_ASM = os.path.join(PATH_DUMP, os.path.basename(PATH_TO_KERNEL_ELF) + ".asm")

        else:
            return EXIT_ERROR

    # Test fail flag
    dit_it_fail = False

    # Check if

    # RBE test

    if PATH_TO_RBE_ELF:
        print("\n\n")
        print("=======================================")
        print("| Starting RBE test")
        rbe_cet_ctx_result = cet_check(PATH_TO_RBE_ASM)
        if not check_cet_ctx_result(rbe_cet_ctx_result):
            failures_messages["RBE"]="RBE check failed"
            print("| RBE check failed")
            dit_it_fail = True
        else:
            print("| RBE check passed")
        print("=======================================")

    # IDLM test

    if PATH_TO_IDLM_ASM:

        print("\n\n")
        print("=======================================")
        print("| Starting IDLM test")

        idlm_cet_ctx_result = cet_check(PATH_TO_IDLM_ASM)
        if not check_cet_ctx_result(idlm_cet_ctx_result):
            failures_messages["IDLM"] = "IDLM check failed"
            print("| IDLM check failed")
            dit_it_fail = True
        else:
            print("| IDLM check passed")
        print("=======================================")

    # DnX Test

    if PATH_TO_DNX_ASM and os.path.exists(PATH_TO_DNX_ASM):

        print("\n\n")
        print("=======================================")
        print("| Starting DnX test")

        dnx_cet_ctx_result = cet_check(PATH_TO_DNX_ASM)
        if not check_cet_ctx_result(dnx_cet_ctx_result):
            failures_messages["DNX"] = "DNX check failed"
            print("| DNX check failed")
            dit_it_fail = True
        else:
            print("| DNX check passed")
        print("=======================================")

    # Kernel Test

    if PATH_TO_KERNEL_ASM:

        print("\n\n")
        print("=======================================")
        print("| Starting Kernel test")

        kernel_cet_ctx_result = cet_check(PATH_TO_KERNEL_ASM)
        if not check_cet_ctx_result(kernel_cet_ctx_result):
            failures_messages["Kernel"] = "Kernel check failed"
            print("| Kernel check failed")
            dit_it_fail = True
        else:
            print("| Kernel check passed")
        print("=======================================")

    print("\n\n")
    # TODO return this
    # generate_ci_report('cet_in_binary_check', PATH_REPORT, EXIT_ERROR if dit_it_fail else EXIT_OK, start_time,
    #                                       failures_messages)

    return EXIT_ERROR if dit_it_fail else EXIT_OK


def main():
    start_time = time.time()
    status = runner(start_time)
    global PROJECT
    print("---------------------------------------")
    print("| Project : " + PROJECT)
    print("| The test: ", "Fail" if status == EXIT_ERROR else "Passed")
    print("| Run took: ", time.time() - start_time)
    print("---------------------------------------")
    
    # enforce = True
    # image_config = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "projects", PROJECT, "build", "image_config.txt"))
    # if os.path.exists(image_config):
    #     with open(image_config) as check_pv:
    #         enforce = True
    #         for line in check_pv:
    #             if line.startswith("PV_DATE=None"):
    #                 enforce = False
    #     print(f"PV bit for project {PROJECT} is {enforce}")
    # else:
    #     print(f"{image_config} doesn't exist. Enfocement is {enforce}")
    #
    # if status == EXIT_ERROR and enforce and os.environ.get("BUILD_NUMBER", "0") != "9000":
    #     exit(status)


main()
