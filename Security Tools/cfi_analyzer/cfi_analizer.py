import argparse
import os,sys
import re
import time
import datetime
import zipfile
import platform
from functools import reduce
from INCLUDE import tools
from INCLUDE.elf_cfi_test_ctx import *
from INCLUDE.html_reports import \
    generate_full_cfi_instrumentation_report,\
    generate_full_tag_check_report,\
    generate_full_tag_count_report,\
    generate_index_page, \
    generate_index_page_hw_cfi

sendemail_path = os.path.join(os.getcwd(), '..', '..', 'tools', 'SendEmail')
sys.path.append(sendemail_path)
import send_email
# region Global Variables
# ============================================================================#
#                                       GLOBAL VARIABLES
# ============================================================================#

# Name off all canary functions, this could have a hardcoded value, but the user
# may be allowed to change via a command line

PATH_ROOT = os.path.dirname(os.path.abspath(__file__))
PATH_ELF_FILES = os.path.join(PATH_ROOT, "ELF")
PATH_TOOLS = os.path.join(PATH_ROOT, "TOOLS")
PATH_DUMP = os.path.join(PATH_ROOT, "DUMP")
PATH_REPORT = os.path.join(PATH_ROOT, "REPORTS")
PATH_LIST_FUNCT_SHOULD_HAVE_TAG = ""
MASTER_LIST_PER_PROCESS = False  # if the master list is per process or global

FUNCTION_TAG = ["f3", "0f", "1e", "fb"]

# List of supported projects
LIST_OF_PROJECTS = [
        "CFL",
        "CNL",
        "ATS",
        "ELG_CSC",
        "ELG_GSC",
        "MGR",
        "MTL_GSC",
        "PVC",
        "WHL",
        "ICL",
        "LKF",
        "CML",
        "CMPV",
        "CML-Corp",
        "Mehlow-SPS",
        "Mehlow-R-SPS",
        "whitley",
        "TGL",
        "EHL",
        "ADL",
        "ADL-N",
        "DG1",
        "DG2",
        "JSL",
        "RPL",
        "FHF",
        "MTL_M",
        "MTL_S",
        "LNL_M",
        "LNL_GSC",
        "eaglestream",
        "PTL_P"
]

ENV_VAR_NAME = "CSME_PROJECT"
IS_HW_CFI = False

# This was added on the white list after this
# bug: https://hsdes.intel.com/resource/1806235398
# functions on the white list should not be checked
TAG_LIST_OF_CORNER_CASE_NO_CHECK_NEEDED = [
    "__text",
    "__stack_chk_guard",
    "atomic_incb",
    "bitarray_find_first_set",
    "__udivdi3",
    "bitarray_find_last_set"
]

test_function_dict = {}

# List of modules that should not be tested, Ring0
# MODULES_NOT_TO_BE_TESTED = ["rom.elf", "rbe.elf", "idlm.elf", "kernel.elf"]
# The list is in the EFL_CFI_TEST_CTX.PY

# endregion

# region Help functions
# ============================================================================#
#                                         HELP-FUNCTION
# ============================================================================#

def count_values_in_dic(dictionary):
    """Return a dictionary with the count of the values from a dictionary
    Arguments: [1] The dictionary to be analyzed

    Return: A dictionary with the key: Value, data: #"""
    counts = dict()
    for _, value in dictionary.items():
        counts[value] = counts.get(value, 0) + 1

    return counts


def get_cfi_ctx_by_name(cfi_ctx_list, name):
    """Return the ctx_cfi
    :arg cfi_ctx_list: list of cfi_ctx
    :arg name: name to search for

    :return the object, None if not found
    """
    for cfi_ctx in cfi_ctx_list:
        if cfi_ctx.name == name:
            return cfi_ctx

    return None


def read_master_list_and_populate_elf_ctx_per_proccess(list_elf_ctx, path_to_master_list):
    """Reads the master file, create a list of functions that should have tag,
    in each component and update the elf_ctx,
    each process receive only the function that are assigned to it on the master list.

    :param list_elf_ctx: list contain the elf_ctx to be updated
    :param path_to_master_list:  path to the master list containing
       all the function that are indicted called so a tag should be added
    :return: Boolean if everything is ok
    """

    try:
        # read master file line by line:
        # Each line starting with a ";" means the name of an elf,
        # all the lines that follow are name of the functions
        # that will need tag on the function, on that process

        master_list = open(path_to_master_list, "r").read().split()

        crnt_elf = ""
        crnt_list_of_func = list()

        for line in master_list:
            # we will start gathering info for another process,save the info of one before into the right ctx, if exists
            if line.startswith(";"):
                elf_ctx = get_cfi_ctx_by_name(list_elf_ctx, crnt_elf + ".elf")
                if elf_ctx:
                    print("[-] Finish parsing info from master file of %s.elf" % crnt_elf)

                    # remove corner cases
                    crnt_list_of_func = filter(lambda x: x not in TAG_LIST_OF_CORNER_CASE_NO_CHECK_NEEDED,
                                               crnt_list_of_func)

                    elf_ctx.func_that_should_have_tag += crnt_list_of_func

                crnt_elf = line[1:] # removes the ";"
                crnt_list_of_func = list()

            else:
                crnt_list_of_func.append(line)

        # save the last one found
        elf_ctx = get_cfi_ctx_by_name(list_elf_ctx, crnt_elf + ".elf")
        if elf_ctx:
            elf_ctx.func_that_should_have_tag = crnt_list_of_func

        return True

    except IOError as err:
        print("[!] Error: %s" % err)
        return False
    except Exception as err:
        print("[!] Error: %s" % err)
        return False


def read_master_list_and_populate_elf_ctx_with_all(list_elf_ctx, master_list):
    """Reads the master file, create a list of functions that should have tag, in each component and update the elf_ctx,
    each process receive all the master list, for current design that cannot send a param to as.exe script that generate
    the instrumentation, so we need to aplied tag, even if a function does not have a tag on the same process


    :param list_elf_ctx: list contain the elf_ctx to be updated
    :param master_list:  the master list containing all the function that are indicted called so a tag should be added
    :return: Boolean if everything is ok
    """

    for elf_ctx in list_elf_ctx:
        elf_ctx.func_that_should_have_tag += master_list

    return True

# endregion


# region TAG Before function

# ================================================================================================ #
#                                       TAG Before functions
# ================================================================================================ #


