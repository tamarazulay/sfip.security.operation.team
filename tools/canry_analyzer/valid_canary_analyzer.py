""" Given a specific path with elf files, check and create a report
    for both uman and DevOps system that will
    check that complience with the RCR ot Xor_canary:
    1) Check that all Ring3 processe contains canary in all functions

Author: Yossef Itzchak Kuszer
"""

import re
import os,sys
import time
import argparse
import zipfile
import platform
# from sys import exit
from INCLUDE.xml_parser_n_canary_ds import *
from INCLUDE.report_generator import generate_full_report, \
                                     generate_elf_report, \
                                     generate_ci_report,\
                                     count_values_in_dic
from sec_check.canary_checker import runner as canary_scrub_checker

sendemail_path = os.path.join(os.getcwd(), '..', '..', 'tools', 'SendEmail')
sys.path.append(sendemail_path)
import send_email

#region Global Variables
# ============================================================================#
#                                       GLOBAL VARIABLES
# ============================================================================#

#Name off all canary functions, this could have a hardcoded value,
# but the user may be allowed
# to change via a command line
results_dict_xml = {}

XOR_CANARY_EPILOG_NAME = [
    "canary_epilog_xor_ret_4",
    "canary_epilog_xor_ret_8",
    "canary_epilog_xor_ret_12",
    "canary_epilog_xor_ret_16",
    "canary_epilog_xor_ret_20",
    "canary_epilog_xor_ret_24",
    "canary_epilog_xor_ret_28",
    "canary_epilog_xor_ret_generic"
]
# This is a workaround, since that in Ring0, the first function on the binary
# will be the the canary, and objdump will chose to use the __text symbol
# instead of the canary one, on Ring3 the __text symbol can never be called
# since is the procees prolog
XOR_CANARY_EPILOG_NAME += ["__text"]

XOR_CANARY_PROLOG_NAME = [
    "canary_prolog_xor_ret_4",
    "canary_prolog_xor_ret_8",
    "canary_prolog_xor_ret_12",
    "canary_prolog_xor_ret_16",
    "canary_prolog_xor_ret_20",
    "canary_prolog_xor_ret_24",
    "canary_prolog_xor_ret_28",
    "canary_prolog_xor_ret_generic"
]
STDLL_DANGERUS_FUNC = [
    "strncpy",
    "strncat",
    "strcpy",
    "strcat",
    "memset",
    "memmove",
    "memcpy",
    "mmio_write_long",
    "mmio_read_long",
    "mmio_write_short",
    "mmio_read_short",
    "mmio_write_byte",
    "mmio_read_byte",
    "mmio_read_block",
    "mmio_write_block"
]
LIST_OF_PROJECTS = [
    "CFL",
    "CNL",
    "WHL",
    "ICL",
    "LKF",
    "CML",
    "CMPV",
    "ATS",
    "ELG_CSC",
    "ELG_GSC",
    "MGR",
    "MTL_GSC",
    "PVC",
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
    "ARL_P",
    "LNL_M",
    "eaglestream",
    "LNL_GSC",
    "PTL_P",
    "PTL_GSC",
    "eaglestream",
    "NVL_S",
    "MVS",
    "GNR_WS"]

#ignored modules:
MODULES_IGNORE_LIST = [
    "OSTST.ELF",
    "ROM.ELF"
]

DOUBLE_EXIT_EXCEPTION_LST = [
    "memmove",
    "memmove_unprotected",
]


PATH_ROOT = os.path.dirname(os.path.abspath(__file__))
PATH_ELF_FILES = os.path.join(PATH_ROOT, "ELF")
PATH_TOOLS = os.path.join(PATH_ROOT, "TOOLS")
PATH_DUMP = os.path.join(PATH_ROOT, "DUMP")
PATH_REPORT = os.path.join(PATH_ROOT, "REPORTS")
XML_PATH = os.path.join(PATH_ROOT, "TestXml.xml")
PROJECT_BEING_TESTED = "ICL"
CANARY_WHITE_LIST = {}
CANARY_ALL = []
RUN_OBJDUMP = False
ENV_VAR_NAME = "CSME_PROJECT"
PERCENTAGE_STRONG_STRONG = 65
PERCENTAGE_GCC_INLINE = 0.1
VERSION = "v3.0.1"
#endregion

# region Help functions
# =============================================================================#
#                                         HELP-FUNCTIONS
# =============================================================================#

# generate a dictionary the count of each value in the dictionary
def count_values_in_dic(dictionary):
    """Return a dictionary with the count of the values from a dictionary
    Arguments: [1] The dictionary to be analyzed

    Return: A dictionary with the key: Value, data: #"""
    counts = dict()
    for _, value in dictionary.items():
        counts[value] = counts.get(value, 0) + 1

    return counts

# get all no types from
def get_no_type_from_elf(elf_file_path):
    """Return the list of all no NOTYPE on the elf from readelf"""

    no_type_list = list()
    if not os.path.isfile(elf_file_path):
        return list()
    
    # output the result to file output.txt, so we can read the result
    output_file_name = os.path.join(PATH_DUMP, "output_" +  elf_file_path.split(os.sep)[-1].split(".")[0] + ".txt" )
    if platform.system() == 'Linux':
        readelf = "readelf"
        grep = "grep"
    else:
        readelf = os.path.join(PATH_TOOLS, "readelf.exe")
        grep = os.path.join(PATH_TOOLS, "grep.exe")
    readelf_cmd = "{} -sW \"{}\"  | {}  NOTYPE >  {}".format(readelf,
                                                                 elf_file_path,
                                                                 grep,
                                                                 output_file_name)     
                                                                   
    os.system(readelf_cmd)

    with open(output_file_name, "r") as output_file:
        for line in output_file.readlines():
            splited_line = line.split()
            if len(splited_line) < 8:
                continue
            no_type_list.append(splited_line[7])
    return no_type_list

# do objdump off all files
def generate_objdump_from_files(path_elfs=PATH_ELF_FILES, path_to_dump_files=PATH_DUMP):
    """ Run objdump and generate a dump file for each ELF file on the forder
    files generate will have the same values as the original with but with the concancation
    of ".dump" at the end of the file

    Arguments: [1] The path to the folder containing all the ELF files
               [2] The path to save all the dump files

    Return: Bolean value, True if succeed
    """
    if platform.system() == 'Windows':
        if not os.path.exists(path_elfs) or \
           not os.path.exists(os.path.join(PATH_TOOLS, "objdump.exe")):
            return False
    
    if not os.path.exists(path_to_dump_files):
        os.makedirs(path_to_dump_files)

    print("[*] Preparing to objdump ELF files on the folder\n[*] Folder: %s" % PATH_ELF_FILES)
    print("[*] Files dump will be save in: %s" % (PATH_DUMP))

    files_on_folder = os.listdir(path_elfs)
    elf_files_on_folder = [elf_files for elf_files in files_on_folder if elf_files.lower().endswith(".elf")]

    print("[*] List of files found")
    for elf_file in elf_files_on_folder:
        print("[-] " + elf_file)

    print("[*] Starting the objdump...")
    if platform.system() == 'Linux':
        objdump = "objdump"
    else:
        objdump = os.path.join(PATH_TOOLS, "objdump.exe")

    for elf_file in elf_files_on_folder:
        # create objdump command
        objdump_command = "{}  -d  {}  > {}".format(objdump,
                                                    os.path.join(PATH_ELF_FILES, elf_file),
                                                    os.path.join(PATH_DUMP, elf_file + ".dump"))

        print("[-] Creating objdump of file: %s" % (elf_file))
        if os.system(objdump_command):
            print("[!] Something fail on the current command\n[!] Command: %s" % (objdump_command))
            return False

    print("[*] All files were dumped succesfuly !!!")
    return True


