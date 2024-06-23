#!/bin/bash

cd $HOME

# Define the folder name and the Git repository URL
FOLDER_NAME="sfip.security.operation.team"
GIT_REPO_URL="https://github.com/intel-sandbox/sfip.security.operation.team"

# Check if the folder exists
if [ -d "$FOLDER_NAME" ]; then
    # The folder exists, so cd into it and perform a git pull
    cd "$FOLDER_NAME"
    git config pull.rebase true
    git pull
else
    # The folder does not exist, so perform a git clone
    git clone "$GIT_REPO_URL"
fi

sudo cp -r $HOME/$FOLDER_NAME/fuzzer_gen4 $HOME/ese1/core/
sudo chmod 777 $HOME/ese1/core/fuzzer_gen4/config/credentials.yaml