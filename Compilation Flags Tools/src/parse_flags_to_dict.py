"""
This script parses the compile_commands.json file to extract from it all the compilation options
used when compiling each source file per project.
The output is a .json file called flags_dict.json

- All options starting with '-I' (includes)
- All options starting with '-D' (defines), except '-D_FORCE_FORTIFY'
- All options that contain '/' or '\' (which are assumed to be file names)
- All options starting with '-Y' (CSME defined parameters to pass to the assembler)
- All options starting with '-imacros' or '-idirafter'

Written by Idan Mashriki, May 22
"""

import json
import argparse
import os
import re
import csv
import log_wrapper as log
import tools
from os.path import exists as file_exists
import fpie_checker as fc
import pandas as pd


wall_contents = [
    '-waddress',
    '-warray-bounds=1',
    '-warray-compare',
    '-warray-parameter=2',
    '-wbool-compare',
    '-wbool-operation',
    '-wc++11-compat',
    '-wc++14-compat',
    '-wcatch-value',
    '-wchar-subscripts',
    '-wcomment',
    '-wdangling-pointer=2',
    '-wduplicate-decl-specifier',
    '-wenum-compare',
    '-wenum-int-mismatch',
    '-wformat',
    '-wformat-overflow',
    '-wformat-truncation',
    '-wint-in-bool-context',
    '-wimplicit',
    '-wimplicit-int',
    '-wimplicit-function-declaration',
    '-winit-self',
    '-wlogical-not-parentheses',
    '-wmain',
    '-wmaybe-uninitialized',
    '-wmemset-elt-size',
    '-wmemset-transposed-args',
    '-wmisleading-indentation',
    '-wmismatched-dealloc',
    '-wmismatched-new-delete',
    '-wmissing-attributes',
    '-wmissing-braces',
    '-wmultistatement-macros',
    '-wnarrowing',
    '-wnonnull',
    '-wnonnull-compare',
    '-wopenmp-simd',
    '-wparentheses',
    '-wpessimizing-move',
    '-wpointer-sign',
    '-wrange-loop-construct',
    '-wreorder',
    '-wrestrict',
    '-wreturn-type',
    '-wself-move',
    '-wsequence-point',
    '-wsign-compare',
    '-wsizeof-array-div',
    '-wsizeof-pointer-div',
    '-wsizeof-pointer-memaccess',
    '-wstrict-aliasing  ',
    '-wstrict-overflow=1',
    '-wswitch',
    '-wtautological-compare',
    '-wtrigraphs',
    '-wuninitialized',
    '-wunknown-pragmas',
    '-wunused-function',
    '-wunused-label',
    '-wunused-value',
    '-wunused-variable',
    '-wuse-after-free=3',
    '-wvla-parameter',
    '-wvolatile-register-var',
    '-wzero-length-bounds'
]

wextra_contents = [
    '-wclobbered',
    '-wcast-function-type',
    '-wdeprecated-copy',
    '-wempty-body',
    '-wenum-conversion',
    '-wignored-qualifiers',
    '-wimplicit-fallthrough=3',
    '-wmissing-field-initializers',
    '-wmissing-parameter-type',
    '-wold-style-declaration',
    '-woverride-init',
    '-wsign-compare',
    '-wstring-compare',
    '-wredundant-move',
    '-wtype-limits',
    '-wuninitialized',
    '-wshift-negative-value',
    '-wunused-parameter',
    '-wunused-but-set-parameter'
]

