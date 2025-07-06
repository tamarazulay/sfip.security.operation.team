# region old_code

# import re
# import subprocess
# from elftools.elf.elffile import ELFFile

# def create_objdump(elf_file_path, output_file_path):
#     """
#     Generate an objdump file from the given ELF file.
#     """
#     try:
#         # Run the objdump command to generate the disassembly
#         subprocess.run(
#             ["objdump", "-d", elf_file_path],
#             stdout=open(output_file_path, "w"),
#             check=True
#         )
#         print(f"Objdump file created: {output_file_path}")
#     except FileNotFoundError:
#         print("Error: objdump command not found. Please ensure it is installed.")
#         raise
#     except subprocess.CalledProcessError as e:
#         print(f"Error: Failed to create objdump file. {e}")
#         raise

# def parse_disassembly_file(disassembly_file_path):
#     """
#     Parse the disassembly file to extract functions and their instruction counts,
#     excluding `nop` and `ret` instructions.
#     """
#     functions = {}
#     current_function = None
#     instruction_count = 0

#     # Regex to match function labels (e.g., "0020364a <__isr_38_HW_DEV_5__>:")
#     function_label_regex = re.compile(r"^[0-9a-fA-F]+ <(.+)>:$")
#     # Regex to match instruction lines (e.g., "20364a: f3 0f 1e fb endbr32")
#     instruction_line_regex = re.compile(r"^\s*[0-9a-fA-F]+:\s")
#     # Regex to match `nop` and `ret` instructions
#     excluded_instructions_regex = re.compile(r"\b(nop|ret|call)\b", re.IGNORECASE)

#     with open(disassembly_file_path, 'r') as f:
#         for line in f:
#             # Check if the line defines a new function
#             function_match = function_label_regex.match(line)
#             if function_match:
#                 # Save the previous function's instruction count
#                 if current_function is not None:
#                     functions[current_function] = instruction_count

#                 # Extract the function name
#                 current_function = function_match.group(1)
#                 instruction_count = 0  # Reset the instruction count for the new function
#                 continue

#             # Check if the line represents an instruction
#             if instruction_line_regex.match(line):
#                 # Skip `nop` and `ret` instructions
#                 if not excluded_instructions_regex.search(line):
#                     instruction_count += 1

#         # Save the last function's instruction count
#         if current_function is not None:
#             functions[current_function] = instruction_count

#     return functions

# def parse_elf_file(elf_file_path, disassembly_file_path):
#     # Parse the disassembly file to get the exact instruction counts
#     disassembly_functions = parse_disassembly_file(disassembly_file_path)

#     functions = {}
#     with open(elf_file_path, 'rb') as f:
#         elf = ELFFile(f)
#         symtab = elf.get_section_by_name('.symtab')
#         if not symtab:
#             raise ValueError("No symbol table found in ELF file.")
        
#         for symbol in symtab.iter_symbols():
#             if symbol['st_info']['type'] == 'STT_FUNC':
#                 func_name = symbol.name
#                 func_addr = symbol['st_value']
#                 func_size = symbol['st_size']
#                 # Use the instruction count from the disassembly, default to 0 if not found
#                 func_total_instructions = disassembly_functions.get(func_name, 0)
#                 functions[func_name] = (func_addr, func_size, func_total_instructions)
#     return functions

# def parse_coverage_file(coverage_file_path):
#     coverage_data = []
#     with open(coverage_file_path, 'r') as f:
#         for line in f:
#             if line.startswith('EZCOV VERSION'):
#                 continue
#             parts = line.split(',')
#             if len(parts) < 3:
#                 continue
#             addr = int(parts[0].strip(), 16)
#             func_name = parts[2].strip().strip('[]')  # Ignore the count field
#             coverage_data.append((addr, func_name.strip()))
#             print(f"Parsed coverage: Address: {hex(addr)}, Function: {func_name}")  # Debug
#     return coverage_data

# def match_instructions_to_functions(functions, coverage_data):
#     # Initialize function coverage with total instructions from the ELF file
#     function_coverage = {
#         func: {
#             'instructions': [],
#             'total_instructions': func_total_instructions  # Total instructions from ELF
#         }
#         for func, (_, _, func_total_instructions) in functions.items()
#     }

#     # Match coverage data to functions
#     for addr, func_name in coverage_data:
#         if func_name in functions:
#             func_addr, func_size, func_total_instructions = functions[func_name]
            
