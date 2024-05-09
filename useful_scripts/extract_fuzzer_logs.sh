#!/bin/bash

# Define the destination directory for the logs
destination_dir="fuzzer_logs"

# Create the destination directory if it doesn't exist
mkdir -p "$destination_dir"

# Loop through the directories ese1 to ese8
for i in {1..8}; do
    # Define the source path of the fuzzer.log file
    source_file="ese$i/core/fuzzer_gen4/fuzzer.log"
    
    # Check if the log file exists
    if [[ -f "$source_file" ]]; then
        # Copy the log file to the destination directory with a unique name
        cp "$source_file" "$destination_dir/fuzzer_ese$i.log"
    else
        echo "Log file not found: $source_file"
    fi
done

echo "All log files have been copied to $destination_dir"
