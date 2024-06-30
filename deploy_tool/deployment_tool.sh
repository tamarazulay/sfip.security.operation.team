#!/bin/bash

VERSION=2.0.0

ESE_FOLDER_NAME="ese1"
BASE_ESE_FOLDER="$HOME/$ESE_FOLDER_NAME"
STARTING_CWD=$(pwd)

# Define ANSI color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

print() {
    local message="$1"
    local length=${#message}
    local header_footer=$(printf '=%.0s' $(seq 1 $length))
	
	echo
    echo "=====${header_footer}====="
    echo "     $message     "
    echo "=====${header_footer}====="
	echo

    cd "$STARTING_CWD"
}

print_error() {
    local msg="$1"
    echo -e "${RED}Error: ${msg}${NC}"
}

print_warning() {
    local msg="$1"
    echo -e "${YELLOW}Warning: ${msg}${NC}"
}

run_command() {
    # Execute the command passed as arguments to the function
    "$@"
    local status=$?

    # Check the exit status of the command
    if [ $status -ne 0 ]; then
        print_error "Failed to execute command: $@"
        exit 1
    fi
}

get_config_or_ask() {
    # Function to get a configuration value or ask the user
    local config_name="$1"
    local prompt_message="$2"
    local default_value="$3"
    local user_input

    # Check if the configuration variable (with CONFIG_ prefix) is set
    if [ -n "${!config_name}" ]; then
        # Use the value from the configuration file
        user_input="${!config_name}"
    else
        # Ask the user for input
        read -p "$prompt_message" user_input
        user_input=${user_input:-$default_value}
    fi

    # Export the variable without the CONFIG_ prefix
    local var_name="${config_name#CONFIG_}"
    export "$var_name"="$user_input"
}

load_config() {
    # Function to load configuration from a file
    local config_file="$1"
    if [ -f "$config_file" ]; then
        echo "Loading configuration from $config_file..."
        source "$config_file"
    fi
}

copy_new_peach() {
    print "Update Peach Fuzzer"

    # Define the source directory within WSL
    SOURCE_DIR="$HOME/sfip.security.operation.team/Peach_ESE_fuzzer"

    # Define the destination directory on the C: drive in Windows
    DEST_DIR="/mnt/c/Peach_ESE_fuzzer"

    # Check if the destination directory already exists
    if [ -d "$DEST_DIR" ]; then
        # Prompt the user for action, defaulting to 'yes' if Enter is pressed
        get_config_or_ask "CONFIG_OVERWRITE_PEACH_FOLDER" "The folder $DEST_DIR already exists. Do you want to delete it and copy the new one? (Y/n): " "n"

        # Default to 'yes' if the user presses Enter without any input
        OVERWRITE_PEACH_FOLDER=${OVERWRITE_PEACH_FOLDER:-y}

        # Convert the user input to lowercase
        OVERWRITE_PEACH_FOLDER=$(echo "$OVERWRITE_PEACH_FOLDER" | tr '[:upper:]' '[:lower:]')

        # If the user agrees, delete the existing directory
        if [[ "$OVERWRITE_PEACH_FOLDER" == "y" || "$OVERWRITE_PEACH_FOLDER" == "yes" ]]; then
            echo "Killing previously running EseFuzzer..."
            powershell.exe -Command "Get-Process EseFuzzer -ErrorAction SilentlyContinue | Stop-Process"
            echo "EseFuzzer.exe Killed"

            echo "Deleting existing folder..."
            run_command sudo rm -rf "$DEST_DIR"
            echo "Deleted existing Peach successfully."

        elif [[ "$OVERWRITE_PEACH_FOLDER" == "n" || "$OVERWRITE_PEACH_FOLDER" == "no" ]]; then
            echo "Copy operation aborted by user."
            return 1
        fi
    fi

    # Copy the folder from WSL to the C: drive
    echo "Copying $SOURCE_DIR ..."
    run_command cp -r "$SOURCE_DIR" "$DEST_DIR"
    echo "Copy operation completed successfully."
}

check_pyyaml_installed() {
    if pip show PyYAML > /dev/null; then
        echo "PyYAML is installed."
    else
        echo "PyYAML is not installed. Installing now..."
        run_command pip install PyYAML
    fi
}

download_ese_script() {
    # Configure git to use credential store
    git config --global credential.https://ubit-artifactory-il.intel.com.helper store

    # Create a new directory and enter it
    mkdir -p $HOME/ese1
    cd $HOME/ese1

    # Initialize the repo with the given manifest name
    run_command repo init -u https://github.com/intel-restricted/firmware.security.ese.manifest -m "$MANIFEST"

    run_command repo sync

    run_command repo forall -c git lfs pull

    # Ask the user if they need to run in ASAN mode
    get_config_or_ask "CONFIG_ASAN" "Do you need to run in ASAN mode? (y/n): " "n"

    ASAN=${ASAN:-y}
    if [ "$ASAN" == "y" ]; then
        # Verify the branch with the user or let them type the desired branch
        get_config_or_ask "CONFIG_ASAN_BRANCH_CHOICE" "Is 'private/hroash/asan2' the right branch for you? (y/n): " "n"

        ASAN_BRANCH_CHOICE=${ASAN_BRANCH_CHOICE:-y}
        if [ "$ASAN_BRANCH_CHOICE" == "y" ]; then
            BRANCH_NAME="private/hroash/asan2"
        else
            get_config_or_ask "CONFIG_ASAN_BRANCH" "Please type the desired branch: " "0"
            BRANCH_NAME="$ASAN_BRANCH"
        fi

        # Checkout to the specified branch in ~/ese1/core
        cd $HOME/ese1/core
        git checkout "$BRANCH_NAME"
        git lfs pull
        cd ..

        # Ask the user if they run LNL or standalone
        get_config_or_ask "CONFIG_ENV" "Do you run LNL or standalone? (lnl/standalone): " "standalone"

        if [ "$ENV" == "lnl" ]; then
            # Modify the file ~/ese1/cicd/simics/run_lnl_m.simics
            SIMICS_FILE=$HOME/ese1/cicd/simics/run_lnl_m.simics
            # Add the line at the top of the file
            if sed -i '1s/^/$ese_mia_sram_size=128*1024*32\n/' "$SIMICS_FILE"; then
                echo "Successfully updated $SIMICS_FILE."
            else
                print_error "Failed to update $SIMICS_FILE !!!."
                read -p ""
            fi
        fi
    fi

    echo "Setup complete."
}

download_ese() {
    print "Download ESE"

    # Define a list of available manifests
    manifests=("efwm-core_ult-base.xml" "efwm-core_ext_ult-base.xml" "efwm-osse_softrom_lnl_m-base.xml" "efwm-ese_soc_lnl_m-base.xml")

    # Display the list of manifests with numbers for selection
    echo "Please select a manifest to download:"
    echo "0) Enter a custom manifest name"
    for i in "${!manifests[@]}"; do
        echo "$((i+1))) ${manifests[$i]}"
    done

    # Prompt the user for a choice
    get_config_or_ask "CONFIG_MANIFEST_CHOICE" "Enter your choice (0-${#manifests[@]}): " "0"

    # Subtract 1 to get the corresponding index in the manifests array
    index=$((MANIFEST_CHOICE-1))

    # If the user selects "0", prompt for manual input
    if [[ "$MANIFEST_CHOICE" == "0" ]]; then
        get_config_or_ask "CONFIG_MANIFEST" "Enter the custom manifest name: " "0"

    elif [[ "$MANIFEST_CHOICE" -gt 0 && "$MANIFEST_CHOICE" -le "${#manifests[@]}" ]]; then
        MANIFEST="${manifests[$index]}"

    else
        echo "Invalid selection. Please try again."
        return 1 # Exit the function with an error status
    fi

    echo "You selected: $MANIFEST"

    download_ese_script
}

get_updated_fuzzer() {
    cd $HOME

    # Define the folder name and the Git repository URL
    FOLDER_NAME="sfip.security.operation.team"
    GIT_REPO_URL="https://github.com/intel-sandbox/sfip.security.operation.team"

    # Check if the folder exists
    if [ -d "$FOLDER_NAME" ]; then
        # The folder exists, so cd into it and perform a git pull
        cd "$FOLDER_NAME"
        git config pull.rebase true
        run_command git pull
    else
        # The folder does not exist, so perform a git clone
        run_command git clone "$GIT_REPO_URL"
    fi

    run_command sudo cp -r $HOME/$FOLDER_NAME/fuzzer_gen4 $HOME/ese1/core/
    run_command sudo chmod 777 $HOME/ese1/core/fuzzer_gen4/config/credentials.yaml
}

get_fuzzer() {
	print "Download Fuzzer"

    get_updated_fuzzer

	print "Update Credentials"
    
	# Check if PyYAML is installed
    check_pyyaml_installed

    if [ -z "$CONFIG_FILE" ]; then
        # If the CONFIG_FILE is not set, run the Python script with user interaction
        python "$HOME/deploy_tool/update_credentials.py" peach
    else
        # If the CONFIG_FILE is set, pass it as an argument instead of user interaction
        python "$HOME/deploy_tool/update_credentials.py" peach --ip "$CONFIG_IP" --host_name "$CONFIG_HOST_NAME" --password "$CONFIG_PASSWORD"
    fi

    copy_new_peach
}

# List of default build commands
declare -a build_commands=(
    "./build.sh -c release -u aslr -r"
    "./build.sh -c release -u aslr -d ubsan_sanitize -r"
    "./build.sh -c release -u aslr -o build_no_instru -r"
    "./build.sh -c simics_release -u aslr -r"
    "./build.sh -c ult -u aslr -r"
    "./build.sh -c simics_release -u aslr -d ubsan_sanitize -r"
    "./build.sh -c release -u aslr -r"
    "./build.sh -c e2e2 -u aslr -r"
    "./build.sh -c e2e2 -u aslr -d ubsan_sanitize -r"
    "./build.sh -c simics_release -u aslr -d asan -r"
	"./build.sh -c e2e2 -u aslr -d asan -r"
    # Add more default build commands as needed
)

prompt_build_command() {
    # Function to display build commands in sections and prompt for user selection
    echo "Select a build command to run or enter 0 for a custom command:"

    # Arrays to hold commands for each sanitizer category
    local no_sanitizer_commands=()
    local ubsan_commands=()
    local asan_commands=()

    # Populate the arrays based on the presence of sanitizer flags
    for cmd in "${build_commands[@]}"; do
        if [[ "$cmd" == *"-d ubsan_sanitize"* ]]; then
            ubsan_commands+=("$cmd")
        elif [[ "$cmd" == *"-d asan"* ]]; then
            asan_commands+=("$cmd")
        else
            no_sanitizer_commands+=("$cmd")
        fi
    done

    # Display the custom command option
    echo "[0] Enter a custom build command"

    # Display the commands in sections with numbers starting from 1
    local index=1
    echo "No Sanitizers:"
    for cmd in "${no_sanitizer_commands[@]}"; do
        echo "[$index] $cmd"
        ((index++))
    done

    echo "UBSan:"
    for cmd in "${ubsan_commands[@]}"; do
        echo "[$index] $cmd"
        ((index++))
    done

    echo "ASan:"
    for cmd in "${asan_commands[@]}"; do
        echo "[$index] $cmd"
        ((index++))
    done

    # Prompt for user selection
    get_config_or_ask "CONFIG_BUILD_COMMAND_CHOICE" "Enter the number of the command you wish to run: " "0"

    # Flatten the arrays for easy indexing
    local all_commands=("custom" "${no_sanitizer_commands[@]}" "${ubsan_commands[@]}" "${asan_commands[@]}")

    if [[ "$BUILD_COMMAND_CHOICE" == "0" ]]; then
        # Prompt the user to enter their custom build command
        get_config_or_ask "CONFIG_BUILD_COMMAND" "Enter your custom build command: " "0"
        user_input_build_cmd=$BUILD_COMMAND

    elif [[ "$BUILD_COMMAND_CHOICE" =~ ^[1-9][0-9]*$ ]] && [ "$BUILD_COMMAND_CHOICE" -le "${#all_commands[@]}" ]; then
        # Adjust the index by subtracting 1 because of the custom command at index 0
        user_input_build_cmd=${all_commands[$BUILD_COMMAND_CHOICE]}
    else
        print_warning "Invalid selection. Please try again."
        prompt_build_command
    fi
}

compile() {
	print "Compile"
	
	local starting_cwd=$(pwd)
    
    cd $BASE_ESE_FOLDER

    # Loop to allow re-compilation based on user input
    while true; do
        prompt_build_command        

        echo "You selected: $user_input_build_cmd"

        temp_output="temp_output.txt"

        # Run the Docker command with the user's build command
        run_command docker run --pull=missing --rm -v "$BASE_ESE_FOLDER:/build:z" \
                -v ~/.ssh:/home/builder/.ssh/:z \
                -v "$BASE_ESE_FOLDER/.builder_history:/home/builder/.bash_history" \
                -w /build/core --entrypoint /bin/bash \
                --hostname "$BASE_ESE_FOLDER" \
                ger-registry.caas.intel.com/sfip-sw/efw-build:22.04 \
                $user_input_build_cmd | tee "$temp_output"

        # Read the last line of the command output
        last_line=$(tail -n 1 "$temp_output")

        # Check if the last line indicates a successful compilation
        if [[ "$last_line" == *"create full image SPI_image.bin"* ]]; then    # TODO
            echo "Compilation succeeded."
        else
            echo "Compilation failed or success message not found."
            exit 1
        fi

        # Clean up the temporary file
        rm "$temp_output"

        # Ask the user if they want to compile again
        get_config_or_ask "CONFIG_COMPILE_AGAIN" "Do you want to compile again? (y/n): " "n"

        # Check if the user input is 'n' or 'no' (case insensitive)
        if [[ "$COMPILE_AGAIN" =~ ^[Nn]o?$ ]]; then
            break
        fi
    done

	cd "$starting_cwd"
}

open_simics() {
    print "Open Simics"
    
    echo "Run simics manually using:"
    echo "python ese1/cicd/simics/start_simics_docker.py -s run_lnl_m.simics -p 1235"
    echo "or"
    echo "python ese1/cicd/simics/start_simics_docker.py -s run_ideal_standalone.simics -p 1235"
    read -p "Press Enter to continue..."
    # python open_simics.py
}

ask_for_num_of_instances() {
    default_instances_num=1

    # Prompt the user for input with a default value
    get_config_or_ask "CONFIG_NUM_OF_INSTANCES" "Enter number of instances or press Enter for [$default_instances_num]: " "$default_instances_num"

    # Use the default value if no input was provided
    NUM_OF_INSTANCES=${NUM_OF_INSTANCES:-$default_instances_num}

    # Check if the input is a valid number
    if ! [[ "$NUM_OF_INSTANCES" =~ ^[0-9]+$ ]]; then
        print_warning "Error: Please enter a valid number."
        ask_for_num_of_instances  # Recursive call to ask again
    else
        num=$NUM_OF_INSTANCES
    fi

    num_of_instances=$num
}

clone_script() {
    # Set the base directory
    base_directory=$HOME
    base_name="ese"
    folder_to_clone="${base_directory}/${base_name}1"

    run_command sudo chown -R secop:secop "${folder_to_clone}"

    # Clone 'ese1' folder 5 times to names 'ese2'-'ese6'
    for ((i = 2; i <= num_of_instances; i++))
    do
    clone_name="${base_name}${i}"
    clone_directory="${base_directory}/${clone_name}"

    # Check if the clone directory already exists
    if [ -d "${clone_directory}" ]; then
        echo "Removing existing directory: ${clone_directory}"
        run_command sudo rm -fr "${clone_directory}"
    fi

    run_command sudo cp -r $folder_to_clone "${clone_directory}"
    echo "Cloned '${folder_to_clone}' to '${clone_directory}'"
    run_command sudo chown -R secop:secop "${clone_directory}"
    done
}

clone() {
	print "Clone"
	
    run_command sudo chown -R secop:secop "$BASE_ESE_FOLDER"

    print_warning "If you have some manual changes to do in the code, this is the time!"

    ask_for_num_of_instances

    clone_script
}

choose_yaml_file() {
    local base_dir="$HOME/ese1/core/fuzzer_gen4/config"
    local yaml_files=($(find "$base_dir" -type f -name "*.yaml" ! -name "credentials.yaml" | sort))
    local index=1
    local choice
    local selected_yaml
    local previous_dir=""

    echo "Available YAML configuration files:"
    echo "0) Enter path manually"
    for yaml_file in "${yaml_files[@]}"; do
        # Extract the relative path from the "config" subdirectory
        local relative_path="${yaml_file#$base_dir/}"
        # Get the directory name of the current file
        local current_dir=$(dirname "$relative_path")

        # If the current directory is different from the previous one, print a blank line
        if [[ "$current_dir" != "$previous_dir" ]] && [[ "$previous_dir" != "" ]]; then
            echo ""
        fi
        previous_dir="$current_dir"

        echo "$index) $relative_path"
        index=$((index+1))
    done

    get_config_or_ask "CONFIG_YAML_FILE_CHOICE" "Select a YAML file by number (1-${#yaml_files[@]}): " "0"

    # Check if the user wants to enter the path manually
    if [[ "$YAML_FILE_CHOICE" == "0" ]]; then
        get_config_or_ask "CONFIG_YAML_FILE" "Enter the path to your YAML file -  $base_dir/" "0"

        if [[ -f "${base_dir}/${YAML_FILE}" ]] && [[ "$YAML_FILE" == *.yaml ]]; then
            echo "You have selected: config/$YAML_FILE"
        else
            print_error "Invalid file path or file is not a YAML file. Exiting."
            exit 1
        fi
    elif [[ $YAML_FILE_CHOICE =~ ^[0-9]+$ ]] && [ "$YAML_FILE_CHOICE" -ge 1 ] && [ "$YAML_FILE_CHOICE" -le "${#yaml_files[@]}" ]; then
        selected_yaml="${yaml_files[$((YAML_FILE_CHOICE-1))]}"
        # Extract the relative path from the "config" subdirectory for the selected file
        YAML_FILE="${selected_yaml#$base_dir/}"
        echo "You have selected: config/$YAML_FILE"
    else
        print_error "Invalid selection. Exiting."
        exit 1
    fi

    # Save the selected YAML file path in a variable, including the "config/" prefix
    YAML_FILE_PATH="config/$YAML_FILE"
}

inject_seed_or_iter_num() {
    echo

    # Prompt the user for a seed value
    get_config_or_ask "CONFIG_SEED" "Enter a seed value (or press Enter/-1 to skip): " "-1"

    # Check if the seed was provided
    if [[ -n "$SEED" && "$SEED" != "-1" ]]; then
        echo "Seed provided: $SEED"

        # Prompt the user for an iteration number
        get_config_or_ask "CONFIG_ITERATION_NUMBER" "Enter an iteration number (or press Enter/-1 to skip): " "-1"

        # Check if the iteration number was provided
        if [[ -n "$ITERATION_NUMBER" && "$ITERATION_NUMBER" != "-1" ]]; then
            if ! [[ "$ITERATION_NUMBER" =~ ^[0-9]+$ ]]; then
                echo "Error: Iteration number must be a positive integer."
                exit 1
            fi
            echo "Iteration number provided: $ITERATION_NUMBER"
        else
            echo "No iteration number provided. Continuing without an iteration number."
        fi
    else
        echo "No seed provided. Continuing without a seed."
    fi
}

deploy() {
	print "Deploy"

    choose_yaml_file
    inject_seed_or_iter_num

    echo "Killing previously running EseFuzzer..."
    powershell.exe -Command "Get-Process EseFuzzer -ErrorAction SilentlyContinue | Stop-Process"
    echo "EseFuzzer.exe Killed"

    # Path to your PowerShell script
    ps1_script_path="run_instances.ps1"
    if [ ! -f "$ps1_script_path" ]; then
        # If the file does not exist, use the alternative path
        ps1_script_path="deploy_tool/run_instances.ps1"
    fi

    # Arguments to pass to the PowerShell script
    start_number=1
    end_number=$num_of_instances
    config_file_path=$YAML_FILE_PATH

    # Prompt the user for the type of instrumentation to inject
    default_instrument="no_instrument"
    get_config_or_ask "CONFIG_INSTRUMENT_TYPE" "Enter type of instrumentation to inject (asan / ubsan / no_instrument) or press Enter for [$default_instrument]: " "None"

	# Run the PowerShell script using Windows PowerShell and pass the arguments
	# Construct the command
    command="powershell.exe -ExecutionPolicy Bypass -File \"$ps1_script_path\" \"$start_number\" \"$end_number\" \"$config_file_path\" \"$INSTRUMENT_TYPE\""

    # Append the seed to the command if provided
    if [[ -n "$seed" ]]; then
        command+=" \"$seed\""
    fi

    # Append the iteration number to the command if provided
    if [[ -n "$iteration_number" ]]; then
        command+=" \"$iteration_number\""
    fi

    # Print the command
    echo "Executing command: $command"

    # Execute the command
    eval $command
}

is_zabbix_agent_running() {
    status=$(sudo service zabbix-agent status)
    if echo "$status" | grep -q "running"; then
        return 0
    else
        return 1
    fi
}

start_zabbix() {
    print "Zabbix"

    # Check if Zabbix agent is running
    if ! is_zabbix_agent_running; then
        echo "Zabbix agent is not running. Starting Zabbix agent..."
        # Start the Zabbix agent service
        sudo service zabbix-agent start

        # Check if the Zabbix agent started successfully
        if is_zabbix_agent_running; then
            echo "Zabbix agent started successfully."
        else
            print_warning "Failed to start Zabbix agent."
        fi
    else
        echo "Zabbix agent is already running."
    fi
}

remove_directory() {
    print "Remove existing ese1"

    local DIR=$1
    local MOUNT_POINT="$BASE_ESE_FOLDER/core/fuzzer_gen4"

    # Unmount the filesystem
    if mountpoint -q "$MOUNT_POINT"; then
        echo "Unmounting $MOUNT_POINT"
        run_command sudo umount "$MOUNT_POINT"
        echo "Unmounted successfully."
    fi

    # Check if the directory exists
    if [ -d "$DIR" ]; then
        echo "Removing directory: $DIR"
        run_command sudo rm -rf "$DIR"
        echo "Directory removed successfully."
    else
        echo "ese1 Directory does not exist or has already been removed."
    fi
}

export_clang() {
    print "Export CC=clang"

    # Define the path to the build.sh file
    BUILD_SH_FILE="$BASE_ESE_FOLDER/core/build.sh"

    # Prompt the user to ask if they want to use clang as the compiler
    get_config_or_ask "CONFIG_USE_CLANG" "Do you want to use clang as the compiler? (y/n): " "y"

    # Convert the user input to lowercase
    USE_CLANG=$(echo "$USE_CLANG" | tr '[:upper:]' '[:lower:]')

    # Default to 'yes' if the user presses Enter without any input
    USE_CLANG=${USE_CLANG:-y}

    # If the user wants to use clang, modify the build.sh file
    if [[ "$USE_CLANG" == "y" || "$USE_CLANG" == "yes" ]]; then
        # Use sed to modify the CC line in build.sh to use clang
        run_command sed -i 's/CC=${CC:-gcc}/CC=${CC:-clang}/' "$BUILD_SH_FILE"
        echo "Compiler set to clang in build.sh."
    fi
}

enable_ubsan() {
    print "UBSAN Enablement"

    # Define the CMake file path
    CMAKE_FILE_PATH="$BASE_ESE_FOLDER/core/fw/no_prod/modules_config.cmake"

    # Define the pattern to search for
    PATTERN="efw_config(SANITIZER_HALT   ubsan"

    # Extract the current value (ON or OFF)
    CURRENT_VALUE=$(sed -n "/$PATTERN/,/)/p" "$CMAKE_FILE_PATH" | grep -o "ON\|OFF")

    # Check if the current value was found
    if [ -z "$CURRENT_VALUE" ]; then
        print_error "The UBSAN enablement pattern was not found in the CMake file."
        return
    fi

    # Ask the user if they want to change the value
    echo "The current value for UBSAN SANITIZE is $CURRENT_VALUE."
    get_config_or_ask "CONFIG_ENABLE_UBSAN" "Press Enter or type 'y' to toggle to ON, any other key to toggle to OFF: " "n"

    # Determine the new value based on user input
    NEW_VALUE="OFF"
    if [ -z "$ENABLE_UBSAN" ] || [[ "$ENABLE_UBSAN" =~ ^[Yy]$ ]]; then
        NEW_VALUE="ON"
    fi

    # Replace the value in the CMake file
    sed -i.bak -z "s/\($PATTERN[^\)]*\) \(ON\|OFF\)\(.*\)/\1 $NEW_VALUE\3/" "$CMAKE_FILE_PATH"

    # Inform the user of the change
    echo "The value for UBSAN SANITIZE is now $NEW_VALUE."
}

enable_asan() {
    if [ "$ASAN" == "y" ]; then

        print "ASAN Enablement"

        # Define the CMake file path
        CMAKE_FILE_PATH="$BASE_ESE_FOLDER/core/fw/no_prod/modules_config.cmake"

        # Define the pattern to search for
        PATTERN="efw_config(ASAN_HALT   asan"

        # Extract the current value (ON or OFF)
        CURRENT_VALUE=$(sed -n "/$PATTERN/,/)/p" "$CMAKE_FILE_PATH" | grep -o "ON\|OFF")

        # Check if the current value was found
        if [ -z "$CURRENT_VALUE" ]; then
            print_error "The ASAN enablement pattern was not found in the CMake file."
            return
        fi

        # Ask the user if they want to change the value
        echo "The current value for ASAN HALT is $CURRENT_VALUE."
        get_config_or_ask "CONFIG_ENABLE_ASAN" "Press Enter or type 'y' to toggle to ON, any other key to toggle to OFF: " "n"

        # Determine the new value based on user input
        NEW_VALUE="OFF"
        if [ -z "$ENABLE_ASAN" ] || [[ "$ENABLE_ASAN" =~ ^[Yy]$ ]]; then
            NEW_VALUE="ON"
        fi

        # Replace the value in the CMake file
        sed -i.bak -z "s/\($PATTERN[^\)]*\) \(ON\|OFF\)\(.*\)/\1 $NEW_VALUE\3/" "$CMAKE_FILE_PATH"

        # Inform the user of the change
        echo "The value for ASAN HALT is now $NEW_VALUE."
    fi
}

check_and_setup_repo() {
    print "Check repo command"

    if ! command -v repo &> /dev/null; then
        echo "'repo' command not found. Run ./dev_tools.sh to set up 'repo' command."
        exit 1
    else
        echo "'repo' command is already installed."
    fi
}

copy_new_log_server() {
    print "Update Log Server Code"

    # Define the source directory within WSL
    SOURCE_DIR="$HOME/sfip.security.operation.team/log_server"

    # Define the destination directory on the C: drive in Windows
    DEST_DIR="/mnt/c/log_server"

    # Variable to track if the copy operation was performed
    should_compile=false

    # Check if the destination directory already exists
    if [ -d "$DEST_DIR" ]; then
        # Prompt the user for action, defaulting to 'yes' if Enter is pressed        
        get_config_or_ask "CONFIG_COPY_UPDATED_LOG_SERVER" "The folder $DEST_DIR already exists. Do you want to delete it and copy the new one? (Y/n): " "y"

        # Default to 'yes' if the user presses Enter without any input
        COPY_UPDATED_LOG_SERVER=${COPY_UPDATED_LOG_SERVER:-y}

        # Convert the user input to lowercase
        COPY_UPDATED_LOG_SERVER=$(echo "$COPY_UPDATED_LOG_SERVER" | tr '[:upper:]' '[:lower:]')

        # If the user agrees, delete the existing directory
        if [[ "$COPY_UPDATED_LOG_SERVER" == "y" || "$COPY_UPDATED_LOG_SERVER" == "yes" ]]; then
            # ask the user if to backup the exist data.csv
            backup_log_server_data

            echo "Deleting existing folder..."
            run_command sudo rm -rf "$DEST_DIR"
            echo "Deleted existing Log Server successfully."
            should_compile=true

        elif [[ "$COPY_UPDATED_LOG_SERVER" == "n" || "$COPY_UPDATED_LOG_SERVER" == "no" ]]; then
            echo "Copy operation aborted by user."
            return 0
        fi
    else
        # If the directory does not exist, we will copy and compile
        should_compile=true
    fi

    # Copy the folder from WSL to the C: drive
    echo "Copying $SOURCE_DIR ..."
    run_command cp -r "$SOURCE_DIR" "$DEST_DIR"
    echo "Copy operation completed successfully."
    should_compile=true

    # Ask the user if they want to compile, only if the copy operation wasn't performed
    if [ "$should_compile" == false ]; then
        get_config_or_ask "CONFIG_COMPILE_LOG_SERVER" "Do you want to compile the Log Server files? (Y/n): " "y"
        COMPILE_LOG_SERVER=${COMPILE_LOG_SERVER:-y}
        COMPILE_LOG_SERVER=$(echo "$COMPILE_LOG_SERVER" | tr '[:upper:]' '[:lower:]')

        if [[ "$COMPILE_LOG_SERVER" == "n" || "$COMPILE_LOG_SERVER" == "no" ]]; then
            echo "Compilation skipped by user."
            return 0
        fi
    fi

    # Compile Log Server Files
    cd $DEST_DIR
    powershell.exe -Command "dotnet build"
}

backup_log_server_data() {
    # Define the filename you want to check (replace 'data.csv' with the actual file name)
    FILENAME="data.csv"

    # Define the Windows Desktop path
    DESKTOP_PATH="/mnt/c"

    # Define the folder path where the file is located
    FOLDER_PATH="$DESKTOP_PATH/log_server"

    # Full path to the file
    FILE_PATH="$FOLDER_PATH/$FILENAME"

    # Check if the file exists
    if [ -f "$FILE_PATH" ]; then
        while true; do
            # Prompt the user for backup
            get_config_or_ask "CONFIG_BACKUP_LOG_SERVER_DATA" "The file $FILENAME exists on the Server files. Do you want to back it up before overwriting? (y/n) [y]: " "y"
            
            BACKUP_LOG_SERVER_DATA=${BACKUP_LOG_SERVER_DATA:-y} # Set default value to 'y' if no input is given

            # Check the user's answer
            case $BACKUP_LOG_SERVER_DATA in
                [Yy]* | "" )
                    # Create a backup directory if it doesn't exist
                    BACKUP_DIR="$DESKTOP_PATH/log_server_data_backup"
                    mkdir -p "$BACKUP_DIR"

                    # Create a backup of the file with a timestamp
                    TIMESTAMP=$(date +%d_%m_%Y_%H_%M_%S)
                    cp "$FILE_PATH" "$BACKUP_DIR/${FILENAME}_backup_$TIMESTAMP.csv"
                    echo "Backup created at $BACKUP_DIR/${FILENAME}_backup_$TIMESTAMP.csv"
                    break # Exit the loop after successful backup
                    ;;
                [Nn]* )
                    echo "No backup will be created. Proceeding to overwrite the files..."
                    break # Exit the loop and continue with the script
                    ;;
                * )
                    print_warning "Invalid response. Please answer 'y' for yes or 'n' for no."
                    # The loop will continue, prompting the user again
                    ;;
            esac
        done
    fi
}