#             if func_addr <= addr < func_addr + func_size:
#                 function_coverage[func_name]['instructions'].append(addr)
#                 print(f"Matched instruction: {hex(addr)} to function: {func_name}")  # Debug
#             else:
#                 print(f"Address {hex(addr)} not in range for function {func_name}")  # Debug
    
#     return function_coverage

# def write_output_to_file(output_file_path, function_coverage):
#     # Sort functions by the total number of executed instructions in descending order
#     sorted_functions = sorted(
#         function_coverage.items(),
#         key=lambda item: len(set(item[1]['instructions'])),  # Sort by unique executed instructions
#         reverse=True
#     )

#     with open(output_file_path, 'w') as f:
#         for func_name, data in sorted_functions:
#             executed_instructions = len(set(data['instructions']))  # Unique executed instructions
#             total_instructions = data['total_instructions']  # Total instructions from ELF
#             usage_percentage = (executed_instructions / total_instructions) * 100 if total_instructions > 0 else 0

#             f.write(f"Function: {func_name}\n")
#             f.write(f"Executed Instructions: {executed_instructions}\n")
#             f.write(f"Total Instructions: {total_instructions}\n")
#             f.write(f"Usage Percentage: {usage_percentage:.2f}%\n")
#             # Convert instruction addresses to hexadecimal format and sort them
#             hex_instructions = sorted([hex(addr) for addr in data['instructions']])
#             f.write(f"Executed Instruction Addresses: {hex_instructions}\n")
#             f.write("\n")

# def main(elf_file_path, coverage_file_path, output_file_path, disassembly_file_path):
#     # Create the objdump file
#     create_objdump(elf_file_path, disassembly_file_path)

#     # Parse the ELF and coverage files
#     functions = parse_elf_file(elf_file_path, disassembly_file_path)
#     coverage_data = parse_coverage_file(coverage_file_path)
#     function_coverage = match_instructions_to_functions(functions, coverage_data)
#     write_output_to_file(output_file_path, function_coverage)

# # Example usage
# elf_file_path = 'efw.elf'
# coverage_file_path = 'coverage_ubsan_bpdt_ese2.ezcov'
# output_file_path = 'output.txt'
# disassembly_file_path = 'efw.dump'
# main(elf_file_path, coverage_file_path, output_file_path, disassembly_file_path)

# endregion

# region old_code2

# import re
# import sys
# import subprocess
# from collections import defaultdict
# from elftools.elf.elffile import ELFFile

# def parse_ezcov(ezcov_file):
#     # Dictionary to hold function coverage data: {function_name: {'executed': int, 'total': int, 'executed_addresses': list}}
#     coverage_data = defaultdict(lambda: {'executed': 0, 'total': 0, 'executed_addresses': []})
    
#     with open(ezcov_file, 'r') as f:
#         for line in f:
#             line = line.strip()
#             if not line or line.startswith('#'):  # Skip empty lines or comments
#                 continue
            
#             # Parse each line of the coverage data
#             try:
#                 # Match the format: OFFSET, SIZE, [ADDRESS_SPACE]
#                 offset_str, size_str, address_space_str = line.split(',')
#                 offset = offset_str.strip()
#                 size = int(size_str.strip())
#                 address_space = address_space_str.strip().strip('[]').strip()

#                 # Default to "DEFAULT" if address space is empty
#                 function_name = address_space if address_space else "DEFAULT"

#                 # Update the coverage data
#                 coverage_data[function_name]['total'] += size
#                 coverage_data[function_name]['executed'] += size
#                 coverage_data[function_name]['executed_addresses'].append(offset)

#             except ValueError:
#                 # If a line does not match the expected format, we can skip it or log it
#                 print(f"Skipping invalid line: {line}")
#                 continue

#     return coverage_data

# def parse_elf(elf_file):
#     # Dictionary to hold function addresses and names
#     function_addresses = {}

#     with open(elf_file, 'rb') as f:
#         elf = ELFFile(f)

#         # Find the symbol table section (either .symtab or .dynsym)
#         symtab_section = elf.get_section_by_name('.symtab')
#         if not symtab_section:
#             symtab_section = elf.get_section_by_name('.dynsym')

#         if symtab_section:
#             # Iterate over symbols in the symbol table section
#             for symbol in symtab_section.iter_symbols():
#                 # If it's a function symbol, add it to the function_addresses dictionary
#                 if symbol['st_info'].type == 'STT_FUNC':  # It's a function symbol
#                     function_name = symbol.name
#                     function_addr = hex(symbol['st_value'])
#                     function_size = symbol['st_size']  # Get the size of the function
#                     function_addresses[function_addr] = {'name': function_name, 'size': function_size}