class ParseFiles:
    def __init__(self, build_file_path):
        self.build_filepath = build_file_path
        self.out_file = os.path.join('..', 'output', 'flags_dict.json')
        self.files_to_flags_dict = {}
        self.all_flags_list = []
        self.project_name = None
        self.filter_whitelist = {
            "starts_with": ['-I', '-D', '-Y'],  # Flags that starts with these strings needs to be skipped
            "contains": ['\\', '/', '-imacros', '-idirafter', '-Xassembler', 'dct_file_id'],
            # Flags that contains these strings needs to be skipped
            "special_to_keep": ['-D_FORTIFY']
            # Flags to prevent being skipped by replacing their '-' to any other char. (Ex. "-D_FORTIFY_SOURCE")
        }

    def filter_flags(self, flags_list):
        """
        This function removes any item that is not of interest in this script: Includes, Defines, empty items,
        etc. and anything that looks like a path to a file
        """

        # The list is traversed backwards, otherwise after each delete the iterator needs to be set one step backwards
        for flag_item in reversed(flags_list):
            removed = False

            # Protect the special flags from being skipped
            for special_item in self.filter_whitelist["special_to_keep"]:
                if flag_item.startswith(special_item.lower()):
                    flag_item[0] = '_'

            # Remove unwanted flags identified by prefix
            for starts_item in self.filter_whitelist["starts_with"]:
                if flag_item.startswith(starts_item.lower()):
                    flags_list.remove(flag_item)
                    removed = True
                    break

            # Avoid double remove from the list
            if removed:
                continue

            # Remove unwanted flags that contain specific string
            for contains_item in self.filter_whitelist["contains"]:
                if contains_item.lower() in flag_item:
                    flags_list.remove(flag_item)
                    break

        return flags_list

    def process_flag_list(self, line, proj_name, filename):
        # Ignore the "FLAGS = " prefix and split to flags
        flags_list = line.lower().split(' ')

        # Replace container flags (Wall, Wextra)
        flags_list = replace_container_flags(flags_list)

        # Remove duplicates and keep order
        flags_list = list(dict.fromkeys(reversed(flags_list)))
        flags_list.reverse()

        # Identify same flag enable/disable and keep only the last one
        for flag in reversed(flags_list):
            try:
                if re.search(r'^(-[w|f]no-)', flag):
                    ind = flags_list.index(flag[0:2] + flag[5:])
                    del flags_list[ind]
                elif re.search(r'^(-[w|f])', flag):
                    ind = flags_list.index(flag[0:2] + 'no-' + flag[2:])
                    del flags_list[ind]
            except:
                pass

        # Filter unwanted flags
        flags_list = self.filter_flags(flags_list)

        # Remove the '-' from every flag
        flags_list = [item[1:] for item in flags_list if item.startswith('-')]

        # Update all_flags_list
        for flag in flags_list:
            if flag not in self.all_flags_list:
                self.all_flags_list.append(flag)

        # Update the dictionary
        if not self.files_to_flags_dict.get(proj_name, None):
            self.files_to_flags_dict[proj_name] = {}
        self.files_to_flags_dict[proj_name][filename] = flags_list

    def parse_ninja(self):
        try:
            with open(self.build_filepath, 'r') as file:
                for line in file:
                    # Save the project name specified in the log
                    if not self.project_name:
                        p = re.search(r'fw\\bin\\[^ ]*', line)
                        if p:
                            p = p.group()
                            self.project_name = p.split('\\')[2]
                        else:
                            p = re.search(r'fw/bin/[^ ]*', line)
                            if p:
                                p = p.group()
                                self.project_name = p.split('/')[2]


                    if line.startswith('build'):
                        build_line = line
                    elif " FLAGS = " in line:

                        # Save the filename specified in the log
                        filename = re.search(r'[^ ]*(\.c )', build_line)
                        if filename:
                            filename = filename.group()
                        # In case there is a file name that not ends with .c
                        else:
                            continue

                        # Save the compiler name specified in the log
                        comp_name = re.search(r'C_COMPILER__[^ ]*', build_line)
                        if comp_name:
                            comp_name = comp_name.group()
                        else:
                            comp_name = 'others'

                        # Arrange the flag list as necessary
                        self.process_flag_list(line[10:], comp_name, filename)

        except:
            log.add_error_message(f'| [-] Can\'t open file {self.build_filepath}')

        # Save the output to json file
        try:
            log.add_info_message('| [-] Writing to json file')
            with open(self.out_file, 'w') as out_file:
                json.dump(self.files_to_flags_dict, out_file)
            log.add_info_message('| [-] Done writing to json file')
        except:
            log.add_error_message(f'| [-] Can\'t open file {self.out_file}')

        return self.files_to_flags_dict