deploy_log_server() {
    # Path to your PowerShell script
    server_path="C:\\log_server\\LogServer\\bin\\Debug\\LogServer.exe"

    # Default IP address
    default_ip="10.12.229.32"

    # Ask the user for an IP address with a default value
    get_config_or_ask "CONFIG_LOG_SERVER_IP" "Enter the IP address for the Log Server [$default_ip]: " "$default_ip"

    LOG_SERVER_IP=${LOG_SERVER_IP:-$default_ip} # If the user presses Enter, use the default IP

    # Run the PowerShell script using Windows PowerShell and pass the arguments
    # Construct the command
    command="cmd.exe /C \"$server_path\" \"$LOG_SERVER_IP\""

    # Print the command
    echo "Executing command: $command"

    # Execute the command
    eval $command
}

main_flow() {
    check_and_setup_repo
    start_zabbix
    remove_directory "$BASE_ESE_FOLDER"
    download_ese
    get_fuzzer
    enable_ubsan
    enable_asan
    export_clang
    compile
    open_simics
    clone
    deploy
}

clone_deploy_flow() {
    start_zabbix
    clone
    deploy
}

only_deploy_flow() {
    start_zabbix
    ask_for_num_of_instances
    deploy
}

only_clone_flow() {
    clone
}

update_fuzzer_flow() {
    get_fuzzer
    print "Flow Completed, For deploy Rerun. ONLY ESE1 has been updated!"
}

