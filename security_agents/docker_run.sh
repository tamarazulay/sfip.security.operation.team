#!/bin/bash

# Set environment variables
export http_proxy=http://proxy-dmz.intel.com:912/
export https_proxy=http://proxy-dmz.intel.com:912/

# Define the Docker image name
IMAGE_NAME="safe_image"

# Define the path to the .env file
# ENV_FILE=".env"

# # Check if the .env file exists
# if [ ! -f "$ENV_FILE" ]; then
#   echo "Error: .env file not found!"
#   exit 1
# fi

# Run the Docker container
docker run --rm -it -v ~/idan_agents:/app -u $(id -u):$(id -g) "$IMAGE_NAME" /bin/bash