class VerifyFlags:
    def __init__(self, required_flags_file_path, files_to_flags_dict):
        self.required_flags_file = required_flags_file_path
        self.files_to_flags_dict = files_to_flags_dict
        self.required_flags_list = []
        self.missing_flags_per_file = {}

    def getImportantFlags(self):
        flags_list = []
        try:
            with open(self.required_flags_file, 'r') as f:
                for line in f:
                    # Ignore whitespace and line break
                    line = line.rstrip('\n').strip().lower()

                    # Ignore empty line
                    if len(line) == 0:
                        continue

                    flags_list.append(line)

                    # Add the flag to the list, with '-' prefix
                    if line.startswith('-'):
                        flags_list.append(line)
                    else:
                        flags_list.append('-' + line)
        except:
            log.add_error_message(f'| [-] Can\'t open file {self.required_flags_file}')

        # Replace container flags (Wall, Wextra)
        flags_list = replace_container_flags(flags_list)

        # Remove duplicates and keep order
        flags_list = list(dict.fromkeys(reversed(flags_list)))
        flags_list.reverse()

        # Remove the '-' from all flags
        self.required_flags_list = [flag[1:] for flag in flags_list if flag.startswith('-')]

    def verify(self):
        self.getImportantFlags()

        # For every file flag_list leave only the required flags that not exist in flag_list
        for proj_name, files in self.files_to_flags_dict.items():
            for file, flag_list in files.items():
                missing_list = list(set(self.required_flags_list) - set(flag_list))

                if len(missing_list) > 0:
                    if not self.missing_flags_per_file.get(proj_name, None):
                        self.missing_flags_per_file[proj_name] = {}
                    self.missing_flags_per_file[proj_name][file] = missing_list
                    log.add_exception_message(f'File {file} does not have the flags: {missing_list}')
        
        return self.missing_flags_per_file


def flag_to_files(files_to_flags_dict, flags_list):
    files_list = {}

    # Remove the '-' from every flag
    # flags_list = [item[1:] for item in flags_list if item.startswith('-')]

    for proj in files_to_flags_dict:
        for file in files_to_flags_dict[proj]:
            for flag in flags_list:
                flag = flag.lower()

                if flag in files_to_flags_dict[proj][file]:
                    if not files_list.get(proj, None):
                        files_list[proj] = {}
                    if not files_list[proj].get(file, None):
                        files_list[proj][file] = []
                    files_list[proj][file].append(flag)

    print(f'\nGiven flags: {flags_list}')
    print(f'\nFound this files for given flags:\n{files_list}\n')
    return files_list


def export_to_xlsx(project_name, files_to_flags_dict, all_flags_list, neg_indicator):
    all_flags_list.sort()
    all_flags_list.insert(0, 'File')
    all_flags_list.insert(0, 'Compiler')

    output_filename = os.path.join('..', 'output')
    if not os.path.exists(output_filename):
        os.makedirs(output_filename)
    output_filename = os.path.join(output_filename, f'compilation_flags_report_{project_name}.xlsx')

    log.add_info_message('| [-] Writing to csv file')
    try:
        with open(output_filename, 'w', newline='') as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=all_flags_list)
            writer.writeheader()

            for compiler in files_to_flags_dict:
                for filename in files_to_flags_dict[compiler]:
                    row = {}

                    for item in all_flags_list:
                        row[item] = not neg_indicator

                    row['Compiler'] = compiler
                    row['File'] = filename

                    for flag in files_to_flags_dict[compiler][filename]:
                        row[flag] = neg_indicator

                    writer.writerow(row)
    except:
        log.add_error_message(f'| [-] Can\'t open file {output_filename}')

    log.add_info_message('| [-] Done writing to csv file')