# check if the environment has the necessary tools
def check_tools(tools_path):
    """ Check if there is all the necessary tools """

    print("[*] Checking for tools...")
    objdump = os.path.join(tools_path, "objdump.exe")
    grep = os.path.join(tools_path, "grep.exe")
    readelf = os.path.join(tools_path, "readelf.exe")
    html = os.path.join(tools_path, "HTML.zip")

    if os.path.exists(tools_path) \
       and os.path.isfile(objdump) \
       and os.path.isfile(grep) \
       and os.path.isfile(readelf) \
       and os.path.isfile(html):
        print("[-] All files were found")
        return True


    tools_zip = os.path.join(tools_path, "TOOLS.zip")
    if not os.path.isfile(tools_zip):
        print("[!] There are missing tools")
        return False

    print("[-] Extracting tools...")
    tool_zip = zipfile.ZipFile(tools_zip)
    tool_zip.extractall(tools_path)
    tool_zip.close()

    if not os.path.isfile(grep):
        print("[!] There are missing tools")
        return False

    if not os.path.isfile(objdump):
        print("[!] There are missing tools")
        return False

    if not os.path.isfile(readelf):
        print("[!] There are missing tools")
        return False

    print("[-] All files were found")
    return True


#print global path variables
def print_global_path():
    print("[*] PATH_ROOT: %s" % (PATH_ROOT))
    print("[*] PATH_ELF_FILES: %s" % (PATH_ELF_FILES))
    print("[*] PATH_DUMP: %s" % (PATH_DUMP))
    print("[*] PATH_REPORT: %s" % (PATH_REPORT))
    print("[*] PATH_TOOLS: %s" % (PATH_TOOLS))

#endregion

#region Arguments Parsing
# ================================================================================================#
#                                       Arguments Parsing
# ================================================================================================#

#argparser
parser = argparse.ArgumentParser(description="This script generates an analysis result on the canary status of elf files" + \
                                              "The ELF to be anylized shoud be added to XML - See the example and you will understand the magic :D ")
parser.add_argument('elf_path', type=str, help="Path to folder of elf files", default=PATH_ELF_FILES)
parser.add_argument('-p', "--project", type=str, help="The project being test. (Default ICL)"
                    "List of projects: {}".format(', '.join(LIST_OF_PROJECTS)), default="MTL")
parser.add_argument('-dp', '--dump-path', type=str, help="Path to folder that will/are stored all objdump files", default=PATH_DUMP)
parser.add_argument('-rp', '--report-path', type=str, help="Path to create the report", default=PATH_REPORT)
#parser.add_argument('-cf', '--config-path', type=str, help="Path to XML config file", default=XML_PATH)
parser.add_argument('-dd', '--delete-dump', help="Delete all disassembly files generated by objdump", action='store_true')
parser.add_argument('-uv', '--use-version', type=str, help="choose what canary version will to check: (OLD = XOR-Canary | 24 = XOR-Canary + Shift 8) Default 24", default="24")
parser.add_argument('-qb', '--get-quickbuild-env-project', help="Get project from environment variable, this flag is set to be used when running with quickbuild, will check for the"
                    "environment ", action='store_true')
parser.add_argument('-targetzipfilename','--targetzipfile', type=str, default="")

args = parser.parse_args()
PATH_ELF_FILES = args.elf_path
PATH_DUMP = args.dump_path
PATH_REPORT = args.report_path
DELETE_DUMP = args.delete_dump
USE_ENVIRONMENT_TO_GET_PROJECT = args.get_quickbuild_env_project
IS_CANARY_WITH_SHIFT_N_24_BIT = True if args.use_version == "24" else False

analyzer_root = os.path.dirname(__file__)

if USE_ENVIRONMENT_TO_GET_PROJECT:
    with open(os.path.join(args.elf_path, "..", "CSE_CONF_Values.csv")) as f:
        for line in f:
            if "system,FOSTHI_ENABLED,NOT_SET,1" in line:
                print("Not testing FOSTHI build")
                exit(0)
    with open(os.path.join(args.elf_path, "..", "build_options.txt")) as f:
        for line in f:
            if line.startswith("PROJ="):
                PROJECT_BEING_TESTED = line.split("=")[1].strip()

elif not USE_ENVIRONMENT_TO_GET_PROJECT:
    PROJECT_BEING_TESTED = args.project.upper()
    
config_dir = os.path.join(analyzer_root, "CONFIG_FILES")
if PROJECT_BEING_TESTED in ["CNL", "CFL", "WHL"]:
    XML_PATH = os.path.join(config_dir, "CFL_CNL_WHL.xml")
#This was removed from the exception since implementation on lkf was complete
#elif PROJECT_BEING_TESTED in ["LKF"]: # exceptions for stdll all (strong-strong)
#    XML_PATH = os.path.join(analyzer_root, "./CONFIG_FILES/ICL_LKF_CML_MEHLOW_NOT_STDLL_ALL.xml")
elif PROJECT_BEING_TESTED in ["LKF"]:
    XML_PATH = os.path.join(config_dir, "LKF_GASKET_WA.xml")
elif PROJECT_BEING_TESTED in ["ICL", "CML", "MEHLOW", "JSL", "CMPV"]:
    XML_PATH = os.path.join(config_dir, "ICL_LKF_CML_MEHLOW.xml")
else:
    XML_PATH = os.path.join(config_dir, "CANARY_SCRUBBING_FROM_TGL.xml")   
    
        

print("[!] Testing project: %s" % PROJECT_BEING_TESTED)
print("[!] Config file: %s" % XML_PATH)


# ================================================================================================ #

#add a list of functions  and a dictionary with the function as key to set their values to "WHITE-LIST"
def set_dic_value_to_val(dictionary, list_of_keys, val):
    """Receive a dictionar and a list, and add the str "WHITE-LIST" as the value of all keys
    send as arguments

    Arguments: [1] dictionary to be changed
               [2] the list of keys to changed to white list

    Return: A dictionary with the changes
    """
    for key in list_of_keys:
        if key in dictionary:
            dictionary[key] = val
    return dictionary

# ================================================================================================ #
#endregion

#region Check for Canary
# ================================================================================================ #
#                                           Check for Canary
# ================================================================================================ #
def generate_ci_message_report(module_name, module_dic_canary_of_functions, module_test_result):
#regien
    result_dict = {}
    if module_test_result == False:
        for func_name_and_canary_type in module_dic_canary_of_functions.items():
            funct_name = func_name_and_canary_type[0]
            canary_type = func_name_and_canary_type[1]
            result_dict[funct_name] = canary_type
        results_dict_xml[module_name] = result_dict
# endregion


