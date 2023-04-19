import os
import zipfile
import platform


# check if the environment has the necessary tools
def check_tools(tools_path, verbose=False):
    """ Check if all the necessary tools are present,
    The tools come in a zip package, if it does not find files
    it will try to unzip them"""

    if verbose:
        print("=======================================")
        print("| [*] Checking for tools...")
        print("---------------------------------------")
    if platform.system() == 'Windows':
        objdump = os.path.join(tools_path, "objdump.exe")
    else:
        objdump="objdump"
    tools_zip = os.path.join(tools_path, "TOOLS.zip")

    if not os.path.exists(tools_path):
        if verbose:
            print("| Path for tools do not exists:")
            print("| Path: ", tools_path)
            print("| Failed")
            print("=======================================")
        return False

    if os.path.isfile(objdump):
        if verbose:
            print("| [-] All files were found\n| [*] Tools done")
            print("=======================================")
        return True

    if not os.path.isfile(tools_zip):
        if verbose:
            print("| [!] The TOOLS.zip file is missing")
            print("| Failed")
            print("=======================================")
        return False

    print("| [-] Extracting tools from TOOLS.ZIP...")
    tool_zip = zipfile.ZipFile(tools_zip)
    tool_zip.extractall(tools_path)
    tool_zip.close()

    if not os.path.isfile(objdump):
        if verbose:
            print("| [*] OBJDUMP: Missing")
            print("=======================================")
        return False

    if verbose:
        print(" | [*] OBJDUMP: OK")
        print("=======================================")

    return True


# do objdump off all files
def generate_objdump_from_files(list_of_elf_paths, path_to_dump_files, tools_path, verbose=False):
    """ Run objdump and generate a dump file for each ELF file on the forder
    files generate will have the same values as the original with but with the concancation
    of ".dump" at the end of the file

    Arguments: [1] List containing the path for each elf file to dump
               [2] The path to save all the dump files

    Return: Boolean value, True if succeed
    """

    if verbose:
        print("=======================================")
        print("| Generating objdump of files")
        print("---------------------------------------")

    # checking tools
    if platform.system() == 'Windows':
        if not check_tools(tools_path, verbose):
            return False

    # filtering elf files
    elf_files_on_folder = [elf_files for elf_files in list_of_elf_paths if elf_files.endswith(".elf")]

    # checking that each file in the list exists:
    for index, file in enumerate(elf_files_on_folder):
        if not os.path.exists(file):
            print("| [!] File: ", file, " does not exist\n| Failed")
            print("=======================================")
            return False

        if verbose:
            print("| [*] File#", index, ": ", file)

    # creating path to save objdump files if not exist
    if not os.path.exists(path_to_dump_files):
        os.makedirs(path_to_dump_files)
        if verbose:
            print("| [*] Creating path: ", path_to_dump_files)
    if platform.system() == 'Windows':
        objdump_path = os.path.join(tools_path, "objdump.exe")
    else:
        objdump_path="objdump"

    if verbose:
        print("| [-] Preparing to objdump ELF files into folder")
        print("| [-] Files dump will be save in: ", path_to_dump_files)
        print("| [*] Starting the objdump...")

    for elf_file in elf_files_on_folder:

        # create objdump command
        objdump_command = "{} -d {} > {}".format(objdump_path, os.path.join(elf_file),
                                                 os.path.join(path_to_dump_files, os.path.basename(elf_file) + ".asm"))
        if verbose:
            print("| [-] Creating objdump of file: ", elf_file)
            print("| [-] As: ", elf_file + ".asm")

        if os.system(objdump_command):
            print("---------------------------------------")
            print("| [!] Something fail on the current command\n[!] Command: ", objdump_command)
            print("=======================================")
            return False
    
    if verbose:
        print("| [*] All files were dumped successfully !!!")
        print("=======================================\n")

    return True
