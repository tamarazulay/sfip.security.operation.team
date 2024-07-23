import os
import time

def clean_and_count_heartbeats(directory, script_name):
    current_time = time.time()
    one_hour_ago = current_time - 3600  # 3600 seconds in one hour
    valid_files_count = 0

    # List all files in the directory
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)

        # Skip directories and the script file itself
        if os.path.isdir(file_path) or filename == script_name:
            continue

        with open(file_path, 'r') as file:
            timestamp = file.read().strip()

            # If the file is empty or the timestamp is not a number, consider it valid
            if not timestamp or not timestamp.isdigit():
                valid_files_count += 1
                continue

            # If the timestamp is more than one hour old, remove the file
            if float(timestamp) < one_hour_ago:
                os.remove(file_path)
            else:
                valid_files_count += 1

    return valid_files_count

# Use the current working directory
current_directory = os.getcwd()
# Get the name of the script file
script_name = os.path.basename(__file__)
count = clean_and_count_heartbeats(current_directory, script_name)
print(count)
