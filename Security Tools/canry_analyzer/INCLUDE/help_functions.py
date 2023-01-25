
# region Help functions
# ================================================================================================ #
#                                         HELP-FUNCTIONS
# ================================================================================================ #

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
    output_file_name = os.path.join(PATH_TOOLS, "output.txt")
    grep = os.path.join(PATH_TOOLS, "grep.exe")
    readelf = os.path.join(PATH_TOOLS, "readelf.exe")

    readelf_cmd = "( {} -sW \" {}  \"  |  + {}  NOTYPE) > {}".format(readelf, elf_file_path, grep, output_file_name)

    # if os.system(readelf_cmd):
    #    return list()

    with open(output_file_name, "r") as output_file:
        for line in output_file.readlines():
            splited_line = line.split()
            if len(splited_line) < 8:
                continue
            # print splited_line[7]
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

    if not os.path.exists(path_elfs) or not os.path.exists(os.path.join(PATH_TOOLS, "objdump.exe")):
        return False

    if not os.path.exists(path_to_dump_files):
        os.makedirs(path_to_dump_files)

    print "[*] Preparing to objdump ELF files on the folder\n[*] Folder: %s" % PATH_ELF_FILES
    print "[*] Files dump will be save in: %s" % (PATH_DUMP)

    files_on_folder = os.listdir(path_elfs)
    elf_files_on_folder = [elf_files for elf_files in files_on_folder if elf_files.lower().endswith(".elf")]

    print "[*] List of files found"
    for file in elf_files_on_folder:
        print "[-] " + file

    print "[*] Starting the objdump..."
    objdump = os.path.join(PATH_TOOLS, "objdump.exe")
    for elf_file in elf_files_on_folder:
        elf_src = os.path.join(PATH_ELF_FILES, elf_file)
        elf_out = os.path.join(PATH_DUMP, elf_file + ".dump")
        # create objdump command
        objdump_command = "{} -d \"{}\"  > {}".format(objdump, elf_src, elf_out)
        print "[-] Creating objdump of file: %s" % (elf_file)
        if os.system(objdump_command):
            print "[!] Something fail on the current command\n[!] Command: %s" % (objdump_command)
            return False

    print "[*] All files were dumped succesfuly !!!"
    return True


# check if the environment has the necessary tools
def check_tools(tools_path):
    """ Check if there is all the necessary tools """

    print "[*] Checking for tools..."

    objdump = os.path.join(tools_path, "objdump.exe")
    grep = os.path.join(tools_path, "grep.exe")
    readelf = os.path.join(tools_path, "readelf.exe")
    tools_zip = os.path.join(tools_path, "TOOLS.zip")

    if os.path.exists(tools_path) \
       and os.path.isfile(objdump) \
       and os.path.isfile(grep)    \
       and os.path.isfile(readelf):
        print("[-] All files were found")
        return True


    if not os.path.isfile(tools_zip):
        print("[!] The TOOLS zip file is missing")
        return False

    print("[-] Extracting tools from TOOLS.ZIP...")
    tool_zip = zipfile.ZipFile(tools_zip)
    tool_zip.extractall(tools_path)
    tool_zip.close()

    if not os.path.isfile(grep):
        print("[*] Grep: Missing")
        return False
    print("[*] GREP: OK")

    if not os.path.isfile(objdump):
        print("[*] OBJDUMP: Missing")
        return False
    print("[*] OBJDUMP: OK")

    if not os.path.isfile(readelf):
        print("[*] ReadElf: Missing")
        return False
    print("[*] Readelf: OK")

    print "[-] All files were found"
    return True


#print global path variables
def print_global_path():
    print "[*] PATH_ROOT: %s" % (PATH_ROOT)
    print "[*] PATH_ELF_FILES: %s" % (PATH_ELF_FILES)
    print "[*] PATH_DUMP: %s" % (PATH_DUMP)
    print "[*] PATH_REPORT: %s" % (PATH_REPORT)
    print "[*] PATH_TOOLS: %s" % (PATH_TOOLS)

#endregion