#generate an html report for a single file
def generate_html_report(result_dict,
                         report_name="Test_Result_0",
                         report_description="no description",
                         html_path="result.html"):
    """ Generate an HTML with the values of the dictionary

    Arguments: [1] A dictionary containing some str key, and some bolean data
               [2- Optional] The name of report name
               [3- Optional] The description of report name
               [4- Optional] The path to save the html

    Return: None
    """

    html_page = "<html><head><title>%s</title><body><h1>Result of:%s</h1>" % (report_name, report_name)
    html_page += "<h3>%s</h3><h4>There was %s entries on total:</h4>" % (report_description, len(result_dict))

    #print the quantity of each type of entry
    html_page += "<table border=\"1\"><tr><th>Result</th><th>Quantity</th></tr>"

    statistics = count_values_in_dic(result_dict)
    for key, data in statistics.items():
        html_page += "<tr><td>%s</td><td>%s</td></tr>" % (key, data)

    html_page += "</table></br>"

    #list all entries
    html_page += "<table border=\"1\"><tr><th>Value</th><th>Result</th></tr>"
    for key, data in result_dict.items():
        html_page += "<tr><td>%s</td><td>%s</td></tr>" % (key, data)

    html_page += "</table></body></html>"

    with open(html_path, "w") as html_file:
        html_file.write(html_page)

#generate html report for files, it will run all the function and generate a full report
def generate_html_full_report(full_report_path=PATH_REPORT,
                              elf_file_path=PATH_ELF_FILES,
                              do_objdump=False,
                              objdumps_path=PATH_DUMP):
    """ Generate an full HTML report off the analysis of all elf file in the folder sened as argum:

    Arguments: [1] The path to save the reports
            [2] The path to all elf files
            [3] ToDo- white list fuctions
            [4] ToDo- Type of function
            [5] If generates objdump, if the answer is false next argument before is ignored
            [6] The path to save all objdumps

    Return: None
    """
    status = True
    try:

        print("[*] Starting to generate a full report in HTML")

        index_page = "<html><head><title>Full Report</title><head><body><h1>Result of all tests</h1>"
        index_page = "<h4>Observation: NOTYPE are <b>NOT</b> functions but are in the elf file anyway, so they do not need a canary and will be ignored, they are still on the report for debbuging motives</h4>"
        index_page += "<table border=\"1\"><tr><th>File Name</th><th>Test Status</th><th>Canary configuration</th><th># of functions</th><th>Types of Canaries found + white-lists</th><th>Link</th></tr>"

        if do_objdump:
            generate_objdump_from_files(elf_file_path, objdumps_path)

        index_page_path = os.path.join(full_report_path, "index.html")
        all_report_path = os.path.join(full_report_path, "HTML_RESULTS")

        if not os.path.exists(all_report_path):
            os.makedirs(all_report_path)

        files_on_folder = os.listdir(elf_file_path)
        elf_files_on_folder = [elf_files for elf_files in files_on_folder if elf_files.lower().endswith(".elf")]


        #for each elf file do an analyzis. dumm the analysys and generate the html file and add the result to the index file
        for elf_file in elf_files_on_folder:

            file_to_analyze_path = os.path.join(objdumps_path, elf_file + ".dump")
            with open(file_to_analyze_path, "r") as elf_dump_file:

                elf_objdump = elf_dump_file.read()
                canary_result = scan_for_canary(elf_objdump)

                #Run white list filter
                canary_result = set_dic_value_to_val(canary_result, CANARY_WHITE_LIST.get(elf_file.lower(), {}), "WHITE-LIST")


                generate_html_report(canary_result,
                                     html_path=os.path.join(all_report_path, elf_file + ".html"),
                                     report_name=elf_file,
                                     report_description="")

                print("[-] Done generating: HTML_RESULTS%s%s.html" % (os.path.sep, elf_file))

                #generate the result and link into the index page

                #stores the result of the analizys
                analyzis_fail = False

                #Check if the canary shoud be considered all, and it's not :P
                if elf_file in CANARY_ALL:
                    canary_count = count_values_in_dic(canary_result)
                    if None in canary_count or "GCC-INLINE" in canary_count or "GCC-WITH-CANARY-SCRUB" in canary_count:
                        analyzis_fail = True
                        status = False


                test_result = "<td style=\"background-color:red;color:white\">Fail</td>" if analyzis_fail else "<td style=\"background-color:green;color:white\">Passed</td>"
                canary_config = "ALL" if elf_file in CANARY_ALL else "STRONG"
                canary_count_str = ""
                for key, data in count_values_in_dic(canary_result).items():
                    canary_count_str += " | " + str(key) + ":" + str(data) + " | "
                index_page += "<tr><td>%s</td>%s<td>%s</td><td>%d</td><td>%s</td>" % (elf_file, test_result, canary_config, len(canary_result), canary_count_str)
                index_page += "<td><a href=\"HTML_RESULTS\\%s.html\">Open full report</a></td></tr>" % (elf_file)

        #Generate index page
        for elf_file in elf_files_on_folder:
            with open(index_page_path, "w+") as html_file:
                html_file.write(index_page)

        #Footer
        index_page += ""
        print("[-] Done generation: index.html")
        print("[*] Done with report\n[*] Report was created at %s" % (PATH_REPORT))

    except IOError as err:
        print("[!] Error: %s" % err)
        status = False
    except Exception as err:
        print("[!] Error: %s" % err)
        status = False
    finally:
        return status


#depricated
def scan_for_xor_canary(objdump):
    """
    Scan objdump and return witch function has xor_canary and witch doesn't

    Argument: String that contains an objdump -d of an elf file

    Return: Dictionary with the name of all function with the values:
        True: if the function has a xor_canary
        False: if the function don't have a xor_canary

    """

    #regex definition
    # 1) function_definition = search for function definition, and group the function name
    # 2) fucntion_call = search for any function call, and group the function name beign call
    re_function_definition = re.compile(r"[0-9a-fA-F]{8}[ ][<]([a-zA-Z0-9\_]*)[>][:]")
    re_fucntion_call = re.compile(r"call[ ]*[0-9a-fA-F]*[ ]*[<]([a-zA-Z0-9\_]*)[>]")

    result_dict = dict()
    curr_funtion = ""
    epilog_found = False


    for line in objdump.splitlines():

        func_def = re_function_definition.search(line)
        func_call = re_fucntion_call.search(line)

        #Found a new function
        if func_def:

            #log the last function found (if is not the 1st one)
            if curr_funtion != '':
                result_dict[curr_funtion] = epilog_found

            #set new function as current and epilog to false to restart the search
            curr_funtion = func_def.group(1)
            epilog_found = False

        elif func_call:

            #if the epilog was already found
            if epilog_found:
                continue

            if func_call.group(1) in XOR_CANARY_EPILOG_NAME:
                epilog_found = True

    #the last function
    result_dict[curr_funtion] = epilog_found

    return result_dict
    
