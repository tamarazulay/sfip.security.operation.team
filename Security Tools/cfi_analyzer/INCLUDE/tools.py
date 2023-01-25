import os
import zipfile
import platform


# check if the environment has the necessary tools
def check_tools(tools_path):
    """ Check if all the necessary tools are present,
    The tools come in a zip package, if it does not find files
    it will try to unzip them"""

    print("[*] Checking for tools...")

    if platform.system() == 'Linux':
        objdump = "objdump"
        grep = "grep"
        readelf = "readelf"
    else:
        objdump = os.path.join(tools_path, "objdump.exe")
        grep = os.path.join(tools_path, "grep.exe")
        readelf = os.path.join(tools_path, "readelf.exe")

    html_zip = os.path.join(tools_path, "HTML.zip")
    tools_zip = os.path.join(tools_path, "TOOLS.zip")

    if os.path.exists(tools_path) \
       and os.path.isfile(objdump) \
       and os.path.isfile(grep)    \
       and os.path.isfile(readelf) \
       and os.path.isfile(html_zip):
        print("[-] All files were found")
        return True

    if not os.path.isfile(html_zip):
        print("[!] The HTML zip file is missing")
        return False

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

    print("[-] All files were found")
    return True


#do objdump off all files
def generate_objdump_from_files(path_elfs, path_to_dump_files, tools_path):
    """ Run objdump and generate a dump file for each ELF file on the forder
    files generate will have the same values as the original with but with the concancation
    of ".dump" at the end of the file

    Arguments: [1] The path to the folder containing all the ELF files
               [2] The path to save all the dump files

    Return: Bolean value, True if succeed
    """

    if platform.system() == 'Windows':
        if not check_tools(tools_path):
            return False


    if not os.path.exists(path_to_dump_files):
        os.makedirs(path_to_dump_files)
    

    if platform.system() == 'Windows':
        objdump = os.path.join(tools_path, "objdump.exe")
    else:
        objdump = "objdump"

    print("[*] Preparing to objdump ELF files on the folder\n[*] Folder: %s" % (path_elfs))
    print("[*] Files dump will be save in: %s" % (path_to_dump_files))
    
    files_on_folder = os.listdir(path_elfs)
    elf_files_on_folder = [elf_files for elf_files in files_on_folder if elf_files.lower().endswith(".elf")]

    print("[*] List of files found")
    for file in elf_files_on_folder:
        print("[-] " + file)

    print("[*] Starting the objdump...")
    
    for elf_file in elf_files_on_folder:
        
        #create objdump command    
        objdump_command = "{} -dh {} > {}".format(objdump, os.path.join(path_elfs, elf_file),
                                                  os.path.join(path_to_dump_files, elf_file + ".dump"))
        print("[-] Creating objdump of file: %s" % (elf_file))
 
        if os.system(objdump_command):
            print("[!] Something fail on the current command\n[!] Command: %s" % (objdump_command))  
            return False
    
    print("[*] All files were dumped succesfuly !!!")
    return True