only_compile_flow() {
    enable_ubsan
    enable_asan
    export_clang
    compile
}

update_and_deploy_log_server_flow() {
    print "Update & Deploy Log Server"
    copy_new_log_server
    deploy_log_server
}

deploy_log_server_flow() {
    print "Deploy Log Server"
    deploy_log_server
}

main() {
    print "Fuzzer Deployment Tool"
    echo "===== Version: ${VERSION} ====="
    echo

    # Check if a configuration file was provided as an argument
    if [ "$#" -eq 1 ]; then
        CONFIG_FILE="$1"
        load_config "$CONFIG_FILE"
    fi

    echo "Select the flow you want to run:"
    echo "1) Main Flow, Download everything from scratch & Deploy"
    echo "2) Clone & Deploy Flow, Clone existing ese1 & Deploy"
    echo "3) ONLY Update Peach & Fuzzer"    
    echo "4) ONLY Clone Flow"
    echo "5) ONLY Deploy Flow"
    echo "6) ONLY Compile Flow"
    echo "7) Update & Deploy Log Server"
    echo "8) Deploy Log Server"

    get_config_or_ask "CONFIG_FLOW" "Enter your choice (1-8): " "0"

    case $FLOW in
        1)
            main_flow
            ;;
        2)
            subflow
            ;;
        3)
            update_fuzzer_flow
            ;;
        4)
            only_clone_flow
            ;;
        5)
            only_deploy_flow
            ;;
        6)
            only_compile_flow
            ;;
        7)
            update_and_deploy_log_server_flow
            ;;
        8)
            deploy_log_server_flow
            ;;
        *)
            print_error "Invalid choice. Exiting."
            exit 1
            ;;
    esac
}

main "$@"