def get_ret_canary_type(lines, stack_fail_address, is_double_frame):
    """
    Function checks if the type of canary based on inputed lines. (see options for canary type below).

    Argument: String that contains an a section from an objdump -d of an elf file

    Return: type of canary based on inputed lines:
        GCC-INLINE:             if the function has a gcc_canary INLINE without scrubbing the canary
        GCC-WITH-CANARY-SCRUB:  if the function has a gcc_canary INLINE and does canary scrubbing
        XOR-INLINE:             if the function has a xor_canary INLINE
        XOR-DOUBLE-FRAME:       if the function has a xor canary in a double frame scenario
        None:                   none of the above

    """
    #detect xor canary inline that use registers to save the calculated canary value
    re_xor_inline_no_stack = re.compile(r"xor[ a-f0-9x]*,%[a-z]{3}\s.*xor[ ]*(0x4|4)\(%[a-z]{3}\),%[a-z]{3}\s.*j[a-z]{1,2}[ ]*([a-zA-Z0-9]*) <[\.\_\+a-zA-Z0-9]*>\s(.*(mov|lea|pop).*\s)*(.*leave\s*)?.*ret")

    #detect xor inline that removes the value from the registers after it finish - (old - is in for compatibility mode,new fw versions should use the next one)
    re_xor_inline_with_remove = re.compile(r"xor[ a-f0-9x]*,%[a-z]{3}\s.*movl[ ]*\$0x0.*\s.*xor[ ]*(0x4|4)\(%[a-z]{3}\),%[a-z]{3}\s.*j[a-z]{1,2}[ ]*([a-zA-Z0-9]*) <[\.\_\+a-zA-Z0-9]*>\s(.*(mov|lea|pop).*\s)*(.*leave\s*)?.*ret")

    # detect xor inline that removes the value from the registers after it finish - and shift the canary value by a byte to impede any string read functions to read the canary by mistake (there is a null terminator before)
    re_xor_inline_with_removing_n_shift_8 = re.compile(r"mov\s*0x[a-z0-9]*,%[a-z]{3}\s.*xor.*\s.*shl[ ]*\$0x8.*\s.*xor[ ]*%[a-z]{3},[\-0-9a-fA-Fx]*(%[a-z]{3}|\(%[a-z]{3}\))\s.*j[a-z]{1,2}[ ]*([a-zA-Z0-9]*) <[\.\_\+a-zA-Z0-9]*>\s(.*(mov|lea|pop).*\s)*.*leave\s*.*ret(.*(mov|lea|pop).*\s)*(.*leave\s*)?.*ret")
		
    # detect xor canary in a case of double frame
    re_epilog_xor_double_frame = re.compile(r"mov\s*0x[a-z0-9]*,(%[a-z]{3})\s.*xor.*,\1\s.*shl[ ]*\$0x8,\1\s.*xor[ ]*[-x0-9a-fA-F]*\(%ebp\),[\-0-9a-fA-Fx]*\1\s.*j[a-z]{1,2}[ ]*([a-zA-Z0-9]*) <[\.\_\+a-zA-Z0-9]*>\s(.*(mov|lea|pop).*\s)*(.*leave\s*)?.*ret")
	
    # detect canary scrubbing - removing canary from stack
    re_canary_scrubbing = re.compile(r"mov\s*(0x[a-z0-9]*|\(%[a-z]{3}\)),%([a-z]{3})\s.*xor\s*%\2\,(-0x[a-z0-9]*\(%ebp\)|(0x[a-z0-9]*)?\(%esp\))(\s.*)((mov.*\s(.*([0-9a-z][0-9a-z] )*\s*)?.*)|(pop.*\s.*)|(lea.*\s.*))*((je|jne)\s*([a-z0-9]*).*\s.*[\s\S]*)(.*(mov|lea|pop).*\s)*(.*leave\s*)?.*ret")

    re_gcc_inline = re.compile(r"mov\s*-0x[a-z0-9]*\(%ebp\),(%[a-z]*)\s*.*xor\s*(0x[0-9a-z]*|(0x[a-z0-9]*)?\(%[a-z]*\)),\1\s*.*((mov.*\s(.*([0-9a-z][0-9a-z] )*\s*)?.*)|(pop.*\s.*)|(lea.*\s.*))*((je|jne)\s*([a-z0-9]*).*\s.*[\s\S]*)(.*(mov|lea|pop).*\s)*(.*leave\s*)?.*ret")
    xor_inline_no_stack = re_xor_inline_no_stack.search(lines)
    xor_inline_with_remove = re_xor_inline_with_remove.search(lines)
    xor_inline_with_remove_n_shift = re_xor_inline_with_removing_n_shift_8.search(lines)
    xor_double_frame = re_epilog_xor_double_frame.search(lines)
    canary_scrubbing = re_canary_scrubbing.search(lines)  
    gcc_inline = re_gcc_inline.search(lines)
	
    if IS_CANARY_WITH_SHIFT_N_24_BIT and xor_inline_with_remove_n_shift:
        #only set canary as true if new mode is available
        jump_func_group = re_xor_inline_with_removing_n_shift_8.groups - 3
        if stack_fail_address == xor_inline_with_remove_n_shift.group(jump_func_group):
            return "XOR-INLINE"
    if xor_inline_no_stack or xor_inline_with_remove:
        jump_func_group = re_xor_inline_with_remove.groups - 3
        if stack_fail_address == xor_inline_with_remove.group(jump_func_group):
            return "XOR-INLINE"
    if is_double_frame and xor_double_frame:
        jump_func_group = re_epilog_xor_double_frame.groups -3
        if stack_fail_address == xor_double_frame.group(jump_func_group):
            return "XOR-DOUBLE-FRAME"
    if canary_scrubbing: 
        jump_func_group = re_canary_scrubbing.groups - 3
        if stack_fail_address == canary_scrubbing.group(jump_func_group):
            return "GCC-WITH-CANARY-SCRUB"
    if gcc_inline:
        jump_func_group = re_gcc_inline.groups - 3
        if stack_fail_address == gcc_inline.group(jump_func_group):
            return "GCC-INLINE"

    return None
	