#     return function_addresses

# def parse_disassembly_file(elf_file_path):
#     """
#     Generate the disassembly from the ELF file using objdump and parse it to extract
#     functions with their size, total instructions, starting address, and detailed content.
#     """
#     functions = {}
#     current_function = None
#     current_function_content = []
#     total_size = 0
#     current_function_address = None

#     # Regex to match function labels (e.g., "0020364a <__isr_38_HW_DEV_5__>:")
#     function_label_regex = re.compile(r"^([0-9a-fA-F]+) <(.+)>:$")
#     # Regex to match instruction lines (e.g., "20364a: f3 0f 1e fb endbr32")
#     instruction_line_regex = re.compile(r"^\s*([0-9a-fA-F]+):\s+(([0-9a-fA-F]{2}\s?)+)\s+(.+)$")

#     try:
#         # Run objdump to generate the disassembly
#         objdump_output = subprocess.check_output(["objdump", "-d", elf_file_path], text=True)
#     except FileNotFoundError:
#         print("Error: objdump command not found. Please ensure it is installed.")
#         raise
#     except subprocess.CalledProcessError as e:
#         print(f"Error: Failed to generate disassembly. {e}")
#         raise

#     # Parse the objdump output line by line
#     for line in objdump_output.splitlines():
#         # Check if the line defines a new function
#         function_match = function_label_regex.match(line)
#         if function_match:
#             # Save the previous function's details
#             if current_function is not None:
#                 functions[current_function] = {
#                     "function_address": current_function_address,
#                     "size(in bytes)": total_size,
#                     "total_instructions": len(current_function_content),
#                     "func_content": current_function_content,
#                 }

#             # Start a new function
#             current_function_address = int(function_match.group(1), 16)  # Extract the starting address
#             current_function = function_match.group(2)  # Extract the function name
#             current_function_content = []
#             total_size = 0
#             continue

#         # Check if the line represents an instruction
#         instruction_match = instruction_line_regex.match(line)
#         if instruction_match:
#             line_address = int(instruction_match.group(1), 16)
#             instruction_bytes = instruction_match.group(2).strip().split()
#             instruction_size = len(instruction_bytes)
#             instruction_line = instruction_match.group(4).strip()

#             # Add the instruction details to the current function's content
#             current_function_content.append({
#                 "line_address": hex(line_address),
#                 "bytes": instruction_size,
#                 "line": instruction_line,
#             })

#             # Update the total size of the function
#             total_size += instruction_size

#     # Save the last function's details
#     if current_function is not None:
#         functions[current_function] = {
#             "function_address": current_function_address,
#             "size(in bytes)": total_size,
#             "total_instructions": len(current_function_content),
#             "func_content": current_function_content,
#         }

#     return functions

# def generate_report(coverage_data, function_addresses):
#     """
#     Generate a detailed report combining coverage data and disassembly function details.
#     """
#     # Create a list of report entries
#     report = []
    
#     for function_name, data in coverage_data.items():
#         if func_name == 'img_layout_validate_bpdt':
#             debug = True

#         executed = data['executed']
#         total = data['total']
#         executed_addresses = data['executed_addresses']
        
#         # Resolve function name by address
#         resolved_function_name = function_name
#         resolved_addresses = []
#         function_details = None

#         # Now, for each address, we will check which function it belongs to
#         for address in executed_addresses:
#             address_int = int(address, 16)  # Convert address to integer
#             for func_name, func_data in function_addresses.items():
#                 function_start = func_data["function_address"]
#                 function_end = function_start + func_data["size(in bytes)"]

#                 if function_start <= address_int < function_end:
#                     resolved_function_name = func_name
#                     resolved_addresses.append(address)
#                     function_details = func_data
#                     break
        
#         # Calculate usage percentage
#         if total > 0:
#             usage_percentage = (executed / total) * 100
#         else:
#             usage_percentage = 0.0
        
#         # Append to the report
#         report_entry = {
#             'function_name': resolved_function_name,
#             'executed': executed,
#             'total': total,
#             'usage_percentage': usage_percentage,
#             'executed_addresses': resolved_addresses
#         }
        