def search_for_tags(elf_cfi_ctx, tag=FUNCTION_TAG, is_hw_f_cfi=True):
    """Analyzed each function on the ELF and for each function,
    check if a tag is present on the 4 bytes before the function declaration if sw_cfi, case is_hw_f_cfi = True, check
    4 Bytes after the function definition.
    and for each function, populate the field on the elf_cfi_ctx.function_with_tag, with tuples with the following
    information (KEY,DATA) => (Function name, HAS TAG?) and return True, else False
    false

    :arg
        elf_cfi_ctx: the elf_cfi_ctx, containing the path the dump file
        tag: a list os strings, each member represent the hex value (without 0x) of a byte of the tag
        e.g. tag = ["00","C0","FF","EE"]
    Return True if succeed
    """

    list_fucn_contain_tag = list()
    objdump_lines = list()

    # all regex on the function

    # check if the line is a function definition
    re_function_definition = re.compile(r"[0-9a-fA-F]{8}[ ][<]([a-zA-Z0-9\_\.]*)[>][:]")
    # manages to group all the bytes of a line of "objdump -dh"
    re_catch_all_byte_on_the_line = re.compile(r"[a-f0-9]+:\s*([a-f0-9]{2} )+")

    try:
        objdump_lines = [line for line in open(elf_cfi_ctx.dump_path, "r").read().splitlines() if line]

        # run line by line, on the case it finds a function start, look for endbranch
        for line_index in range(len(objdump_lines)):

            # search if is a function definition
            func_def = re_function_definition.search(objdump_lines[line_index])

            # if yes search for tag, for now only check the line before, not correct, just for now ToDo
            if func_def and not is_hw_f_cfi: # sw f-cfi

                curr_function = func_def.group(1)

                tag_string = reduce(lambda x, y: x + " " + y, tag)

                if line_index == 0:
                    list_fucn_contain_tag.append((curr_function, False))
                elif tag_string in objdump_lines[line_index - 1]:
                    # print objdump_lines[line_index - 1]
                    list_fucn_contain_tag.append((curr_function, True))
                elif line_index < 2:
                    list_fucn_contain_tag.append((curr_function, False))
                else:
                    # try to check two line before, objdump can be mistaken and divided into 2 opcode
                    # get the bytes of the last two lines

                    bytes_before_function_def = ""
                    get_bytes_reg_obj_2 = re_catch_all_byte_on_the_line.search(objdump_lines[line_index-2])
                    get_bytes_reg_obj_1 = re_catch_all_byte_on_the_line.search(objdump_lines[line_index - 1])

                    if get_bytes_reg_obj_2 and get_bytes_reg_obj_1:
                        bytes_before_function_def += get_bytes_reg_obj_2.group(0).split('\t')[-1] + \
                                                     get_bytes_reg_obj_1.group(0).split('\t')[-1]
                        #print bytes_before_function_def

                        if len(bytes_before_function_def) >= len(tag_string) and \
                           tag_string in bytes_before_function_def[len(bytes_before_function_def)-len(tag_string)-2:]:
                            list_fucn_contain_tag.append((curr_function, True))
                        else:
                            list_fucn_contain_tag.append((curr_function, False))
                    else:
                        list_fucn_contain_tag.append((curr_function, False))

            elif func_def and is_hw_f_cfi:

                curr_function = func_def.group(1)

                tag_string = reduce(lambda x, y: x + " " + y, tag)

                if line_index == len(objdump_lines)-1: # if last line, this should not happen, but who knows?
                    list_fucn_contain_tag.append((curr_function, False))
                elif tag_string in objdump_lines[line_index + 1]:
                    # print objdump_lines[line_index + 1]
                    list_fucn_contain_tag.append((curr_function, True))
                else:
                    list_fucn_contain_tag.append((curr_function, False))

        elf_cfi_ctx.fucntions_tags = list_fucn_contain_tag
        return True

    except IOError as err:
        print("[!] Error opening the file err {}".format(err))
        return False


# generate an html report for a single file
def generate_single_html_report_tag(result_list,
                                    expected_tag_list,
                                    report_name="Test_Result_0",
                                    report_description="no description",
                                    html_path="result.html"):
    """ Generate an HTML with the values of the dictionary

    Arguments: [1] A list containing tuples of 2 values (name of the function, HAS TAG)
               [2] A list containing all the the functions that should have a tag i.e. HAS TAG == TRUE
               [3- Optional] The name of report name
               [4- Optional] The description of report name
               [5- Optional] The path to save the html

    Return: None
    """

    html_page = "<html><head><title>%s</title><body><h1>Result of TAG check on file:%s</h1>" % \
                (report_name, report_name)
    html_page += "<h3>%s</h3><h4>There was on total %s functions on total:</h4>" % \
                 (report_description, len(result_list))

    # print the quantity of each type of entry

    has_tag_statistics = dict()
    should_have_tag_statistics = dict()
    test_result_statistics = dict()

    # list all entries
    html_page_full_entries = "<table border=\"1\"><tr><th>Function name</th><th>Has TAG?</th><th>Should have TAG?" \
                             "</th><th>Result (True = Pass)</th></tr>"

    for tuple_2_val in result_list:
        function_name = tuple_2_val[0]
        has_tag = tuple_2_val[1]

        # print function_name
        shoud_have_tag = (function_name in expected_tag_list)
        test_result = (shoud_have_tag == has_tag)

        if test_result:
            html_page_full_entries += "<tr style='background:#bfff80;'>"
        else:
            html_page_full_entries += "<tr style='background:#ff9999;'>"

        html_page_full_entries += "<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                                   function_name, has_tag, shoud_have_tag, test_result)
        # generate should have tag & test_result statistics
        should_have_tag_statistics[shoud_have_tag] = should_have_tag_statistics.get(shoud_have_tag, 0) + 1
        test_result_statistics[test_result] = test_result_statistics.get(test_result, 0) + 1

    # generate has tag statistics
    for tuple_name_n_tag in result_list:
        has_tag_statistics[tuple_name_n_tag[1]] = has_tag_statistics.get(tuple_name_n_tag[1], 0) + 1

    # generate has tag statistics panel
    html_page += "<table border=\"1\"><tr><th>HAS TAG</th><th>Quantity</th></tr>"
    for value, quant in has_tag_statistics.items():
        html_page += "<tr><td>%s</td><td>%s</td></tr>" % (value, quant)
    html_page += "</table></br>"

    # generate should have tag statistics panel
    html_page += "<table border=\"1\"><tr><th>Should have tag</th><th>Quantity</th></tr>"
    for value, quant in should_have_tag_statistics.items():
        html_page += "<tr><td>%s</td><td>%s</td></tr>" % (value, quant)
    html_page += "</table></br>"

    # generate test result statistics panel
    html_page += "<table border=\"1\"><tr><th>Test Result</th><th>Quantity</th></tr>"
    for value, quant in test_result_statistics.items():
        html_page += "<tr><td>%s</td><td>%s</td></tr>" % (value, quant)
    html_page += "</table></br>"

    html_page_full_entries += "</table></body></html>"

    html_page += html_page_full_entries

    with open(html_path, "w") as html_file:
        html_file.write(html_page)


