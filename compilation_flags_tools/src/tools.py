import os
import zipfile
import platform
import log_wrapper as log

# check if the environment has the necessary tools
def check_tools(tools_path, verbose=False):
    """ Check if all the necessary tools are present,
    The tools come in a zip package, if it does not find files
    it will try to unzip them"""

    if verbose:
        log.add_info_message("=======================================")
        log.add_info_message("| [*] Checking for tools...")
        log.add_info_message("---------------------------------------")
    if platform.system() == 'Windows':
        objdump = os.path.join(tools_path, "objdump.exe")
    else:
        objdump="objdump"
    tools_zip = os.path.join(tools_path, "TOOLS.zip")

    if not os.path.exists(tools_path):
        if verbose:
            log.add_info_message("| Path for tools do not exists:")
            log.add_info_message(f"| Path: {tools_path}")
            log.add_info_message("| Failed")
            log.add_info_message("=======================================")
        return False

    if os.path.isfile(objdump):
        if verbose:
            log.add_info_message("| [-] All files were found")
            log.add_info_message('| [*] Tools done')
            log.add_info_message("=======================================")
        return True

    if not os.path.isfile(tools_zip):
        if verbose:
            log.add_info_message("| [!] The TOOLS.zip file is missing")
            log.add_info_message("| Failed")
            log.add_info_message("=======================================")
        return False

    log.add_info_message("| [-] Extracting tools from TOOLS.ZIP...")
    tool_zip = zipfile.ZipFile(tools_zip)
    tool_zip.extractall(tools_path)
    tool_zip.close()

    if not os.path.isfile(objdump):
        if verbose:
            log.add_info_message("| [*] OBJDUMP: Missing")
            log.add_info_message("=======================================")
        return False

    if verbose:
        log.add_info_message(" | [*] OBJDUMP: OK")
        log.add_info_message("=======================================")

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

    log.add_info_message("=======================================")
    log.add_info_message("| Generating objdump of files")
    log.add_info_message("---------------------------------------")

    # checking tools
    if platform.system() == 'Windows':
        if not check_tools(tools_path, verbose):
            return False

    # filtering elf files
    elf_files_on_folder = [elf_files for elf_files in list_of_elf_paths if elf_files.endswith(".elf")]

    # checking that each file in the list exists:
    for index, file in enumerate(elf_files_on_folder):
        if not os.path.exists(file):
            log.add_info_message(f"| [!] File: {file} does not exist\n| Failed")
            log.add_info_message("=======================================")
            return False

        if verbose:
            log.add_info_message(f"| [*] File#{index}: {file}")

    # creating path to save objdump files if not exist
    if not os.path.exists(path_to_dump_files):
        os.makedirs(path_to_dump_files)
        if verbose:
            log.add_info_message(f"| [*] Creating path: {path_to_dump_files}")
    if platform.system() == 'Windows':
        objdump_path = os.path.join(tools_path, "objdump.exe")
    else:
        objdump_path="objdump"

    if verbose:
        log.add_info_message("| [-] Preparing to objdump ELF files into folder")
        log.add_info_message(f"| [-] Files dump will be save in: {path_to_dump_files}")

    log.add_info_message("| [*] Starting the objdump...")

    for elf_file in elf_files_on_folder:

        # create objdump command
        objdump_command = "{} -d {} > {}".format(objdump_path, os.path.join(elf_file),
                                                 os.path.join(path_to_dump_files, os.path.basename(elf_file) + ".asm"))
        if verbose:
            log.add_info_message(f"| [-] Creating objdump of file: {elf_file}")
            log.add_info_message(f"| [-] As: {elf_file}.asm")

        if os.system(objdump_command):
            log.add_info_message(f"| [!] Something fail on the current command\n[!] Command: {objdump_command}")
            return False

    log.add_info_message("| [*] All files were dumped successfully !!!")
    log.add_info_message("=======================================")
    return True
