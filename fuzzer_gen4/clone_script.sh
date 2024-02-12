#!/bin/bash

# Set the base directory
base_directory=~

# Set the default number of clones to 5
num_clones=5

# Check if the user provided a custom number of clones
if [ $# -eq 1 ]; then
    num_clones=$1
fi

# Validate that the user input is a number
if ! [[ "$num_clones" =~ ^[0-9]+$ ]]; then
    echo "Error: Please provide a valid number for the clones."
    exit 1
fi

base_name="ese"

# Clone 'fuzzer_ese1' folder 5 times to names 'fuzzer_ese2'-'fuzzer_ese6'
for ((i = 2; i <= num_clones; i++))
do
  clone_name="${base_name}${i}"
  clone_directory="${base_directory}/${clone_name}"

  # Check if the clone directory already exists
  if [ -d "${clone_directory}" ]; then
    echo "Removing existing directory: ${clone_directory}"
    rm -fr "${clone_directory}"
  fi

  cp -r "${base_directory}/${base_name}1" "${clone_directory}"
  echo "Cloned '${base_name}' to '${clone_directory}'"
done
