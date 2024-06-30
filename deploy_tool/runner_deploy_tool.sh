#!/bin/bash

# Define the repository URL and the directory names
REPO_URL="https://github.com/intel-sandbox/sfip.security.operation.team.git"
SFIP_SECOP_DIR="$HOME/sfip.security.operation.team"
DEPLOY_TOOL_DIR="$HOME/deploy_tool"
DEPLOYMENT_SCRIPT="deployment_tool.sh"

# Function to extract the version from a deployment_tool.sh file
extract_version() {
    grep '^VERSION=' "$1" | head -1 | cut -d'=' -f2
}

echo "Updating the deployment tool..."

# Check if sfip.security.operation.team directory exists
if [ -d "$SFIP_SECOP_DIR" ]; then
    # Navigate to the directory and attempt to update it
    cd "$SFIP_SECOP_DIR" || exit
    git stash
    git pull
    if [ $? -ne 0 ]; then
        echo "Git pull failed. Please check your repository access."
        exit 1
    fi
else
    # Clone the repository if the directory does not exist
    git clone "$REPO_URL" "$SFIP_SECOP_DIR"
    if [ $? -ne 0 ]; then
        echo "Git clone failed. Please check your repository access."
        exit 1
    fi
fi

# Check if the deploy_tool directory exists
if [ -d "$DEPLOY_TOOL_DIR" ]; then
    # Extract versions from both deployment_tool.sh files
    LOCAL_VERSION=$(extract_version "$DEPLOY_TOOL_DIR/$DEPLOYMENT_SCRIPT")
    REPO_VERSION=$(extract_version "$SFIP_SECOP_DIR/deploy_tool/$DEPLOYMENT_SCRIPT")

    # Compare the versions
    if [ "$LOCAL_VERSION" != "$REPO_VERSION" ]; then
        # Update the deploy_tool directory if versions do not match
        rm -rf "$DEPLOY_TOOL_DIR"
        cp -r "$SFIP_SECOP_DIR/deploy_tool" "$DEPLOY_TOOL_DIR"
    fi
else
    # Clone the deploy_tool directory if it does not exist
    cp -r "$SFIP_SECOP_DIR/deploy_tool" "$DEPLOY_TOOL_DIR"
fi

# Ensure the deployment_tool.sh script is executable
chmod +x "$DEPLOY_TOOL_DIR/$DEPLOYMENT_SCRIPT"

# Run the deployment_tool.sh script
"$DEPLOY_TOOL_DIR/$DEPLOYMENT_SCRIPT" "$@"
