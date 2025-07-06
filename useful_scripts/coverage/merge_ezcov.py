import os
import sys

def union_cov(folder_path):
    union_file = os.path.join(folder_path, "union.ezcov")
    union_cov = set()

    # Iterate through all *.ezcov files in the folder
    for file_name in os.listdir(folder_path):
        if file_name.endswith(".ezcov"):
            file_path = os.path.join(folder_path, file_name)
            try:
                with open(file_path, "r") as f:
                    union_cov |= set(f.readlines()[1:])  # Skip the first line (header)
            except FileNotFoundError:
                pass

    # Write the union of all coverage data to the union file
    with open(union_file, "w") as f:
        f.write('EZCOV VERSION: 1\n')
        for line in union_cov:
            f.write(line)

def main():
    if len(sys.argv) != 2:
        print("Usage: python merge_ezcov.py <folder_path>")
        sys.exit(1)

    folder_path = sys.argv[1]

    if not os.path.isdir(folder_path):
        print(f"Error: {folder_path} is not a valid directory.")
        sys.exit(1)

    union_cov(folder_path)
    print(f"Union of .ezcov files has been written to {os.path.join(folder_path, 'union.ezcov')}")

if __name__ == "__main__":
    main()