def did_tag_test_pass(result_list, expected_tag_list):
    """Receive the result_dict containing the results of the tag saerch (from generate_single_html_report_tag function)
    and also receive the a list with the expected function that should have the tag
    and analyzed and return a boolean if the result means the test pass (True) or fail (False)

    Arguments: [1] A list containing tuples of 2 values (name of the function, HAS TAG)
               [2] A list containing all the the functions that should have a tag i.e. HAS TAG == TRUE

    Return: Boolean
    """

    for tuple_2_val in result_list:
        function_name = tuple_2_val[0]
        has_tag = tuple_2_val[1]

        # print function_name
        should_have_tag = (function_name in expected_tag_list)

        if should_have_tag != has_tag:
            return False

    return True


# generate an html report for a single file
def generate_html_report_function_that_should_have_tag(function_list,
                                                       html_path="result.html"):
    """ Generate an HTML with the name of all function that shoold have tag

    Arguments: [1] A list of function names
               [2 - Optional] path to the reports
    Return: None
    """

    html_page = "<html><head><title>List of functions that should have TAG</title>" \
                "<body><h1>List of all function that should have a TAG</h1>"

    # print the quantity of each type of entry
    html_page += "<table border=\"1\"><tr><th>Functions</th></tr>"

    for function_name in function_list:
        html_page += "<tr><th>%s</th></tr>" % function_name

    html_page += "</table></body></html>"

    with open(html_path, "w") as html_file:
        html_file.write(html_page)


# endregion
# region CFI Instrumentation
# ================================================================================================ #
#                            CFI Instrumentation on indirect function calls
# ================================================================================================ #
def check_for_cfi_instrumentation(objdump_path):
    
    # according with the latest FAS, call and jmp have different implementation of the CFI

    # the cfi instrumentation
    # re_cfi_intrumentation_old = re.compile(r"push\s*(%[a-z]{3})\n"
    #                                        r".*mov\s*(.*),(%[a-z]{3})\n"
    #                                        r".*mov\s*-0x4\((%[a-z]{3})\),(%[a-z]{3})\n"
    #                                        r".*dec\s*(%[a-z]{3})\n"
    #                                        r".*cmp\s*(\$0xfb1e0ff2),(%[a-z]{3})\n"
    #                                        r".*\n"
    #                                        r".*(<__stack_chk_fail>|<__cfi_check_fail>)\n"
    #                                        r".*pop")

    # On code should check that group 2 does not belong to group 1
    re_cfi_intrumentation_jmp = re.compile(r"push\s*(%[a-z]{3})\n"
                                           r".*mov\s*(.*),(\1)\n"
                                           r".*mov\s*-0x4\(\1\),\1\n"
                                           r".*dec\s*(\1)\n"
                                           r".*cmp\s*(\$0xfb1e0ff2),(\1)\n"
                                           r".*\n"
                                           r".*(<__stack_chk_fail>|<__cfi_check_fail>)\n"
                                           r".*pop\s*(\1)\n"
                                           r".*jmp\s*\*(\2)")

    re_cfi_intrumentation_call = re.compile(
               r"mov.*,*%eax\n"
               r".*mov.*%eax,%ecx\n"
               r".*mov\s*-0x4\(%ecx\),%ecx\n"
               r".*dec\s*%ecx\n"
               r".*cmp\s*(\$0xfb1e0ff2),%ecx\n"
               r".*\n"
               r".*(<__stack_chk_fail>|<__cfi_check_fail>)\n"
               r".*call\s*\*%eax\n")
                                           
    # On code should check that group 2 does not belong to group 1
#push\s*(%[a-z]{3})\n.*mov\s*0x[0-9a-z]*,\1\n.*xor\s*\1,(%[a-z]{3})\n.*mov\s*-0x4\(\2\),\1\n.*dec\s*(\1)\n.*cmp\s*(\$0xfb1e0ff2),(\1)\n.*\n.*(<__stack_chk_fail>|<__cfi_check_fail>)\n.*pop\s*(\1)\n.*jmp\s*\*(\2)
    re_xf_cfi_sw_intrumentation_reg_jmp = re.compile(r"push\s*(%[a-z]{3})\n"
                                           r".*mov\s*0x[0-9a-z]*,\1\n"
                                           r".*xor\s*\1,(%[a-z]{3})\n"
                                           r".*mov\s*-0x4\(\2\),\1\n"
                                           r".*dec\s*(\1)\n"
                                           r".*cmp\s*(\$0xfb1e0ff2),(\1)\n"
                                           r".*\n"
                                           r".*(<__stack_chk_fail>|<__cfi_check_fail>)\n"
                                           r".*pop\s*(\1)\n"
                                           r".*jmp\s*\*(\2)")    

    re_xf_cfi_sw_intrumentation_mem_jmp = re.compile(r"push.\s*0x[a-f0-9]*\n"
                                           r".*push\s*(%[a-z]{3})\n"
                                           r".*mov\s*(0x[0-9a-z]*),(\1)\n"
                                           r".*xor\s*(\1),(0x4\(%esp\))\n"
                                           r".*mov\s*0x4\(%esp\),\1\n"
                                           r".*mov\s*-0x4\(\1\),\1\n"
                                           r".*dec\s*(\1)\n"
                                           r".*cmp\s*(\$0xfb1e0ff2),(\1)\n"
                                           r".*\n"
                                           r".*(<__stack_chk_fail>|<__cfi_check_fail>)\n"
                                           r".*pop\s*(\1)\n"
                                           r".*add\s*\$0x4,%esp\n"
                                           r".*jmp\s*\*(-0x4\(%esp\))")   
            
    re_xf_cfi_sw_intrumentation_call = re.compile(
               r".*mov.*,*%eax\n"
               r".*xor\s*0x[0-9a-f]*,%eax\n"
               r".*mov.*%eax,%ecx\n"
               r".*mov\s*-0x4\(%ecx\),%ecx\n"
               r".*dec\s*%ecx\n"
               r".*cmp\s*(\$0xfb1e0ff2),%ecx\n"
               r".*\n"
               r".*(<__stack_chk_fail>|<__cfi_check_fail>)\n"
               r".*call\s*\*%eax\n")

