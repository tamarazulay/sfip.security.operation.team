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
mkdir -p $HOME/ese1
cd $HOME/ese1

# Initialize the repo with the given manifest name
repo init -u https://github.com/intel-restricted/firmware.security.ese.manifest -m "$MANIFEST_NAME"

# Create an expect script to handle the username and token prompts
repo sync

repo forall -c git lfs pull

# Ask the user if they need to run in ASAN mode
read -p "Do you need to run in ASAN mode? (y/n): " asan_mode

asan_mode=${asan_mode:-y}

if [ "$asan_mode" == "y" ]; then
    # Verify the branch with the user or let them type the desired branch
    read -p "Is 'private/hroash/asan2' the right branch for you? (y/n): " correct_branch

    correct_branch=${correct_branch:-y}

    if [ "$correct_branch" == "y" ]; then
        BRANCH_NAME="private/hroash/asan2"
    else
        read -p "Please type the desired branch: " BRANCH_NAME
    fi

    # Checkout to the specified branch in ~/ese1/core
    cd $HOME/ese1/core
    git checkout "$BRANCH_NAME"
    git lfs pull
    cd ..

    # Ask the user if they run LNL or standalone
    read -p "Do you run LNL or standalone? (lnl/standalone): " run_mode

    if [ "$run_mode" == "lnl" ]; then
        # Modify the file ~/ese1/cicd/simics/run_lnl_m.simics
        SIMICS_FILE=$HOME/ese1/cicd/simics/run_lnl_m.simics
        # Add the line at the top of the file
        if sed -i '1s/^/$ese_mia_sram_size=128*1024*32\n/' "$SIMICS_FILE"; then
            echo "Successfully updated $SIMICS_FILE."
        else
            echo "Failed to update $SIMICS_FILE !!!."
            read -p ""
        fi
    fi
fi

echo "Setup complete."
