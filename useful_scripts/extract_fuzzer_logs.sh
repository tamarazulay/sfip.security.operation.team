#!/bin/bash

# Define the destination directory for the logs
destination_dir="fuzzer_logs"

# Create the destination directory if it doesn't exist
mkdir -p "$destination_dir"

# Loop through the directories ese1 to ese8
for i in {1..8}; do
    # Define the source path of the fuzzer.log file
    source_file="ese$i/core/fuzzer_gen4/fuzzer.log"
    # Define the source path of the esesbx.ese.qemu file
    qemu_file="ese$i/simics_logs/esesbx.ese.qemu.log"
    
    # Check if the log file exists
    if [[ -f "$source_file" ]]; then
        cp "$source_file" "$destination_dir/fuzzer_ese$i.log"
    else
        echo "Log file not found: $source_file"
    fi

    # Check if the qemu file exists
    if [[ -f "$qemu_file" ]]; then
        cp "$qemu_file" "$destination_dir/esesbx_ese$i.qemu.log"
    else
        echo "QEMU file not found: $qemu_file"
    fi

    # Copy all coverage_test_* directories if they exist
    coverage_dirs=(ese$i/simics_logs/coverage_test_*)
    for dir in "${coverage_dirs[@]}"; do
        if [[ -d "$dir" ]]; then
            dest_cov_dir="$destination_dir/ese${i}_$(basename "$dir")"
            cp -r "$dir" "$dest_cov_dir"
        fi
    done
done

echo "All log, QEMU, and coverage_test_* files have been copied to $destination_dir"