#         # Include detailed function information if available
#         if function_details:
#             report_entry.update({
#                 'function_address': hex(function_details["function_address"]),
#                 'size(in bytes)': function_details["size(in bytes)"],
#                 'total_instructions': function_details["total_instructions"],
#                 'func_content': function_details["func_content"]
#             })
        
#         report.append(report_entry)

#     # Sort by executed instructions (in descending order)
#     report.sort(key=lambda x: x['executed'], reverse=True)

#     return report

# def save_report(report, output_file):
#     with open(output_file, 'w') as f:
#         for entry in report:
#             f.write(f"Function: {entry['function_name']}\n")
#             f.write(f"Executed Instructions: {entry['executed']}\n")
#             f.write(f"Total Instructions: {entry['total']}\n")
#             f.write(f"Usage Percentage: {entry['usage_percentage']:.2f}%\n")
#             f.write(f"Executed Instruction Addresses: {entry['executed_addresses']}\n\n")

# def main(ezcov_file, elf_file, output_file):
#     print("Parsing Ezcov file...")
#     coverage_data = parse_ezcov(ezcov_file)
    
#     print("Parsing ELF file...")
#     function_addresses = parse_disassembly_file(elf_file)

#     print("Generating report...")
#     report = generate_report(coverage_data, function_addresses)
    
#     print(f"Saving report to {output_file}...")
#     save_report(report, output_file)

#     print("Done.")

# if __name__ == "__main__":
#     if len(sys.argv) != 4:
#         print("Usage: python script.py <ezcov_file> <elf_file> <output_file>")
#         sys.exit(1)

#     ezcov_file = sys.argv[1]
#     elf_file = sys.argv[2]
#     output_file = sys.argv[3]

#     main(ezcov_file, elf_file, output_file)

# endregion

import re
import sys
import subprocess
from collections import defaultdict
from elftools.elf.elffile import ELFFile

def parse_elf(elf_file):
    """
    Parse the ELF file to extract function addresses and details.
    """
    function_addresses = {}

    with open(elf_file, 'rb') as f:
        elf = ELFFile(f)

        # Find the symbol table section (either .symtab or .dynsym)
        symtab_section = elf.get_section_by_name('.symtab')
        if not symtab_section:
            symtab_section = elf.get_section_by_name('.dynsym')

        if symtab_section:
            # Iterate over symbols in the symbol table section
            for symbol in symtab_section.iter_symbols():
                if symbol['st_info'].type == 'STT_FUNC':  # It's a function symbol
                    function_name = symbol.name
                    function_addr = hex(symbol['st_value'])
                    function_size = symbol['st_size']
                    function_addresses[function_name] = {
                        "function_address": int(function_addr, 16),
                        "size(in bytes)": function_size,
                        "total_instructions": 0,  # Placeholder, will be updated later
                        "func_content": []  # Placeholder, will be updated later
                    }

    return function_addresses

def parse_disassembly_file(elf_file_path):
    """
    Generate the disassembly from the ELF file using objdump and parse it to extract
    functions with their size, total instructions, starting address, and detailed content.
    """
    functions = {}
    current_function = None
    current_function_content = []
    total_size = 0
    current_function_address = None

    # Regex to match function labels (e.g., "0020364a <__isr_38_HW_DEV_5__>:")
    function_label_regex = re.compile(r"^([0-9a-fA-F]+) <(.+)>:$")
    # Regex to match instruction lines (e.g., "20364a: f3 0f 1e fb endbr32")
    instruction_line_regex = re.compile(r"^\s*([0-9a-fA-F]+):\s+(([0-9a-fA-F]{2}\s?)+)\s+(.+)$")

    try:
        # Run objdump to generate the disassembly
        objdump_output = subprocess.check_output(["objdump", "-d", elf_file_path], text=True)
    except FileNotFoundError:
        print("Error: objdump command not found. Please ensure it is installed.")
        raise
    except subprocess.CalledProcessError as e:
        print(f"Error: Failed to generate disassembly. {e}")
        raise

    # Parse the objdump output line by line
    for line in objdump_output.splitlines():
        # Check if the line defines a new function
        function_match = function_label_regex.match(line)
        if function_match:
            # Save the previous function's details
            if current_function is not None:
                functions[current_function] = {
                    "function_address": current_function_address,
                    "size(in bytes)": total_size,
                    "total_instructions": len(current_function_content),
                    "func_content": current_function_content,
                }

            # Start a new function
            current_function_address = int(function_match.group(1), 16)  # Extract the starting address
            current_function = function_match.group(2)  # Extract the function name
            current_function_content = []
            total_size = 0
            continue

        # Check if the line represents an instruction
        instruction_match = instruction_line_regex.match(line)
        if instruction_match:
            line_address = int(instruction_match.group(1), 16)
            instruction_bytes = instruction_match.group(2).strip().split()
            instruction_size = len(instruction_bytes)
            instruction_line = instruction_match.group(4).strip()

            # Add the instruction details to the current function's content
            current_function_content.append({
                "line_address": hex(line_address),
                "bytes": instruction_size,
                "line": instruction_line,
            })

            # Update the total size of the function
            total_size += instruction_size

    # Save the last function's details
    if current_function is not None:
        functions[current_function] = {
            "function_address": current_function_address,
            "size(in bytes)": total_size,
            "total_instructions": len(current_function_content),
            "func_content": current_function_content,
        }
    # save functions to a file
    with open('functions.txt', 'w') as f:
        for func_name, func_data in functions.items():
            f.write(f"{func_name}: {func_data['function_address']}, {func_data['size(in bytes)']}, {func_data['total_instructions']}\n")

    return functions