#push\s*(%[a-z]{3})\n.*push\s*(%eax)\n.*call\s*.*<get_xcfi_key>\n.*xor\s*%eax,0x4\(%esp\)\n.*pop\s*%eax\n.*pop\s*(\1)\n.*jmp\s*\*(\1)
    re_xf_cfi_hw_intrumentation_reg_jmp = re.compile(
                r"push\s*(%[a-z]{3})\n"
                r".*push\s*(%eax)\n"
                r".*call\s*.*<get_xcfi_key>\n"
                r".*xor\s*%eax,0x4\(%esp\)\n"
                r".*pop\s*%eax\n"
                r".*pop\s*(\1)\n"
                r".*jmp\s*\*(\1)")

#(call.*<__x86.get_pc_thunk.ax>\n(.*%eax.*\n)*|push.\s*0x[a-f0-9]*\n).*push\s*(%[a-z]{3})\n.*push\s*%eax\n.*call\s*.*<get_xcfi_key>\n.*mov\s*%eax,\3\n.*pop\s*%eax\n.*xor\s*(\3),(0x4\(%esp\))\n.*pop\s*\3\n.*add\s*\$0x4,%esp\n.*jmp\s*\*(-0x4\(%esp\)))
    re_xf_cfi_hw_intrumentation_mem_jmp = re.compile(
                r"(call.*<__x86.get_pc_thunk.ax>\n"
                r"(.*%eax.*\n)*|push.\s*0x[a-f0-9]*\n)"
                r".*push\s*(%[a-z]{3})\n"
                r".*push\s*%eax\n"
                r".*call\s*.*<get_xcfi_key>\n"
                r".*mov\s*%eax,\3\n"
                r".*pop\s*%eax\n"
                r".*xor\s*(\3),(0x4\(%esp\))\n"
                r".*pop\s*\3\n"
                r".*add\s*\$0x4,%esp\n"
                r".*jmp\s*\*(-0x4\(%esp\))")

#push.\s*.*\n.*call.*<get_xcfi_key>\n.*xor\s*%eax,\(%esp\)\n.*pop\s*%eax\n.*call\s*\*%eax
    re_xf_cfi_hw_intrumentation_call = re.compile(
                r"push.\s*.*\n"
                r".*call.*<get_xcfi_key>\n"
                r".*xor\s*%eax,\(%esp\)\n"
                r".*pop\s*%eax\n"
                r".*call\s*\*%eax")



    if IS_HW_CFI:
        return _check_for_cfi_instrumentation(objdump_path, re_xf_cfi_hw_intrumentation_reg_jmp, \
                                                re_xf_cfi_hw_intrumentation_mem_jmp, re_xf_cfi_hw_intrumentation_call)
    else:
        return _check_for_cfi_instrumentation(objdump_path, re_xf_cfi_sw_intrumentation_reg_jmp, \
                                                re_xf_cfi_sw_intrumentation_mem_jmp, re_xf_cfi_sw_intrumentation_call)



