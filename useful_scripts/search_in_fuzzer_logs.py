import os

# Function to search for a string in a file
def search_in_file(base_folder, file_path, search_string):
    try:
        with open(file_path, 'r') as file:
            for line_num, line in enumerate(file, 1):
                if search_string in line:
                    print(f"Found in {base_folder} on line {line_num}: {line.strip()}")
    except FileNotFoundError:
        print(f"File not found: {file_path}")
    except Exception as e:
        print(f"An error occurred while reading {file_path}: {e}")

# Prompt the user to enter the string to search for
search_string = input("Enter the string to search for: ")

# Loop through the numbers 1 to 8 and search the string in each file
for i in range(1, 9):
    base_folder = f"ese{i}"
    file_path = os.path.expanduser(f"~/{base_folder}/core/fuzzer_gen4/fuzzer.log")
    search_in_file(base_folder, file_path, search_string)