def get_canary_type(lines, is_double_frame):
    """
    Function checks if the type of canary based on inputed lines. (see options for canary type below).

    Argument: String that contains an a section from an objdump -d of an elf file

    Return: type of canary based on inputed lines:
        GCC-WITH-CANARY-SCRUB:  if the function has a gcc_canary INLINE and does canary scrubbing
        XOR-INLINE:             if the function has a xor_canary INLINE
        XOR-DOUBLE-FRAME:       if the function has a xor canary in a double frame scenario
        None:                   none of the above

    """
    #detect xor canary inline that use registers to save the calculated canary value
    re_xor_inline_no_stack = re.compile(r"xor[ a-f0-9x]*,%[a-z]{3}\s.*xor[ ]*(0x4|4)\(%[a-z]{3}\),%[a-z]{3}\s.*j[a-z]{1,2}[ ]*[a-zA-Z0-9]* <[\.\_\+a-zA-Z0-9]*>\s.*call[ ]*[a-zA-Z0-9\_]* <__stack_chk_fail>")

    #detect xor inline that removes the value from the registers after it finish - (old - is in for compatibility mode,new fw versions should use the next one)
    re_xor_inline_with_remove = re.compile(r"xor[ a-f0-9x]*,%[a-z]{3}\s.*movl[ ]*\$0x0.*\s.*xor[ ]*(0x4|4)\(%[a-z]{3}\),%[a-z]{3}\s.*j[a-z]{1,2}[ ]*[a-zA-Z0-9]* <[\.\_\+a-zA-Z0-9]*>\s.*call[ ]*[a-zA-Z0-9\_]* <__stack_chk_fail>")

    # detect xor inline that removes the value from the registers after it finish - and shift the canary value by a byte to impede any string read functions to read the canary by mistake (there is a null terminator before)
    re_xor_inline_with_removing_n_shift_8 = re.compile(r"mov\s*0x[a-z0-9]*,%[a-z]{3}\s.*xor.*\s.*shl[ ]*\$0x8.*\s.*xor[ ]*%[a-z]{3},[\-0-9a-fA-Fx]*(%[a-z]{3}|\(%[a-z]{3}\))\s.*j[a-z]{1,2}[ ]*[a-zA-Z0-9]* <[\.\_\+a-zA-Z0-9]*>\s.*call[ ]*[a-zA-Z0-9\_]* <__stack_chk_fail>")
		
    # detect xor canary in a case of double frame
    re_epilog_xor_double_frame = re.compile(r"mov\s*0x[a-z0-9]*,(%[a-z]{3})\s.*xor.*,\1\s.*shl[ ]*\$0x8,\1\s.*xor[ ]*[-x0-9a-fA-F]*\(%ebp\),[\-0-9a-fA-Fx]*\1\s.*j[a-z]{1,2}[ ]*[a-zA-Z0-9]* <[\.\_\+a-zA-Z0-9]*>\s.*call[ ]*[a-zA-Z0-9\_]* <__stack_chk_fail>")
	
    # detect canary scrubbing - removing canary from stack
    re_canary_scrubbing = re.compile(r"mov\s*(0x[a-z0-9]*|\(%[a-z]{3}\)),%([a-z]{3})\s.*xor\s*%\2\,(-0x[a-z0-9]*\(%ebp\)|(0x[a-z0-9]*)?\(%esp\))(\s.*)((mov.*\s(.*([0-9a-z][0-9a-z] )*\s*)?.*)|(pop.*\s.*)|(lea.*\s.*))*(je\s*[a-z0-9]*.*\s.*|jne\s*[a-z0-9]*.*\s.*[\s\S]*)call\s*[a-z0-9]* <__stack_chk_fail>")

    xor_inline_no_stack = re_xor_inline_no_stack.search(lines)
    xor_inline_with_remove = re_xor_inline_with_remove.search(lines)
    xor_inline_with_remove_n_shift = re_xor_inline_with_removing_n_shift_8.search(lines)
    xor_double_frame = re_epilog_xor_double_frame.search(lines)
    canary_scrubbing = re_canary_scrubbing.search(lines)
    
    if IS_CANARY_WITH_SHIFT_N_24_BIT and xor_inline_with_remove_n_shift:
        #only set canary as true if new mode is available
        return "XOR-INLINE"
    if xor_inline_no_stack or xor_inline_with_remove:
        return "XOR-INLINE"
    if is_double_frame and xor_double_frame:
        return "XOR-DOUBLE-FRAME"
    if canary_scrubbing:
        return "GCC-WITH-CANARY-SCRUB"
    return None

def jmp_based_scan_for_canary(objdump_lines, start_index, end_index, call_line_num, is_double_frame):
    """
    Scan a function that contains a jmp right before the call to __stack_chk_fail in objdump and return the type of canary it has. 
    This is checked based on jump to address starting from the line containing the call to __stack_chk_fail.

    Argument: 
        objdump_lines:   String that contains an objdump -d of an elf file
        start_index:     the beginning of the function in objdump file
        end_index:       the line number of the call in objdump file
        call_line_num:   the objdump line number for the call to __stack_chk_fail. (The line number inside the objdump).
        is_double_frame: true if function contains double frame.

    Return: Dictionary with the name of all function with the values:
        GCC-INLINE:             if the function has a gcc_canary INLINE
        GCC-WITH-CANARY-SCRUB:  if the function has a gcc_canary INLINE and does canary scrubbing
        XOR-INLINE:             if the function has a xor_canary INLINE
        XOR-CALL:               if the function has a xor_canary CALLING
        ERROR:                  if the function canary doesn't make sense
        None:                   if the function don't have a gcc_canary

    """
    # idetifies a jump instruction. This is used in the jump before call scenario.
    re_jmp_identifier = re.compile(r"\s(jmp|jne|je)\s*([0-9a-z]*).*")
    
    epilog_found = None
    for line_num in range(start_index+1, end_index):
        jump_instruction =  re_jmp_identifier.search(objdump_lines[line_num])
        if jump_instruction:
           jump_type = jump_instruction.group(1)
           jump_address = int(jump_instruction.group(2),16)
           if jump_address >= call_line_num:
                if jump_address <= (call_line_num + 5) and (line_num - 5) >= start_index:
                    lines = ""
                    end = line_num+1
                    if jump_type == "jmp":
                        end = end - 1                                    
                    for i in range(line_num - 4,end):
                        lines += objdump_lines[i] + "\n"
                    lines += "call   17c9 <__stack_chk_fail>\n"
                    tmp_epilog_found = get_canary_type(lines, is_double_frame)
                    if tmp_epilog_found != None and (epilog_found == None or epilog_found == tmp_epilog_found):
                        epilog_found = tmp_epilog_found
                    elif tmp_epilog_found == None and epilog_found == None:
                        epilog_found = None
                        break 
                    else:
                        print("ERROR, first: %s, second = %s" %(epilog_found,tmp_epilog_found))
                        epilog_found = "ERROR"
                        break
                else:
                    epilog_found = "GCC-INLINE"
                    break
    return epilog_found