def generate_report(ezcov_file, function_addresses):
    """
    Generate a detailed report combining coverage data and disassembly function details.
    Accumulates executed size and addresses for each function.
    """
    report_dict = {}

    with open(ezcov_file, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):  # Skip empty lines or comments
                continue

            try:
                # Parse the ezcov line: OFFSET, SIZE, [FUNCTION_NAME]
                offset_str, size_str, function_name = line.split(',')
                offset = int(offset_str.strip(), 16)
                size = int(size_str.strip())
                function_name = function_name.strip().strip('[]').strip()

                # Find the function in function_addresses
                if function_name in function_addresses:
                    func_data = function_addresses[function_name]
                    function_start = func_data["function_address"]
                    function_end = function_start + func_data["size(in bytes)"]

                    # Check if the offset falls within the function's range
                    if function_start <= offset < function_end:
                        if function_name not in report_dict:
                            # Initialize a new entry for the function
                            report_dict[function_name] = {
                                'function_name': function_name,
                                'function_address': hex(func_data["function_address"]),
                                'executed': 0,
                                'total': func_data["size(in bytes)"],
                                'usage_percentage': 0,
                                'executed_addresses': [],
                                'size(in bytes)': func_data["size(in bytes)"],
                                'total_instructions': func_data["total_instructions"],
                                'func_content': func_data["func_content"]
                            }

                        # Accumulate executed size and addresses
                        report_dict[function_name]['executed'] += size
                        report_dict[function_name]['executed_addresses'].append(hex(offset))

                        # Update usage percentage
                        report_dict[function_name]['usage_percentage'] = (
                            report_dict[function_name]['executed'] / func_data["size(in bytes)"]
                        ) * 100
                    else:
                        print(f"Offset {hex(offset)} not in range for function {function_name}")
                else:
                    print(f"Function {function_name} not found in function_addresses")

            except ValueError:
                print(f"Skipping invalid line: {line}")
                continue

    # Convert the dictionary to a sorted list of report entries
    report = sorted(report_dict.values(), key=lambda x: x['executed'], reverse=True)

    return report

def save_report(report, output_file):
    """
    Save the generated report to a file.
    """
    with open(output_file, 'w') as f:
        for entry in report:
            f.write(f"Function: {entry['function_name']}\n")
            f.write(f"Function Address: {entry['function_address']}\n")
            f.write(f"Executed Instructions: {entry['executed']}\n")
            f.write(f"Total Instructions: {entry['total']}\n")
            f.write(f"Usage Percentage: {entry['usage_percentage']:.2f}%\n")
            f.write(f"Executed Instruction Addresses: {entry['executed_addresses']}\n\n")

def main(ezcov_file, elf_file, output_file):
    """
    Main function to parse the ELF file, generate the report, and save it.
    """
    print("Parsing ELF file...")
    function_addresses = parse_disassembly_file(elf_file)

    print("Generating report...")
    report = generate_report(ezcov_file, function_addresses)
    
    print(f"Saving report to {output_file}...")
    save_report(report, output_file)

    print("Done.")

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python script.py <ezcov_file> <elf_file> <output_file>")
        sys.exit(1)

    ezcov_file = sys.argv[1]
    elf_file = sys.argv[2]
    output_file = sys.argv[3]

    main(ezcov_file, elf_file, output_file)