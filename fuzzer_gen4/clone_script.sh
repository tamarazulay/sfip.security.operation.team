#!/bin/bash

# Set the base directory
base_directory=~

# Clone 'fuzzer_ese1' folder 5 times to names 'fuzzer_ese2'-'fuzzer_ese6'
for i in {2..6}
do
  clone_name="fuzzer_ese${i}"
  clone_directory="${base_directory}/${clone_name}"

  # Check if the clone directory already exists
  if [ -d "${clone_directory}" ]; then
    echo "Error: ${clone_directory} already exists. Skipping."
  else
    cp -r "${base_directory}/fuzzer_ese1" "${clone_directory}"
    echo "Cloned 'fuzzer_ese1' to '${clone_directory}'"
  fi
done
