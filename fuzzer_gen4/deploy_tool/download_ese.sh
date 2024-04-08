#!/bin/bash

# Check if the correct number of arguments is provided
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 <manifest_name>"
    exit 1
fi

# Assign arguments to variables
MANIFEST_NAME=$1

# Configure git to use credential store
git config --global credential.https://ubit-artifactory-il.intel.com.helper store

# Create a new directory and enter it
mkdir -p ~/ese1
cd ~/ese1

# Initialize the repo with the given manifest name
repo init -u https://github.com/intel-restricted/firmware.security.ese.manifest -m "$MANIFEST_NAME"

# Create an expect script to handle the username and token prompts
repo sync

repo forall -c git lfs pull