# region CFI Instrumentation
# ================================================================================================ #
#                            CFI Instrumentation on indirect function calls
# ================================================================================================ #
def _check_for_cfi_instrumentation(objdump_path, re_cfi_reg_jmp, re_cfi_mem_jmp, re_cfi_call):
    """Analyze the given objdump, and check for the cfi instrumentation
        Argument:   [1] objdump_path - path to folder containing the dumps done by objdump on all elfs
                    [2] re_cfi_reg_jmp - regex of the cfi intrumentation for an indirect register jump
                    [3] re_cfi_mem_jmp - regex of the cfi intrumentation for an indirect memory jump
                    [4] re_cfi_call - regex of the cfi intrumentation for an indirect call
        Return: list of FuncCfiIntrumentationCtx with the values (function name, # of indirect calls,
                Boolean value if all indirect calls are instrumented)
    """

    # regex's
    # Pattern for function definition
    re_function_definition = re.compile(r"[0-9a-fA-F]{8}[ ][<]([a-zA-Z0-9\_\.]*)[>][:]")

    # Pattern to find indirect calls
    re_indirect_call = re.compile(r"(jmp[a-z]{0,1}|call)\s*\*([-]{0,1}0x[a-f0-9]*|\(%[a-z]{3}|%[a-z]{3})")

    # find line containing information about sections of the elf file
    re_rowdata_info = re.compile(r".*(.rodata)\s*([0-9a-f]*)\s*([0-9a-f]*)\s*[0-9a-f]*\s*[0-9a-f]*")

    list_of_results = list()

    # open file, remove empty lines
    objdump_lines = ()
    try:
        with open(objdump_path, "r") as objdump_file:
            objdump_lines = [line for line in objdump_file.read().splitlines() if line]

    except IOError as err:
        print("[!] Error opening the file err {}".format(err))
        return None

    # search for the offset and size of the rodata. all jump to address on rodata are switch case or something like that
    # not indirect call
    rodata_offset_start = 0
    rodata_offset_end = 0
    for line in objdump_lines:
        # check if line contains info about the rodata section
        rodata_info = re_rowdata_info.search(line)

        if rodata_info:
            rodata_offset_start = int("0x" + rodata_info.group(3), 16)
            rodata_offset_end = rodata_offset_start + int("0x" + rodata_info.group(2), 16)
            break

    curr_func_name = ""
    curr_func_num_of_indirect_call = 0
    curr_func_is_fully_instrumented = True

    # A function can end prematurely on stdll, since everything is text in shared libs, objdump only know a function
    # ends when another function start, so we will have to do some hand verification, to check if the function ended
    # prematurely and we should ignore the next verifications
    function_ended_prematurely = False

    for line_index in range(len(objdump_lines)):

        # check if current line is a function definition
        func_def = re_function_definition.search(objdump_lines[line_index])
        if func_def:

            # not 1st func - append values
            if curr_func_name != "":
                temp_func_cfi_inst_ctx = FuncCfiIntrumentationCtx(curr_func_name)
                temp_func_cfi_inst_ctx.num_of_instrumentation_on_func = curr_func_num_of_indirect_call
                temp_func_cfi_inst_ctx.is_fully_instrumented = curr_func_is_fully_instrumented

                list_of_results.append(temp_func_cfi_inst_ctx)

            curr_func_name = func_def.group(1)
            curr_func_num_of_indirect_call = 0
            curr_func_is_fully_instrumented = True
            function_ended_prematurely = False
            continue

        # Skip all the rest of the content if the function finished before the function definition
        elif "stdll" in objdump_path.lower() and function_ended_prematurely:
            continue

        # check if current line is indirect call
        indirect_call = re_indirect_call.search(objdump_lines[line_index])
        if indirect_call:

            indirect_type = indirect_call.group(1)  # jump or call

            # if there is call/jmp *0xADDRESS we should check the address to see if is a switch or something
            if indirect_call.group(2).startswith("0x"):
                indirect_jmp_call_address = int(indirect_call.group(2), 16)

                # check if the not some switch case (the jump address is on rodata)
                if rodata_offset_start <= indirect_jmp_call_address <= rodata_offset_end \
                        and rodata_offset_start != rodata_offset_end:
                    #print rodata_offset_start, rodata_offset_end
                    #print objdump_lines[line_index]
                    #print "[!] call %s is on read-only data, no worries" % hex(indirect_jmp_call_address)
                    continue

                # on stdll, for not having enough information,
                # and 99.9% of the time jmp 0xADDRES is a switch case, we ignore it
                elif "jmp" in indirect_type and "stdll" in objdump_path.lower():
                    # print "[!] Warning - this switch case has 1\% change of being a false positive," \
                    #      " check manualy to be 100\% sure"
                    # print curr_func_name
                    # print "possible switch at: %s" % (objdump_lines[line_index])
                    continue

            # add indirect call to the list
            curr_func_num_of_indirect_call += 1

            # take last 8 lines and
            last_lines = ""
            num_of_lines = 13
            if line_index >= num_of_lines:
                for i in range(num_of_lines + 1):
                    last_lines += objdump_lines[line_index - num_of_lines + i] + "\n"

            if "jmp" in indirect_type:
                has_reg_cfi = re_cfi_reg_jmp.search(last_lines)
                has_mem_cfi = re_cfi_mem_jmp.search(last_lines)
                
                if not has_reg_cfi and not has_mem_cfi:
                    curr_func_is_fully_instrumented = False
                elif has_reg_cfi:
                    # according to FAS, the register on the expression being copied should be not in the expression, so we
                    # must check and fail accordingly
                    regex_exp = has_reg_cfi.groups()
                    # currently hw cfi has this issue - skipping on the check ----------------- need to change it once it is fixed!
                    if regex_exp[1] in regex_exp[0] and not IS_HW_CFI:
                        curr_func_is_fully_instrumented = False

            elif "call" in indirect_type:
                has_cfi = re_cfi_call.search(last_lines)
                if not has_cfi:
                    curr_func_is_fully_instrumented = False
            else:
                print("[!] Some weird indirect type: ", indirect_type)
                curr_func_is_fully_instrumented = False

        elif "\tc3\tret" in (objdump_lines[line_index]).replace(" ", ""):
            if line_index + 1 < len(objdump_lines) and "push%ebp" in objdump_lines[line_index+1].replace(" ", ""):
                function_ended_prematurely = True
                # print "push  %ebp"
        elif "..." == (objdump_lines[line_index]).replace(" ", "").replace("\t", ""):
            function_ended_prematurely = True
            # print "..."
        elif "(bad)" in objdump_lines[line_index]:
            function_ended_prematurely = True
            # print "(bad)"

    # add last function to the result
    if curr_func_name != "":
        temp_func_cfi_inst_ctx = FuncCfiIntrumentationCtx(curr_func_name)
        temp_func_cfi_inst_ctx.num_of_instrumentation_on_func = curr_func_num_of_indirect_call
        temp_func_cfi_inst_ctx.is_fully_instrumented = curr_func_is_fully_instrumented

        list_of_results.append(temp_func_cfi_inst_ctx)

    if not list_of_results:
        return list()

    return list_of_results


def generate_single_html_report_cfi_instrumentation(result_list,
                                                    report_name="Test_Result_0",
                                                    report_description="no description",
                                                    html_path="result.html"):
    """ Generate an HTML with the values of the dictionary

        Arguments: [1] A list containing the values :-> list of (function name, # of indirect calls, all has cfi-instru)
                   [2- Optional] The name of report name
                   [3- Optional] The description of report name
                   [4- Optional] The path to save the html

        Return: None
    """

    html_page = "<html><head><title>%s</title><body><h1>Result of:%s</h1>" % (report_name, report_name)
    html_page += "<h3>%s</h3>" % report_description

    number_of_indirect_calls = reduce(lambda x, y: x + y, map(lambda x: x[1], result_list) + [0])
    html_page += "<h3>There was #%s indirect calls in this elf</h3>" % number_of_indirect_calls

    number_of_failures = reduce(lambda x, y: x + y, map(lambda x: not x[2], result_list) + [False])
    html_page += "<h3>There was #%s functions that fail</h3>" % number_of_failures

    # list all entries
    html_page += "<table border=\"1\"><tr><th>Function Name</th><th>Number of indirect calls</th>"
    html_page += "<th>Does all indirect calls has CFI-Instrumentation?</th></tr>"

    for tuple_3_val in result_list:
        func_name = tuple_3_val[0]
        number_of_indirect_calls = tuple_3_val[1]
        all_have_indirect_call = tuple_3_val[2]
        # if there is no indirect call, set result as N/A
        if number_of_indirect_calls == 0:
            html_page += "<tr style='background:#e6e6e6;'>"
            all_have_indirect_call = "N/A"
        elif not tuple_3_val[2]:
            html_page += "<tr style='background:#ff9999;'>"
        else:
            html_page += "<tr style='background:#bfff80;'>"

        html_page += "<td>%s</td><td>%s</td><td>%s</td></tr>" % (func_name, number_of_indirect_calls,
                                                                 all_have_indirect_call)

    html_page += "</table></body></html>"

    with open(html_path, "w") as html_file:
        html_file.write(html_page)


def did_cfi_test_pass(result_list):
    """Receive the result_list containing the results of the cfi checking (from check_for_cfi_instrumentation function)
     and analyzed and return a boolean if the result means the test pass (True) or fail (False)
     :arg result_list: a list of FuncCfiIntrumentationCtx with the values:
     (function name, # of indirect calls, Boolean value if all indirect calls are instrumented)
    example: [("Main",4,True),("some_error",5,False)] """

    if not result_list:
        return True

    for func_cfi_instrumention_ctx in result_list:
        if not func_cfi_instrumention_ctx.is_fully_instrumented:
            return False

    # Only if none fail, then return True
    return True