#check and return a dictionary with the canary
def scan_for_canary(objdump):
    """
    Scan objdump and return witch function has the what type of canary and witch doesn't

    Argument: String that contains an objdump -d of an elf file

    Return: Dictionary with the name of all function with the values:
        GCC-INLINE:             if the function has a gcc_canary INLINE
        GCC-WITH-CANARY-SCRUB:  if the function has a gcc_canary INLINE and does canary scrubbing
        XOR-INLINE:             if the function has a xor_canary INLINE
        XOR-CALL:               if the function has a xor_canary CALLING
        ERROR:                  if the function canary doesn't make sense
        None:                   if the function don't have a gcc_canary

    """
    #regex definition
    # 1) re_function_definition = search for function definition, and group the function name
    # 2) re_fucntion_call = search for any function call, and group the function name beign call
    # 3) re_cfi_intrumentation = search for cfi instrumentation
    # 4) re_return = find any returns in function
    # 4) re_xor_double_frame_identifier = identifies xor canary when function has a double frame.
    # 5) re_jmp_before_canary_fail = finds a call to __stack_chk_fail that has a jump right before it. This case needs special treatment.

    # find the start of a function definition
    re_function_definition = re.compile(r"[0-9a-fA-F]{8}[ ][<]([a-zA-Z0-9\_][a-zA-Z0-9\_\.]*)[>][:]")

    # find a funtion call
    re_fucntion_call = re.compile(r"([0-9a-z]*):.*call[ ]*[0-9a-fA-F]*[ ]*[<]([a-zA-Z0-9\_][a-zA-Z0-9\_\.]*)[>]")

    #re_inline_canary_fail = re.compile(r"call[ ]*[0-9a-fA-F]*[ ]*[<]__stack_chk_fail[>]")
    #re_gcc_inline = re.compile(r"xor[ ]*0x9000,%[a-z]{3}\s.*j[a-z]{1,2}[ ]*[a-zA-Z0-9]* <[\.\_\+a-zA-Z0-9]*>\s.*call[ ]*[a-zA-Z0-9\_]* <__stack_chk_fail>")
    #check for the cfi instrumentation, currently the cfi instrumentation uses the same symbol as the canary, so we need to check for false negatives

    # the cfi instrumentation ( check only if the cmp with the TAG exists, this should be enought, we do not want changes on cfi to crash our tests
    re_cfi_intrumentation = re.compile(r".*cmp\s*(\$0xfb1e0ff2),(%[a-z]{3})\n."
                                       r"*\n."
                                       r"*(<__stack_chk_fail>)\n")
    # find a return                                    
    re_return = re.compile(r":\s*c3\s*ret")
    
    # identifies xor canary when function has a double frame.
    re_xor_double_frame_identifier	= re.compile(r"leal?\s*(0x4|4|0x8|8)\(%esp\),%([a-z]{3})\s.*andl?\s*\$[\-a-f0-9x]+,%esp\s.*pushl?\s*-(0x4|4)\(%\2\)")	
    no_return_function_call = r"call.*(UnrecoverableError|Locked_HandleRuntimeError|Locked_NoReturn_KernelRuntimeError|RbePunitTapMasteringReqHandler|RbePmGenerateTransition)>"
    
    # finds a call to __stack_chk_fail that has a jump right before it. This case needs special treatment.
    re_jmp_before_canary_fail = re.compile(r"jmp[ ]*[0-9a-fA-F].*\s*(.*" + no_return_function_call + r".*\s*)*.*call[ ]*[a-zA-Z0-9\_]* <__stack_chk_fail>")
    re_no_return_func_call = re.compile(no_return_function_call)
    
    re_jmp_identifier = re.compile(r"\sjmp\s*([0-9a-z]+).*")
    
    double_frame_numer_of_lines = 4
    is_double_frame = False

    result_dict_prolog = dict()
    result_dict_epilog = dict()
    curr_funtion = ""
    epilog_found = None
    prolog_found = None
    prolog_type  = None
    ret_lst = []
    jmp_lst = []
    start_func_line = 0

    #separade the objdump into lines so we can have access to all lines
    objdump_lines = objdump.splitlines()
    len_objdump = len(objdump_lines)
    for line_index in range(0, len_objdump):

        func_def = re_function_definition.search(objdump_lines[line_index])

        #is the new line a new function? if yes save last function and proced
        if func_def:
            start_func_line = line_index
            #log the last function found (if is not the 1st one)
            if curr_funtion != "":
                result_dict_epilog[curr_funtion] = epilog_found
                result_dict_prolog[curr_funtion] = prolog_found
            #set new function as current and epilog/prolog to false to restart the search
            curr_funtion = func_def.group(1)
            epilog_found = None
            prolog_found = None
            prolog_type = None
            ret_lst = []
            jmp_lst = []
            start_lines = ""
            #adding 1 just in case of an additional "push" before the double frame prolog in order to save register used.
            if line_index + double_frame_numer_of_lines < len_objdump:
                for ijk in range(double_frame_numer_of_lines + 1):
                    start_lines += objdump_lines[ijk + line_index]
                if line_index + double_frame_numer_of_lines + 1 < len_objdump:
                    start_lines += objdump_lines[double_frame_numer_of_lines + 1 + line_index]
                double_frame = re_xor_double_frame_identifier.search(start_lines)
            if double_frame:
                is_double_frame = True
            continue
        return_line = re_return.search(objdump_lines[line_index])
        jmp_in_line = re_jmp_identifier.search(objdump_lines[line_index])
        if return_line:
            ret_lst.append(line_index)
        elif jmp_in_line:
            jmp_lst.append(line_index)
                
        func_call = re_fucntion_call.search(objdump_lines[line_index])

        #if we reach a function call, we need to check if the function call is a canary call
        if func_call:
            func_being_called = func_call.group(2)
            func_address = func_call.group(1)


            #check if is any of the XOR_CANARY_PROLOG
            if func_being_called in XOR_CANARY_PROLOG_NAME:
                prolog_found = "XOR-CALL"
                prolog_type = func_being_called.split("_")[-1]
                continue
                
                
            #check if is any of the XOR_CANARY_EPILOG
            if func_being_called in XOR_CANARY_EPILOG_NAME:
                epilog_found = "XOR-CALL"
                if prolog_found:
                   if ("text" in func_being_called and prolog_type != "4") or ( prolog_type != func_being_called.split("_")[-1]) :
                       epilog_found = "ERROR" 
                continue


            #if the epilog was already found*************************************************
            
            
            #if epilog_found is not None:
             #   continue

            #check for GCC and XOR_INLINE EPILOG
            #take last 7 lines and
            num_of_lines = 7

            #there is a case in which you need more than 7 lines.
            if "__stack_chk_fail" == func_being_called and line_index > 11:
                num_of_lines = 12

            if "__stack_chk_fail" == func_being_called and line_index > num_of_lines - 1:
                last_lines = ""
                for i in range(num_of_lines):
                    last_lines += objdump_lines[line_index-(num_of_lines-1)+i] + "\n"

                #check if __stack_chk_fail was found due to the cfi (currently they use the same symbol as the canary)
                has_cfi = re_cfi_intrumentation.search(last_lines)
                if has_cfi:
                    continue
                
                if epilog_found != None:
                    epilog_found = "DOUBLE_EXIT"
                    continue

                epilog_found = get_canary_type(last_lines, is_double_frame)
                if epilog_found == None:
                    if re_jmp_before_canary_fail.search(last_lines):
                        epilog_found = jmp_based_scan_for_canary(objdump_lines, start_func_line, line_index ,int(func_call.group(1), 16), is_double_frame)
                        if epilog_found == None:
                            epilog_found = "GCC-INLINE"
                    elif re_no_return_func_call.search(objdump_lines[line_index - 1]):
                        epilog_found = "tmp"
                    else:          
                        epilog_found = "GCC-INLINE"

                if (len(ret_lst) != 0 and (not curr_funtion in DOUBLE_EXIT_EXCEPTION_LST)):
                    for ret_line in ret_lst:
                        num_lines = 12 if ret_line > 11 else 7
                        if ret_line < 7:
                            epilog_found = "DOUBLE_EXIT"
                            continue
                        ret_lines = "\n".join(objdump_lines[ret_line-(num_lines-1) : ret_line+1])                       
                        ret_epilog = get_ret_canary_type(ret_lines, func_address, is_double_frame)
                        if ret_epilog != epilog_found and epilog_found != "tmp":
                            if (epilog_found == "GCC-INLINE" and ret_epilog == "GCC-WITH-CANARY-SCRUB") or (ret_epilog == "GCC-INLINE" and epilog_found == "GCC-WITH-CANARY-SCRUB"):
                                epilog_found == "GCC-INLINE"
                                continue
                            print("[!] ret_epilog = %s and epilog_found = %s" % (ret_epilog, epilog_found))
                            epilog_found = "DOUBLE_EXIT"
                            continue
                        elif epilog_found == "tmp":
                            epilog_found = ret_epilog
                            
                #if epilog_found == "tmp":
                if len(jmp_lst) > 0:
                    for jmp_line in jmp_lst:
                        call_stack_fail_address =int(func_call.group(1), 16)
                        if int(re_jmp_identifier.search(objdump_lines[jmp_line]).group(1), 16) >= call_stack_fail_address:
                            jmp_epilog = jmp_based_scan_for_canary(objdump_lines, start_func_line, jmp_line ,call_stack_fail_address, is_double_frame)
                            epilog_found = jmp_epilog if epilog_found == "tmp" else epilog_found
                            if epilog_found != jmp_epilog:
                                if (epilog_found == "GCC-INLINE" and jmp_epilog == "GCC-WITH-CANARY-SCRUB") or (jmp_epilog == "GCC-INLINE" and epilog_found == "GCC-WITH-CANARY-SCRUB"):
                                    epilog_found == "GCC-INLINE"
                                else:
                                    epilog_found == "ERROR"
                if epilog_found == "tmp":
                    epilog_found = "GCC-INLINE"

    #the last function
    result_dict_epilog[curr_funtion] = epilog_found
    result_dict_prolog[curr_funtion] = prolog_found


    #if epilog was not found, gives the result as the prolog (maybe the function never returns, so it will only have one the prolog)
    result_dict = dict()

    for function_name in result_dict_epilog:
        if result_dict_epilog[function_name] is None:
            result_dict[function_name] = result_dict_prolog[function_name]
        elif result_dict_epilog[function_name] == "XOR-DOUBLE-FRAME":
            if result_dict_prolog[function_name] is not None:
                result_dict[function_name] = result_dict_prolog[function_name]
            else:
                result_dict[function_name] = "XOR-INLINE"
        else:
            result_dict[function_name] = result_dict_epilog[function_name]

    return result_dict