def export_to_csv(project_name, files_to_flags_dict, all_flags_list, neg_indicator):
    all_flags_list.sort()
    all_flags_list.insert(0, 'File')
    all_flags_list.insert(0, 'Compiler')

    output_filename = os.path.join('..', 'output')
    if not os.path.exists(output_filename):
        os.makedirs(output_filename)
    output_filename = os.path.join(output_filename, f'compilation_flags_report_{project_name}.csv')

    log.add_info_message('| [-] Writing to csv file')
    try:
        with open(output_filename, 'w', newline='') as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=all_flags_list)
            writer.writeheader()

            for compiler in files_to_flags_dict:
                for filename in files_to_flags_dict[compiler]:
                    row = {}

                    for item in all_flags_list:
                        row[item] = not neg_indicator

                    row['Compiler'] = compiler
                    row['File'] = filename

                    for flag in files_to_flags_dict[compiler][filename]:
                        row[flag] = neg_indicator

                    writer.writerow(row)
    except:
        log.add_error_message(f'| [-] Can\'t open file {output_filename}')

    log.add_info_message('| [-] Done writing to csv file')


def replace_container_flags(flags_list):
    """
    This method replaces container flags (Wall, Wextra) with its contained flags.
    """
    length = len(flags_list)
    i = 0
    while i < length:
        if flags_list[i].lower() == '-wall':
            flags_list = flags_list[:i] + wall_contents + flags_list[i+1:]
            length = len(flags_list)

        if flags_list[i].lower() == '-wextra':
            flags_list = flags_list[:i] + wextra_contents + flags_list[i+1:]
            length = len(flags_list)

        i += 1

    return flags_list


def main():
    log.add_info_message('| [-] Starts parsing')
    parser = ParseFiles(args.l)

    if args.l.endswith('.ninja'):
        parser.parse_ninja()
    else:
        log.add_error_message(f'| [-] Log file is not .ninja')

    log.add_info_message('| [-] Done parsing')

    if args.v:
        log.add_info_message('| [-] Starts verify')
        verifier = VerifyFlags(args.r, parser.files_to_flags_dict)
        verifier.verify()
        export_to_csv('missing_flags_' + parser.project_name, verifier.missing_flags_per_file, verifier.required_flags_list, False)
        log.add_info_message('| [-] Done verify')

    if args.s:
        log.add_info_message('| [-] Starts searching')
        flag_to_files(parser.files_to_flags_dict, args.flags)
        log.add_info_message('| [-] Done searching')

    if args.test_fpie:
        fc.fpie_check()

    if args.debug:
        log.add_info_message('| [-] Starts exporting to csv file')
        export_to_csv(parser.project_name, parser.files_to_flags_dict, parser.all_flags_list, True)
        log.add_info_message('| [-] Done exporting')

    log.raise_exit_code()


if __name__ == "__main__":
    NINJA_DEFAULT = os.path.join('..', 'input', 'build.ninja')
    FLAGS_DEFAULT = os.path.join('..', 'input', 'important_flags.txt')

    arg_parser = argparse.ArgumentParser(description='Parse a build.ninja / compile_commands.json compilation log to the compiler options used per file per project')
    arg_parser.add_argument('--l', metavar="LOG_FILE_PATH", type=str, help="The path to the build log file to process", default=NINJA_DEFAULT)
    arg_parser.add_argument('-v', action='store_true', help='Enable whenever you wish to verify required flags is in all files')
    arg_parser.add_argument('--r', metavar="REQ_FLAGS_FILE_PATH", type=str, help="The path to the required flags file to process", default=FLAGS_DEFAULT)
    arg_parser.add_argument('-s', action='store_true', help='Enable whenever you wish to search specific flag in all files')
    arg_parser.add_argument('--flags', metavar="FLAGS_TO_SEARCH", nargs='+', help="The flags to search", default='')
    arg_parser.add_argument('-test_fpie', action='store_true', help='Enable whenever you wish to check modules compiled with \'fpie\'')
    arg_parser.add_argument('-debug', action='store_true', help="Export results to csv file")

    args = arg_parser.parse_args()

    main()