# endregion

# region Count the number of TAG in a file
# ================================================================================================ #
#                                Check the number of TAGs in a FILE
# ================================================================================================ #

def count_the_number_of_tags(file_path, tag=FUNCTION_TAG):
    """ Receive a file and a TAG, and return the number of times the specific tag was found on the file
    :arg
        file_path = Path to the file
        tag = The tag to be check
    :return
        The number of times the tag was found, return -1 when there is an error regarding reading the file"""

    try:
        print("file to open for tags %s" % file_path)
        file_2_b_check = open(file_path, "rb")
        file_bytes = file_2_b_check.read()
        #tag_bytes = reduce(lambda x, y: x + chr(int("0x"+y, 16)), [""] + tag)
        tag_bytes = bytes.fromhex(' '.join(tag))
    except IOError as err:
        print("[!] There was an error opening the file")
        print("[!] Error message {}".format(err))
        print("[!] The test failed")
        return -1
    except TypeError as err:
        print("[!] Error when working with the tag")
        print("[!] Tag should be a list of bytes: i.e: TAG = ['00','C0','ff','ee']")
        print("[!] Error message {}".format(err))
        print("[!] The test failed")
        return -1

    re_tag = re.compile(tag_bytes)
    return len(re_tag.findall(file_bytes))


# endregion

# region Generate CI Report
# ================================================================================================ #
#                                        Generate CI Report
# ================================================================================================ #


def generate_full_ci_report(list_elf_cfi_ctx):
    for elf_cfi_ctx in list_elf_cfi_ctx:
        elf_name = elf_cfi_ctx.name
        num_of_function_should_have_tag = len(elf_cfi_ctx.func_that_should_have_tag)
        num_of_function_that_fail = 0
        test_result_list =[]
        for func_tag in elf_cfi_ctx.fucntions_tags:
            func_name = func_tag[0]
            func_has_tag = func_tag[1]
            func_should_have_tag = func_name in elf_cfi_ctx.func_that_should_have_tag
            if func_has_tag == func_should_have_tag:
                test_result = "True"
            else:
                if not func_has_tag == func_should_have_tag:
                    test_result= "False"
            num_of_function_that_fail += int(not test_result)
            if(str(test_result)=="False"):
                func_list=[func_name,func_has_tag,func_should_have_tag,test_result]
                test_result_list.append(func_list)
        if test_result_list:
            test_function_dict[elf_name] = test_result_list


def generate_ci_report(test_name, report_path, was_failure, test_total_time):
    """Generate a small test result so the test could be integrated into the ci
    save the file ad: <report_path>/<test_name>_TestResults.xml"""

    report_content = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<testsuite tests="1" name="" timestamp="TIME_STAMP" failures="WAS_FAILURE" errors="0" time="0">
    <testcase time="TEST_TIME" name="TEST_NAME" classname="RUN_TST">
        FAILURE_MESSAGE
        RESULT
        <system-out></system-out>
        <system-err></system-err>
        <domain></domain>
        <component></component>
        <subComponent></subComponent>
        <vmsClass></vmsClass>
        <category></category>
        <excludeFromReport>false</excludeFromReport>
    </testcase>