#endregion

# region Run all tests
# ================================================================================================ #
#                                            Run all test
# ================================================================================================ #

def run_and_generate_report(report_path):
    """ Run the test and generate the apropriate reports"""

    try:
        print("[*] Starting the report")

        list_of_module = list()

        index_page_path = os.path.join(report_path, "full_report.html")
        all_report_path = os.path.join(report_path, "HTML_RESULTS")

        if not check_tools(PATH_TOOLS):
            print("[!] Tools are missing, could not continue with the test")
            print("[!] The test fail!")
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
            print("[!] There is no path with elf files")
            return False


        #create necessary path if necessary
        print("[-] Creating necessary paths")
        if not os.path.exists(all_report_path):
            os.makedirs(all_report_path)


        print("[-] Parsing the config file from the XML")
        #Parse XML config file
        list_of_module_from_xml = parse_modules_from_xml(XML_PATH)

        files_on_folder = os.listdir(PATH_ELF_FILES)
        elf_files_on_folder = [elf_files for elf_files in files_on_folder if elf_files.lower().endswith(".elf")]

        for module in list_of_module_from_xml:
            if module.name in elf_files_on_folder:
                list_of_module.append(module)
                print("[-] Module %s was added to test" % (module.name))
            else:
                print("[!] The Module %s was not found" % (module.name))
                #print "[!] The Module %s will not be tested" % (module.name)


        #all files that are not in the xml are considered all, and no function is whitelisted

        #list all module that belongs in xml, add everyone that do not bellong as "all"
        list_of_files_in_xml = [module.name for module in list_of_module_from_xml]
        for elf_file in elf_files_on_folder:
            if not elf_file in list_of_files_in_xml:
                if "CANARY_SCRUBBING_FROM_TGL.xml" in XML_PATH:
                    print("[-] Module %s was not listed on the XML so it will be considered GCC-SCRUBBING" % (elf_file))
                    list_of_module.append(Module(elf_file, "GCC-SCRUBBING")) 
                else:
                    print("[-] Module %s was not listed on the XML so it will be considered ALL" % (elf_file))
                    list_of_module.append(Module(elf_file, "all"))


        #check if at least one elf file was added test was added
        if not list_of_module:
            print("[!] No ELF file was analyzed the test FAIL!")
            return False

        #DOOBJ
        print("[-] Calling for Objdump")
        if not generate_objdump_from_files(PATH_ELF_FILES, PATH_DUMP):
            print("[!] Some problem occured when doing objdump")
            return False

        #copy html/css/js depencencies to report folder
        print("[-] Unziping dependencies for html report")
        html_zip = os.path.join(PATH_TOOLS, "HTML.zip")
        html_dependencies_zip = zipfile.ZipFile(html_zip, 'r')
        html_dependencies_zip.extractall(report_path)
        html_dependencies_zip.close()


        for module in list_of_module:
            print("[-] Analyzing the module: %s" % module.name)
            dump_file_path = os.path.join(PATH_DUMP, module.name + ".dump")
            elf_file_path = os.path.join(PATH_ELF_FILES, module.name)

            #analyze all the functions
            with open(dump_file_path, "r") as module_objdump:
                module.dic_canary_of_functions = scan_for_canary(module_objdump.read())

            #Apply the white list if aplicable
            module.dic_canary_of_functions = set_dic_value_to_val(module.dic_canary_of_functions,
                                                                  module.functions_white_list,
                                                                  "WHITE-LIST")

            #Check for no NOTYPE modules on the elf file, and set them as NOTYPE
            module.dic_canary_of_functions = set_dic_value_to_val(module.dic_canary_of_functions,
                                                                  get_no_type_from_elf(elf_file_path),
                                                                  "NOTYPE")

            
            
            if module.name.upper() in MODULES_IGNORE_LIST:
                print("[!] Module: %s Ignored!" % (module.name))
                module.canary_test_result = True
            #Set the result for the test
            else:
                double_exit = False 
                canary_count = count_values_in_dic(module.dic_canary_of_functions)
                print()
                print(canary_count)
                print()
                if "ERROR" in canary_count:
                    print("[!] Module: %s ERROR FOUND!!!!!!" % (module.name))
                    module.canary_test_result = False
                
                elif "DOUBLE_EXIT" in canary_count:
                    double_exit = True
                
                elif module.canary_type.upper() == "ALL":
                    print("[-] Analyzing the module ALL: %s" % module.name)
                    if None in canary_count or "GCC-INLINE" in canary_count or "GCC-WITH-CANARY-SCRUB" in canary_count:
                        module.canary_test_result = False
                    else:
                        module.canary_test_result = True

                elif module.canary_type.upper() == "STRONG":
                    print("[-] Analyzing the module STRONG: %s" % module.name)
                    # we do not look for XOR-INLINE to set as strong since they
                    # are hardcoded functions and not instrumentation ones
                    #canary_count = count_values_in_dic(module.dic_canary_of_functions)
                    if "GCC-INLINE" in canary_count or "GCC-WITH-CANARY-SCRUB" in canary_count or "XOR-CALL" not in canary_count:
                        module.canary_test_result = False
                    else:
                        module.canary_test_result = True

                elif module.canary_type.upper() == "STRONG-STRONG":
                    print("[-] Analyzing the module STRONG-STRONG: %s" % module.name)
                    total_func_with_xor_canary = canary_count.get("XOR-CALL", 0) + \
                                                 canary_count.get("XOR-INLINE", 0)
                    list_of_functions_without_jmp_func = \
                        [x for x in [function for function in module.dic_canary_of_functions.keys()] if not x.upper().startswith("JMP")]

                    if total_func_with_xor_canary < (len(list_of_functions_without_jmp_func) * (PERCENTAGE_STRONG_STRONG/100.0)):
                        module.canary_test_result = False
                    else:
                        # we do not look for XOR-INLINE to set as strong since they
                        # are hardcoded functions and not instrumentation ones
                        if "GCC-INLINE" in canary_count or "GCC-WITH-CANARY-SCRUB" in canary_count or "XOR-CALL" not in canary_count:
                            module.canary_test_result = False
                        else:
                            module.canary_test_result = True
                
                elif module.canary_type.upper() == "GCC-SCRUBBING":
                    print("[-] Analyzing the module GCC with canary scrubbing: %s" % module.name)
                    #There may be functions with  "XOR-INLINE" (ones that are written in assembly) this is OK because canary is never in stack.
                    if "XOR-CALL" in canary_count or "GCC-INLINE" in canary_count:
                        module.canary_test_result = False
                    else:
                        total_func_with_canary_scrubbing = canary_count.get("GCC-WITH-CANARY-SCRUB",0)
                        total_func_with_no_canary = canary_count.get(None, 0)
                        if ((1.0)*total_func_with_canary_scrubbing/(total_func_with_canary_scrubbing + total_func_with_no_canary)) <= PERCENTAGE_GCC_INLINE:
                            module.canary_test_result = False 
                        else:
                            module.canary_test_result = True
                
                elif module.canary_type.upper() == "GCC":
                    print("[-] Analyzing the module GCC: %s" % module.name)
                    if "XOR-INLINE" in canary_count or "XOR-CALL" in canary_count:
                        module.canary_test_result = False     
                    else:
                        total_func_with_gcc_canary = canary_count.get("", 0) + canary_count.get("GCC-WITH-CANARY-SCRUB",0)
                        total_func_with_no_canary = canary_count.get(None, 0)
                        if ((1.0)*total_func_with_gcc_canary/(total_func_with_gcc_canary + total_func_with_no_canary)) <= PERCENTAGE_GCC_INLINE:
                            module.canary_test_result = False 
                        else:
                            module.canary_test_result = True
                
                else:
                    module.canary_test_result = True
                    double_exit = False
                 
                if double_exit:
                    module.canary_test_result = False 
                
            #Corner case for stdll.elf
            #according to the fas - sdll should not have any gcc canary
            #and a list of dangerus functions should not be without canary
            if module.name.upper() == "STDLL.ELF" and \
                    (module.canary_type.upper() == "STRONG-STRONG"
                     or module.canary_type.upper() == "STRONG"
                     or module.canary_type.upper() == "ALL"):

                #check for each dang function, if they have a canary
                for dangerus_func in STDLL_DANGERUS_FUNC:
                    if dangerus_func in module.dic_canary_of_functions \
                            and module.dic_canary_of_functions[dangerus_func] is None:
                        module.canary_test_result = False

            if module.canary_test_result == False:
                print('*********************************', end='') # TODO
                print("[!] Module: %s Fail!" % (module.name))

            print("[-] Generation report for %s" % (module.name))
            #generate the HTML report
            generate_elf_report(module.name, module.dic_canary_of_functions,
                                os.path.join(all_report_path, module.name + ".html"))
            generate_ci_message_report(module.name, module.dic_canary_of_functions, module.canary_test_result)
            print()

        print("[-] Generating the index page")

        # generate html ui
        generate_full_report(list_of_module, index_page_path)

        #remove dump files, if flag is enabled
        if DELETE_DUMP:
            try:
                files_on_dump_folder = os.listdir(PATH_DUMP)
                for _file in files_on_dump_folder:
                    os.remove(os.path.join(PATH_DUMP, _file))
                os.rmdir(PATH_DUMP)
            except:
                pass

        #check for errors, else return ok
        for module in list_of_module:
            if not module.canary_test_result:
                return False
        return True

    except IOError as err:
        print("[!] Error: %s" % err)
        return False
    except Exception as err:
        print("[!] Error: %s" % err)
        return False


