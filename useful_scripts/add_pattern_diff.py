import re

def compare_and_fix_files_in_place(file1_path, file2_path):
    # Regular expression to detect the pattern
    pattern = re.compile(r" -D__FILE_NAME__=.*$")
    
    with open(file1_path, 'r', encoding='utf-8') as file1:
        lines1 = file1.readlines()
    
    with open(file2_path, 'r+', encoding='utf-8') as file2:
        lines2 = file2.readlines()

        # Go through both files line by line
        for i, (line1, line2) in enumerate(zip(lines1, lines2)):
            line1 = line1.rstrip("\n")
            line2 = line2.rstrip("\n")
            
            if line1 != line2:
                match = pattern.search(line1)
                if match and not pattern.search(line2):
                    # Update line2 with the missing pattern
                    lines2[i] = line2 + match.group(0) + "\n"

        # Rewind to the start of file2 and write the updated lines
        file2.seek(0)
        file2.writelines(lines2)
        file2.truncate()

    print(f"File {file2_path} has been updated in place.")

# Paths to input files
file1 = "corp10.ninja"  # Reference file
file2 = "corp13.ninja"  # File to update

# Run the script
compare_and_fix_files_in_place(file1, file2)