</testsuite>"""
    failures = 0
    failure_message = ""
    if was_failure:
        failure_message += "<failure>This test failed for at least one of those 3 reasons\n" \
                           "1) There was an use of the invalid TAG on the code. which is now part of the code policy" \
                           "that this byte sequence: [ f3 0f 1e fb ] is not allowed on the code\n" \
                           "2) The CFI instrumentation failed on some way (If there was changes on the Build" \
                           "system, you may have broken something) please check full report for more details" \
                           "\n If you only wrote code and reason #1 was not met, please contact the CFI owner" \
                           " </failure>"
    RESULT=""
    if was_failure:
        res = not bool(test_function_dict)
        if str(res) == "False":
            RESULT += '<results type="failed functions" description="all function that are in the master list: (fp_db.txt file) that should have a tag before the declaration but dont have" >\n'
            for key, value in test_function_dict.items():
                RESULT += f' <file_name name="{key}" test_status="failed">\n'
                for func in value:
                    RESULT += f'     <funcName name="{func[0]}" has_tag="{str(func[1])}" should_have_tag="{str(func[2])}" result="{func[3]}"/>\n'
                RESULT += " </file_name>\n"
            RESULT += '</results>\n'
        else:
            RESULT = ""
    else:
        RESULT = ""

    time_stamp = datetime.datetime.fromtimestamp(time.time()).strftime('%H:%M:%S  %Y-%m-%d')
    failures = 1 if was_failure == True else 0

    report_content = report_content.replace("TIME_STAMP", str(time_stamp))
    report_content = report_content.replace("WAS_FAILURE", str(failures))
    report_content = report_content.replace("TEST_TIME", str(test_total_time))
    report_content = report_content.replace("TEST_NAME", str(test_name))
    report_content = report_content.replace("FAILURE_MESSAGE", str(failure_message))
    report_content = report_content.replace("RESULT", str(RESULT))

    report_path = os.path.normpath(report_path)
    report_path = os.path.join(report_path, test_name + "_TestResults.xml")
    with open(report_path, "w") as report_file:
        report_file.write(report_content)

# endregion

# region Run all tests
# ================================================================================================ #
#                                            Run all test
# ================================================================================================ #

def runner(report_path):
    """Run all current tests - The check for the TAG and the instrumentation

    :return
        Return false if any of the tests failed"""

    # list that will contain the ctx for each process being analyzed
    list_all_elf_cfi_ctx = list()
    tag_check_path = os.path.join(report_path, "TAG_CHECK_RESULTS")
    tag_count_path = os.path.join(report_path, "TAG_COUNT_RESULT")
    cfi_ins_report_path = os.path.join(report_path, "CFI_INS_HTML_RESULTS")

    #report_should_have_tag_path = os.path.join(report_path, "function_that_should_have_tag.html")

    try:
        print("[*] Starting running CFI Analyzer")

        if platform.system() == 'Windows':
            # check for tools
            if not tools.check_tools(PATH_TOOLS):
                print("[!] Tools are missing, could not continue with the test - Test FAIL")
                return False

            # check if the folder with the elf files exists
            if not os.path.exists(PATH_ELF_FILES):
                print("[!] The path for the elf files does not exists")
                print("[!] The test fail - no file was analyzed")
                return False


        files_on_folder = os.listdir(PATH_ELF_FILES)
        elf_files_on_folder = [elf_files for elf_files in files_on_folder if elf_files.lower().endswith(".elf")]

        # check if at least one elf file was selected
        if not elf_files_on_folder:
            print("[!] There no Elf file to analyzed on path: %s - Test Fail" % PATH_ELF_FILES)
            return False


        # create ctx for each elf file that is going to be analyzed
        for file_name in elf_files_on_folder:
            elf_ctx = ElfCfiCtx(file_name)
            elf_ctx.elf_path = os.path.join(PATH_ELF_FILES, file_name)
            elf_ctx.dump_path = os.path.join(PATH_DUMP, file_name + ".dump")
            list_all_elf_cfi_ctx.append(elf_ctx)

        # read master tag file and populate the elf_ctx

        if not PATH_LIST_FUNCT_SHOULD_HAVE_TAG:
            print("[!] No master list was set, the test Fail.")
            return False

        if not PATH_LIST_FUNCT_SHOULD_HAVE_TAG.endswith("fp_db.txt"):
            print("[!] Path to your master file: ", PATH_LIST_FUNCT_SHOULD_HAVE_TAG)
            print("[!] The master list should be the fp_db.txt")
            print("[!] You file is not called fp_db.txt, the test Fail!.")
            return False

        if not os.path.exists(PATH_LIST_FUNCT_SHOULD_HAVE_TAG):
            print("[!] The file containing the name of the functions that should have tag does not exist")
            print("[!] File path %s" % PATH_LIST_FUNCT_SHOULD_HAVE_TAG)
            print("[!] The test fail")
            return False

        print("[*] Parsing master file.")

        if MASTER_LIST_PER_PROCESS:
            status = read_master_list_and_populate_elf_ctx_per_proccess(list_all_elf_cfi_ctx,
                                                                        PATH_LIST_FUNCT_SHOULD_HAVE_TAG)
            if not status:
                print("[!] Something went wrong when parsing the master file.")
        else:

            master_list = [f_name for f_name in open(PATH_LIST_FUNCT_SHOULD_HAVE_TAG, "r").read().split()
                           if not f_name.startswith(";")]
            master_list = [x for x in master_list if x not in TAG_LIST_OF_CORNER_CASE_NO_CHECK_NEEDED]

            status = read_master_list_and_populate_elf_ctx_with_all(list_all_elf_cfi_ctx, master_list)

            if not status:
                print("[!] Something went wrong when parsing the master file.")

        # create necessary path if necessary
        print("[-] Creating necessary paths")
        if not os.path.exists(tag_check_path):
            os.makedirs(tag_check_path)
        if not os.path.exists(cfi_ins_report_path):
            os.makedirs(cfi_ins_report_path)
        if not os.path.exists(tag_count_path):
            os.makedirs(tag_count_path)

        # start dissasembly the ELF files DO OBJ
        print("[-] Calling for Objdump")
        if not tools.generate_objdump_from_files(PATH_ELF_FILES, PATH_DUMP, PATH_TOOLS):
            print("[!] Some problem occurred when doing the objdump")
            return False

        # will containing the test results for each test:
        # (name_of_elf, result_for_tag, result_for_cfi_inst)
        test_result_list_of_tuple = []
        number_of_function_with_tag = 0

        tag_check_test_fail = False
        tag_count_test_fail = False
        cfi_intr_test_fail = False

        for elf_cfi_ctx in list_all_elf_cfi_ctx:

            print("[*]Processing file: %s" % elf_cfi_ctx.name)

            # run TAG check
            print("[-] Running the TAG-CHECK test")
            status = search_for_tags(elf_cfi_ctx, FUNCTION_TAG, IS_HW_CFI)

            if not status:
                print("[!] Some problem opening objdump files")
                return False


            # inc the tag counter for all functions (True = 1, False = 0 ... )
            elf_cfi_ctx.total_number_of_func_with_tag = reduce(lambda x, y: x + y,
                                                               [int(x[1]) for x in elf_cfi_ctx.fucntions_tags] + [0])

            number_of_function_with_tag += elf_cfi_ctx.total_number_of_func_with_tag

            # check the result of the tag test
            elf_cfi_ctx.tag_test_result = did_tag_test_pass(elf_cfi_ctx.fucntions_tags,
                                                            elf_cfi_ctx.func_that_should_have_tag)

            # check if the tag only appears before fucntion and not anywhere else

            print("[-] Running the TAG-COUNT test")
            num_of_times_tag_appear_in_elf = count_the_number_of_tags(elf_cfi_ctx.elf_path, FUNCTION_TAG)

            elf_cfi_ctx.tag_count_test_result = False
            # if the number is equal of the number of function with tag means that the tag only appears on as function
            # tag and in no other place
            if elf_cfi_ctx.total_number_of_func_with_tag == num_of_times_tag_appear_in_elf:
                elf_cfi_ctx.tag_count_test_result = True
            else:
                print("[!] Error at Process: %s" % elf_cfi_ctx.name)
                print("[!] The number of functions that has the tag is: #%s but the tag appears " \
                      "#%s times" % (elf_cfi_ctx.total_number_of_func_with_tag, num_of_times_tag_appear_in_elf))
                print("[!] The test fail")

            # run CFI_Instrumentation
            print("[-] Running the CFI-INSTRUMENTATION test")
            
            elf_cfi_ctx.list_of_ctx_fucn_cfi_inst_ctx_indirec_calls =\
                                      check_for_cfi_instrumentation(elf_cfi_ctx.dump_path)

            # check the result of cfi test
            elf_cfi_ctx.cfi_test_result = did_cfi_test_pass(elf_cfi_ctx.list_of_ctx_fucn_cfi_inst_ctx_indirec_calls)

            test_result_list_of_tuple.append((elf_cfi_ctx.name,
                                              elf_cfi_ctx.tag_test_result,
                                              elf_cfi_ctx.cfi_test_result,
                                              elf_cfi_ctx.tag_count_test_result))
            if not elf_cfi_ctx.ignored:
                if not elf_cfi_ctx.tag_test_result:
                    print("[!] Module: %s fail in TAG-CHECK TEST" % elf_cfi_ctx.name)
                    tag_check_test_fail = True
                if not elf_cfi_ctx.tag_count_test_result:
                    print("[!] Module: %s fail in TAG-COUNT TEST" % elf_cfi_ctx.name)
                    tag_count_test_fail = True
                if not elf_cfi_ctx.cfi_test_result:
                    print( "[!] Module: %s fail in INSTRUMENTATION TEST" % elf_cfi_ctx.name)
                    cfi_intr_test_fail = True

        # ToDO marker to new report generator
        # extract html to the report folder
        tool_zip = zipfile.ZipFile(os.path.join(PATH_TOOLS, "HTML.zip"))
        tool_zip.extractall(PATH_REPORT)
        tool_zip.close()

        #genrate report:
        generate_full_cfi_instrumentation_report(cfi_ins_report_path, list_all_elf_cfi_ctx)
        generate_full_tag_check_report(tag_check_path, list_all_elf_cfi_ctx)
        generate_full_tag_count_report(tag_count_path, list_all_elf_cfi_ctx)
        generate_index_page(PATH_REPORT,
                            not tag_check_test_fail,
                            not cfi_intr_test_fail,
                            not tag_count_test_fail,
                            )
        generate_full_ci_report(list_all_elf_cfi_ctx)

        if tag_check_test_fail or tag_count_test_fail or cfi_intr_test_fail:
            print("[!] The test Failed!!!")
            return False
        else:
            print("[!] The test Passed!!!")
            return True

    except IOError as err:
        print("[!] Error: %s" % err)
        return False
    except Exception as err:
        print("[!] Error: %s" % err)
        return False

# endregion

# region Arguments parsing


def cfi_arg_parser():

    global PATH_ELF_FILES
    global PATH_DUMP
    global PATH_REPORT
    global PATH_LIST_FUNCT_SHOULD_HAVE_TAG
    global IS_HW_CFI

    parser = argparse.ArgumentParser(description="This script generates an analysis result on the cfi status of elf files")
    parser.add_argument('elf_path', type=str,
                        help="Path to folder of elf files"
                             "\nIt is located in ROOT_OF_COMPILATION/Bin/"
                             "\n or at KIT/Intel_Internal/ELF/YOUR_SKU/IMAGE_TYPE/",
                        default=PATH_ELF_FILES)

    parser.add_argument('-dp', '--dump-path', type=str,
                        help="Path to folder that will/are stored all objdump files",
                        default=PATH_DUMP)

    parser.add_argument('-rp', '--report-path', type=str,
                        help="Path to create the report", default=PATH_REPORT)

    parser.add_argument('master_file', type=str,
                        help="Path to file containing the master file that contains the name of"
                             "all function that should have tag."
                             "\nThis file is generated at compiling time, and it is called fp_db.txt"
                             "\nIt is located in ROOT_OF_COMPILATION/fp_db.txt"
                             "\n or at KIT/Intel_Internal/Audit_Files/YOUR_SKU/IMAGE_TYPE/fp_db.txt",
                        default=PATH_LIST_FUNCT_SHOULD_HAVE_TAG)

    parser.add_argument('-p', "--project", type=str,
                        help="The project being test: (Default CNL)\n"
                             "List of projects: {}".format(', '.join(LIST_OF_PROJECTS)),
                             default="ICL")
    parser.add_argument('-dd', '--delete-dump',
                        help="Delete all dissasembly files generated by objdump", action='store_true')

    parser.add_argument('-qb', '--get-quickbuild-env-project',
                        help="Get project from environment variable, this flag is set to be used when running"
                             "with quickbuild, will check for the environment",
                        action='store_true')
    parser.add_argument('-sw', '--sw-cfi', 
                        help="Run test with sw cfi checks and not hw cfi", action='store_true')

    args = parser.parse_args()

    PATH_ELF_FILES = os.path.normpath(args.elf_path)
    PATH_DUMP = os.path.normpath(args.dump_path)
    PATH_REPORT = os.path.normpath(args.report_path)
    PATH_LIST_FUNCT_SHOULD_HAVE_TAG = os.path.normpath(args.master_file)
    IS_HW_CFI = not args.sw_cfi


    #check if project exists else throw error
    if not args.get_quickbuild_env_project and  \
        args.project.upper() in LIST_OF_PROJECTS:

        project = args.project.upper()
        print("[!] Testing project: %s" % project)
    elif args.get_quickbuild_env_project:
        with open(os.path.join(args.elf_path, "..", "CSE_CONF_Values.csv")) as f:
            for line in f:
                if "system,FOSTHI_ENABLED,NOT_SET,1" in line:
                    print("Not testing FOSTHI build")
                    exit(0)
        build_options = os.path.join(args.elf_path, "..", "build_options.txt")
        with open(build_options) as build_options_fd:
            for line in build_options_fd:
                if line.startswith("PROJ="):
                    project = line.split("=")[1].strip()

    else:
        if not args.get_quickbuild_env_project:
            project = args.project
        else:
            project = os.getenv(ENV_VAR_NAME, "NO ENVIRONMENT VAR: " + ENV_VAR_NAME + "WAS FOUND")

    if project not in LIST_OF_PROJECTS:
        print("[!] Project {} is not in the list of projects: {}".format(project, ",".join(LIST_OF_PROJECTS)))
        print("[!] The test fail")
        exit(1)

    if project in ["CML", "CML-Corp"] :
        IS_HW_CFI = False
        print("[!] CML: Checking for SW F-Cfi")

    return project

# ================================================================================================ #
# endregion

# region Main

def main():
    project = cfi_arg_parser()

    # we want to save the report even if the runner fails
    if not os.path.exists(PATH_REPORT):
        os.makedirs(PATH_REPORT)
        
    image_config = os.path.join("..", "..", "projects", project, "build", "image_config.txt")
    if not os.path.exists(image_config):
        print("[!] Project doesn't exist: %s" % projname)
        print("[!] The test fail!")
        exit(1)

    start_time = time.time()
    test_status = runner(PATH_REPORT)
    test_time = time.time() - start_time
    print("Test time: %s seconds" % test_time)

    generate_ci_report("CFI_CI_TEST", PATH_REPORT, not test_status, test_time)

    with open(image_config) as check_pv:
        pv = True
        for line in check_pv:
            if line.startswith("PV_DATE=None"):
                pv = False

    if not test_status and pv:
        if os.getenv('RELEASE_BUILD') == "1":
            send_email.SendErrorEmail(project, "Cfi")
        return 1

    return 0

if __name__ == "__main__":
    exit(main())

# endregion