#region Main Function
# =============================================================================#
#                                       Main Function
# =============================================================================#


def runner(report_path):
    """Run all current tests

        :return
            Return false if any of the tests failed"""

    print_global_path()
    
    if 'CANARY_SCRUBBING' in XML_PATH:
        test_result = canary_scrub_checker(PATH_ELF_FILES, MODULES_IGNORE_LIST)
    else:
        test_result = run_and_generate_report(report_path)

    #test result
    if test_result:
        print("[*] The test passed")
    else:
        print("[!] The test failed!")

    return test_result

#endregion

def is_eng_image():
    # check if this is an eng image, return true in case this is an eng image (BUILD_NUMBER in the range 7000-9999)
    return os.environ.get("BUILD_NUMBER", "0") in range(7000, 10000)

def main():
    projname = PROJECT_BEING_TESTED

    print("Canary analyzer version:", VERSION)

    release = True
    silicon = True
    build_options_file = os.path.join(args.elf_path, "..", "build_options.txt")
    if os.path.exists(build_options_file):
        with open(build_options_file) as f:
            for line in f:
                if line.startswith("SI="):
                    silicon = (line.split("=")[1].strip() == '1')
                if line.startswith("SIMICS="):
                    silicon = not (line.split("=")[1].strip() == '1')
                if line.startswith("REL="):
                    release = (line.split("=")[1].strip() == 'ON')

    print(f'Is silicon? {silicon}')
    print(f'Is release? {release}')
    print(f'Build number: {os.environ.get("BUILD_NUMBER", "0")}')

    if not release or not silicon:
        print(f'No need to test this build')
        exit(0)

    conf_values_file = os.path.join(PATH_ELF_FILES, "..", "CSE_CONF_Values.csv")
    if os.path.exists(conf_values_file):
        with open(conf_values_file) as conf_values:
            for line in conf_values.readlines():
                if line.strip() == "system,DEBUG,NOT_SET,1":
                    print('DEBUG mode is not be checked')
                    exit(0)

    print("target zip file:", args.targetzipfile)
    if args.targetzipfile:
        target = args.targetzipfile.lower().split('_')
        if ('silicon' not in target and 'si' not in target) or 'dbg' in target:
            print(f'No need to test this build')
            exit(0)

    start_time = time.time()
    test_status = runner(PATH_REPORT)
    test_time = time.time() - start_time

    generate_ci_report("canary_test", PATH_REPORT, not test_status, test_time, results_dict_xml)

    pv = False
    image_config = os.path.join("..", "..", "projects", projname, "build", "image_config.txt")
    if os.path.exists(image_config):
        with open(image_config) as check_pv:
            pv = True
            for line in check_pv:
                if line.startswith("PV_DATE=None"):
                    pv = False

    if not test_status:
        send_email.SendErrorEmail(projname, "Canary")

    # If test status failed and PV bit on and not an eng image, then fail the test
    if not test_status and pv and not is_eng_image():
        exit(1)

    exit(0)

if __name__ == "__main__":
    main()
