#!/bin/bash

VERSION=3.0.7

ESE_FOLDER_NAME="ese1"
BASE_ESE_FOLDER="$HOME/$ESE_FOLDER_NAME"
FUZZER_GEN4_DIR="$BASE_ESE_FOLDER/core/fuzzer_gen4"
STARTING_CWD=$(pwd)

# Define the log file
LOGFILE="$HOME/deploy_tool/deploy_tool.log"

# Define ANSI color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# List of default build commands
declare -a build_commands=(
    "./build.sh -c e2e -u aslr -r"
    "./build.sh -c e2e -u aslr -d ubsan_sanitize -r"
    "./build.sh -c e2e -u aslr -o build_no_instru -r"
    "./build.sh -c e2e -u aslr -d ubsan_sanitize -o build_no_instru -r"
    "./build.sh -c simics_release -u aslr -r"
    "./build.sh -c ult -u aslr -r"
    "./build.sh -c simics_release -u aslr -d ubsan_sanitize -r"
    "./build.sh -c simics_release_asan -u aslr -d ubsan_sanitize -r"
    "./build.sh -c e2e2 -u aslr -r"
    "./build.sh -c e2e2 -u aslr -d ubsan_sanitize -r"
    "./build.sh -c e2e -u aslr -d asan_sanitize -r"
    "./build.sh -c simics_release -u aslr -d asan_sanitize -r"
    "./build.sh -c simics_release_asan -u aslr -d asan_sanitize -r"
	"./build.sh -c e2e2 -u aslr -d asan_sanitize -r"
    # Add more default build commands as needed
)

# Define a list of available manifests
manifests=(
    "efwm-core_ult-base.xml"
    "efwm-core_ext_ult-base.xml"
    "efwm-osse_softrom_lnl_m-base.xml"
    "efwm-osse_softrom_ptl_p-base.xml"
    "efwm-ese_soc_lnl_m-base.xml"
    "efwm-ese_soc_ptl_p-base.xml"
    "efwm-tdx_ult-base.xml"
)

print() {
    # Function to echo and log a message
    echo "$@" | tee -a "$LOGFILE"
}

print_title() {
    # Function to print a message with a border and log it
    local message="$1"
    local length=${#message}
    local header_footer=$(printf '=%.0s' $(seq 1 $length))
	
    {
        echo
        echo "=====${header_footer}====="
        echo "     $message     "
        echo "=====${header_footer}====="
        echo
    } | tee -a "$LOGFILE"

    cd "$STARTING_CWD" || return
}

print_error() {
    # Function to print an error message and log it
    local msg="$1"
    {
        echo -e "${RED}Error: ${msg}${NC}"
    } | tee -a "$LOGFILE" >&2
}

print_warning() {
    # Function to print a warning message and log it
    local msg="$1"
    {
        echo -e "${YELLOW}Warning: ${msg}${NC}"
    } | tee -a "$LOGFILE"
}

run_command() {
    # Execute the command passed as arguments to the function
	print "Command: $@"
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
        print "Loading configuration from $config_file..."
        source "$config_file"
    fi
    
    source "$HOME/deploy_tool/config/templates/constants.ini"
    
    if [[ "$CONFIG_IMPORT_ASAN" == "y" ]]; then
        source "$HOME/deploy_tool/config/templates/asan.ini"
    elif [[ "$CONFIG_IMPORT_UBSAN" == "y" ]]; then
        source "$HOME/deploy_tool/config/templates/ubsan.ini"
    else
        source "$HOME/deploy_tool/config/templates/no_sanitizer.ini"
    fi
}

copy_new_peach() {
    print_title "Update Peach Fuzzer"

    # Define the source directory within WSL
    SOURCE_DIR="$HOME/sfip.security.operation.team/Peach_ESE_fuzzer"

    # Define the destination directory on the C: drive in Windows
    DEST_DIR="/mnt/c/Peach_ESE_fuzzer"

    # Check if the destination directory already exists
    if [ -d "$DEST_DIR" ]; then
        # Prompt the user for action, defaulting to 'yes' if Enter is pressed
        get_config_or_ask "CONFIG_OVERWRITE_PEACH_FOLDER" "The folder $DEST_DIR already exists. Do you want to delete it and copy the new one? (Y/n): " "n"

        # Convert the user input to lowercase
        OVERWRITE_PEACH_FOLDER=$(echo "$OVERWRITE_PEACH_FOLDER" | tr '[:upper:]' '[:lower:]')

        # If the user agrees, delete the existing directory
        if [[ "$OVERWRITE_PEACH_FOLDER" == "y" || "$OVERWRITE_PEACH_FOLDER" == "yes" ]]; then
            print "Killing previously running EseFuzzer..."
            powershell.exe -Command "Get-Process EseFuzzer -ErrorAction SilentlyContinue | Stop-Process"
            print "EseFuzzer.exe Killed"

            print "Deleting existing folder..."
            run_command sudo rm -rf "$DEST_DIR"
            print "Deleted existing Peach successfully."

        elif [[ "$OVERWRITE_PEACH_FOLDER" == "n" || "$OVERWRITE_PEACH_FOLDER" == "no" ]]; then
            print "Copy operation aborted by user."
            return 1
        fi
    fi

    # Copy the folder from WSL to the C: drive
    print "Copying $SOURCE_DIR ..."
    run_command cp -r "$SOURCE_DIR" "$DEST_DIR"
    print "Copy operation completed successfully."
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

    # Ask the user which env needed
    get_config_or_ask "CONFIG_ENV" "Select the right environment: (standalone/lnl/ptl): " "standalone"

    # Ask the user if they need to run in ASAN mode
    get_config_or_ask "CONFIG_ASAN" "Do you need to run in ASAN mode? (y/n): " "n"

    if [ "$ASAN" == "y" ]; then
        # Copy the ASAN configuration file to the correct location, if folders do not exist, create them
        if [ ! -f $HOME/ese1/products/tests/cfg/asan/asan_cfg.py ]; then
            if [ ! -d $HOME/ese1/products/tests/cfg/asan ]; then
                run_command mkdir -p $HOME/ese1/products/tests/cfg/asan
            fi
            run_command sudo cp $HOME/sfip.security.operation.team/fuzzer_gen4/data/asan/asan_cfg.py $HOME/ese1/products/tests/cfg/asan/asan_cfg.py
        fi

        if [ "$ENV" == "lnl" ]; then
            # Modify the file ~/ese1/cicd/simics/run_lnl_m.simics
            SIMICS_FILE=$HOME/ese1/cicd/simics/run_lnl_m.simics
            # Add the line at the top of the file
            if sed -i '1s/^/$ese_mia_sram_size=128*1024*32\n/' "$SIMICS_FILE"; then
                print "Successfully updated $SIMICS_FILE."
            else
                print_error "Failed to update $SIMICS_FILE !!!."
                read -p ""
            fi
        fi
    fi

    print "Setup complete."
}

download_ese() {
    print_title "Download ESE"

    # Display the list of manifests with numbers for selection
    print "Please select a manifest to download:"
    print "0) Enter a custom manifest name"
    for i in "${!manifests[@]}"; do
        print "$((i+1))) ${manifests[$i]}"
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
        print_warning "Invalid selection. Please try again."
        return 1 # Exit the function with an error status
    fi

    print "You selected: $MANIFEST"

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
}

copy_credentials() {
    # Define the source and destination paths for the credentials file
    SOURCE_CREDENTIALS="$HOME/credentials.yaml"
    DEST_CREDENTIALS="$HOME/ese1/core/fuzzer_gen4/credentials.yaml"

    # Check if the source credentials file exists
    if [ -f "$SOURCE_CREDENTIALS" ]; then
        # Copy the credentials file to the destination folder
        run_command sudo cp "$SOURCE_CREDENTIALS" "$DEST_CREDENTIALS"
        print "Credentials file copied successfully."
    else
        print_error "Credentials file not found at $SOURCE_CREDENTIALS."
    fi
}

get_updated_lighthose_tool() {
    cd $HOME

    # Define the folder name and the Git repository URL
    FOLDER_NAME="firmware.security.atr.poc"
    GIT_REPO_URL="https://github.com/intel-innersource/firmware.security.atr.poc"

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
}

get_fuzzer() {
	print_title "Download Fuzzer"

    get_updated_fuzzer
    copy_credentials
    copy_new_peach
}

prompt_build_command() {
    # Function to display build commands in sections and prompt for user selection
    print "Select a build command to run or enter 0 for a custom command:"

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
    print "[0] Enter a custom build command"

    # Display the commands in sections with numbers starting from 1
    local index=1
    print "No Sanitizers:"
    for cmd in "${no_sanitizer_commands[@]}"; do
        print "[$index] $cmd"
        ((index++))
    done

    print "UBSan:"
    for cmd in "${ubsan_commands[@]}"; do
        print "[$index] $cmd"
        ((index++))
    done

    print "ASan:"
    for cmd in "${asan_commands[@]}"; do
        print "[$index] $cmd"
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

compile_ese() {
    build_cmd=$@

    print "You selected: $build_cmd"

    temp_output="temp_output.txt"

    # Run the Docker command with the user's build command
    run_command docker run --pull=missing --rm -v "$BASE_ESE_FOLDER:/build:z" \
            -v ~/.ssh:/home/builder/.ssh/:z \
            -v "$BASE_ESE_FOLDER/.builder_history:/home/builder/.bash_history" \
            -w /build/core --entrypoint /bin/bash \
            --hostname "$BASE_ESE_FOLDER" \
            ger-registry.caas.intel.com/sfip-sw/efw-build:22.04 \
            $build_cmd | tee "$temp_output"

    # Define the path to the SPI_image.bin file
    spi_image_path="$BASE_ESE_FOLDER/core/build/SPI_image.bin"

    # Check if the SPI_image.bin file exists
    if [ -f "$spi_image_path" ]; then
        echo "Compilation successful: $spi_image_path created."
    else
        echo "Compilation failed: $spi_image_path not found."
    fi

    # Clean up the temporary file
    rm "$temp_output"
}

compile() {
	print_title "Compile"
	
	local starting_cwd=$(pwd)
    cd $BASE_ESE_FOLDER

    prompt_build_command

    compile_ese $user_input_build_cmd

	cd "$starting_cwd"
}

open_simics() {
    print_title "Open Simics"

    local starting_cwd=$(pwd)
    cd "$HOME/deploy_tool"

    idle_and_exit_simics_path="idle_and_exit.simics"

    # Copy idle_and_exit.simics to BASE_ESE_FOLDER
    cp "$idle_and_exit_simics_path" "$BASE_ESE_FOLDER"

    # Construct the command based on ASAN and ENV variables
    local open_simics_command="python open_simics.py"

    if [[ -z "$ASAN" ]]; then
        get_config_or_ask "CONFIG_ASAN" "Do you need to run in ASAN mode? (y/n): " "n"
    fi

    if [[ "$ASAN" == "y" ]]; then
        open_simics_command+=" --asan_mode"
    fi

    if [[ -z "$ENV" ]]; then
        # Ask the user which env needed
        get_config_or_ask "CONFIG_ENV" "Select the right environment: (standalone/lnl/ptl): " "standalone"
    fi

    if [[ -n "$ENV" ]]; then
        open_simics_command+=" --mode $ENV"
    fi

    # Run the constructed command
    run_command $open_simics_command

    # Remove idle_and_exit.simics from BASE_ESE_FOLDER
    rm "$BASE_ESE_FOLDER/$idle_and_exit_simics_path"
	cd "$starting_cwd"

    print "Simics successfully booted."
}

ask_for_num_of_instances() {
    default_instances_num=1

    # Prompt the user for input with a default value
    get_config_or_ask "CONFIG_NUM_OF_INSTANCES" "Enter number of instances or press Enter for [$default_instances_num]: " "$default_instances_num"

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

    # Clone 'ese1' folder to create multiple instances
    for ((i = 2; i <= num_of_instances; i++))
    do
    clone_name="${base_name}${i}"
    clone_directory="${base_directory}/${clone_name}"

    # Check if the clone directory already exists
    if [ -d "${clone_directory}" ]; then
        print "Removing existing directory: ${clone_directory}"
        run_command sudo rm -fr "${clone_directory}"
    fi

    run_command sudo cp -r $folder_to_clone "${clone_directory}"
    print "Cloned '${folder_to_clone}' to '${clone_directory}'"
    run_command sudo chown -R secop:secop "${clone_directory}"
    done
}

clone() {
	print_title "Clone"
	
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

    print "Available YAML configuration files:"
    print "0) Enter path manually"
    for yaml_file in "${yaml_files[@]}"; do
        # Extract the relative path from the "config" subdirectory
        local relative_path="${yaml_file#$base_dir/}"
        # Get the directory name of the current file
        local current_dir=$(dirname "$relative_path")

        # If the current directory is different from the previous one, print a blank line
        if [[ "$current_dir" != "$previous_dir" ]] && [[ "$previous_dir" != "" ]]; then
            print ""
        fi
        previous_dir="$current_dir"

        print "$index) $relative_path"
        index=$((index+1))
    done

    get_config_or_ask "CONFIG_YAML_FILE_CHOICE" "Select a YAML file by number (1-${#yaml_files[@]}): " "0"

    # Check if the user wants to enter the path manually
    if [[ "$YAML_FILE_CHOICE" == "0" ]]; then
        get_config_or_ask "CONFIG_YAML_FILE" "Enter the path to your YAML file -  $base_dir/" "0"

        if [[ -f "${base_dir}/${YAML_FILE}" ]] && [[ "$YAML_FILE" == *.yaml ]]; then
            print "You have selected: config/$YAML_FILE"
        else
            print_error "Invalid file path or file is not a YAML file. Exiting."
            exit 1
        fi

    elif [[ $YAML_FILE_CHOICE =~ ^[0-9]+$ ]] && [ "$YAML_FILE_CHOICE" -ge 1 ] && [ "$YAML_FILE_CHOICE" -le "${#yaml_files[@]}" ]; then
        selected_yaml="${yaml_files[$((YAML_FILE_CHOICE-1))]}"
        # Extract the relative path from the "config" subdirectory for the selected file
        YAML_FILE="${selected_yaml#$base_dir/}"
        print "You have selected: config/$YAML_FILE"
    else
        print_error "Invalid selection. Exiting."
        exit 1
    fi

    # Save the selected YAML file path in a variable, including the "config/" prefix
    YAML_FILE_PATH="config/$YAML_FILE"

    # In ese1/core/fuzzer_gen4 folder, remove every yaml file except credentials.yaml, then copy the selected yaml file to the folder
    run_command find "$FUZZER_GEN4_DIR" -maxdepth 1 -type f -name "*.yaml" ! -name "credentials.yaml" -exec rm -f {} +
    sudo cp "$base_dir/$YAML_FILE" "$FUZZER_GEN4_DIR/"
    print "Copied $YAML_FILE to $FUZZER_GEN4_DIR/"
}

inject_seed_or_iter_num() {
    print

    # Prompt the user for a seed value
    get_config_or_ask "CONFIG_SEED" "Enter a seed value (or press Enter/-1 to skip): " "-1"

    # Check if the seed was provided
    if [[ -n "$SEED" && "$SEED" != "-1" ]]; then
        print "Seed provided: $SEED"
        seed=$SEED

        # Prompt the user for an iteration number
        get_config_or_ask "CONFIG_ITERATION_NUMBER" "Enter an iteration number (or press Enter/-1 to skip): " "-1"

        # Check if the iteration number was provided
        if [[ -n "$ITERATION_NUMBER" && "$ITERATION_NUMBER" != "-1" ]]; then
            if ! [[ "$ITERATION_NUMBER" =~ ^[0-9]+$ ]]; then
                print_error "Error: Iteration number must be a positive integer."
                exit 1
            fi
            print "Iteration number provided: $ITERATION_NUMBER"
            iteration_number=$ITERATION_NUMBER
        else
            print "No iteration number provided. Continuing without an iteration number."
        fi
    else
        print "No seed provided. Continuing without a seed."
    fi
}

open_peach_doc() {
    # 1. read credentials.yaml file from ese1 folder, get from there: 1.IP
    # 2. read the .yaml file from ese1 folder, get from there: 1. DM. and fuzzer type, using the following logic:
    # class fuzzer_type(Enum):
    # """fuzzer_type"""
    # peach_afl = 0
    # peach_smart = 1
    # peach_semi_smart = 2
    # local_bit_flipping = 3
    
    # if host_data.peach_configuration['is_feedback'] or\
    # host_data.peach_configuration['is_simics_feedback'] or\
    # host_data.peach_configuration['is_simics_cpp_feedback']:
    # config.fuzzer_type = fuzzer_type.peach_afl
    # elif host_data.peach_configuration['is_smart']:
    # config.fuzzer_type = fuzzer_type.peach_smart
    # elif host_data.peach_configuration['is_semi_smart']:
    # config.fuzzer_type = fuzzer_type.peach_semi_smart
    # else:
    # config.fuzzer_type = fuzzer_type.local_bit_flipping

    # 3. get seed / iter_num from user using inject_seed_or_iter_num function, if skipped by user use random number for seed, and 0 for iter num.

    # finally, run the command: "cmd.exe /c start cmd.exe /k "cd /d C:\Peach_ESE_fuzzer && EseFuzzer.exe <DM> <ip> <seed> <iter_num> <fuzzer_type>"
    echo ""
}

open_peach() {
    print_title "Open Peach Fuzzer"

    # Define the paths to the necessary files
    CREDENTIALS_FILE="$HOME/ese1/core/fuzzer_gen4/credentials.yaml"
    YAML_CONFIG_FILE_PATH="$FUZZER_GEN4_DIR/$YAML_FILE_PATH"

    # Check if the credentials file exists
    if [ ! -f "$CREDENTIALS_FILE" ]; then
        print_error "Credentials file not found at $CREDENTIALS_FILE."
        return 1
    fi

    # Extract the IP address from the credentials file
    IP=$(grep '^ip:' "$CREDENTIALS_FILE" | awk '{print $2}')
    if [ -z "$IP" ]; then
        print_error "IP address not found in the credentials file."
        return 1
    fi

    # Check if the YAML file exists
    if [ ! -f "$YAML_CONFIG_FILE_PATH" ]; then
        print_error "YAML file not found at $YAML_CONFIG_FILE_PATH."
        return 1
    fi

    # Extract the DM and fuzzer type from the YAML file
    DM=$(grep 'data_model:' "$YAML_CONFIG_FILE_PATH" | awk '{print $2}')
    if [ -z "$DM" ]; then
        print_error "DM not found in the YAML file."
        return 1
    fi

    # Determine the fuzzer type based on the YAML configuration
    if grep -q 'is_feedback: true' "$YAML_CONFIG_FILE_PATH" || grep -q 'is_simics_feedback: true' "$YAML_CONFIG_FILE_PATH" || grep -q 'is_simics_cpp_feedback: true' "$YAML_CONFIG_FILE_PATH"; then
        FUZZER_TYPE=0  # peach_afl
    elif grep -q 'is_smart: true' "$YAML_CONFIG_FILE_PATH"; then
        FUZZER_TYPE=1  # peach_smart
    elif grep -q 'is_semi_smart: true' "$YAML_CONFIG_FILE_PATH"; then
        FUZZER_TYPE=2  # peach_semi_smart
    else
        FUZZER_TYPE=3  # local_bit_flipping
    fi

    # If the fuzzer type is local_bit_flipping, skip starting Peach
    if [ "$FUZZER_TYPE" -eq 3 ]; then
        print "Fuzzer type is local_bit_flipping. No need to start Peach."
        return 0
    fi

    # Get the seed and iteration number from the user
    if [ -z "$seed" ]; then
        inject_seed_or_iter_num
    fi

    # If the user skipped the seed, use a random number
    if [ -z "$seed" ] || [ "$seed" == "-1" ]; then
        seed=$RANDOM
    fi

    # If the user skipped the iteration number, use 0
    if [ -z "$iteration_number" ] || [ "$iteration_number" == "-1" ]; then
        iteration_number=0
    fi

    # Construct the command to run EseFuzzer.exe
    ESEFUZZER_CMD="cmd.exe /c start cmd.exe /k \"cd /d C:\\Peach_ESE_fuzzer && EseFuzzer.exe $DM $IP $seed $iteration_number $FUZZER_TYPE\""

    # Print and execute the command
    print "Executing command: $ESEFUZZER_CMD"
    eval $ESEFUZZER_CMD
}

add_fuzzer_to_start_simics_docker() {
    # Define the file to be modified
    SCRIPT_FILE="$BASE_ESE_FOLDER/cicd/simics/start_simics_docker.py"

    # Define the text to be inserted
    INSERT_TEXT="/workspace/core/fuzzer_gen4/catch_exception.simics /workspace/core/fuzzer_gen4/runner.py"

    # bedore adding, verify that the text is not already present
    if grep -q "$INSERT_TEXT" "$SCRIPT_FILE"; then
        return
    fi

    # Use sed to insert the text before the print statement of simics_cmd
    sed -i "/^\s*print(simics_cmd)/i \    simics_cmd += \" $INSERT_TEXT\"" "$SCRIPT_FILE"

    echo "Added fuzzer runner to start_simics_docker script."
}

deploy_out_simics() {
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
    get_config_or_ask "CONFIG_INSTRUMENT_TYPE" "Enter type of instrumentation to inject (asan / ubsan / no_instrument) or press Enter for [$default_instrument]: " "$default_instrument"

    if [[ -z "$ASAN" ]]; then
        get_config_or_ask "CONFIG_ASAN" "Do you need to run in ASAN mode? (y/n): " "n"
    fi

	# Run the PowerShell script using Windows PowerShell and pass the arguments
	# Construct the command
    command="powershell.exe -ExecutionPolicy Bypass -File \"$ps1_script_path\" \"$start_number\" \"$end_number\" \"$config_file_path\" \"$ASAN\" \"$INSTRUMENT_TYPE\""

    # Append the seed to the command if provided
    if [[ -n "$seed" ]]; then
        command+=" \"$seed\""
    fi

    # Append the iteration number to the command if provided
    if [[ -n "$iteration_number" ]]; then
        command+=" \"$iteration_number\""
    fi

    # Print the command
    print "Executing command: $command"

    # Execute the command
    eval $command    
}

ask_which_simics_script() {
    local simics_dir="$BASE_ESE_FOLDER/cicd/simics"
    local simics_files=($(find "$simics_dir" -maxdepth 1 -type f -name "run*.simics" | sort))
    local index=1
    local choice
    local selected_script

    if [ ${#simics_files[@]} -eq 0 ]; then
        print_error "No .simics files found in $simics_dir."
        return 1
    fi

    print "Available Simics scripts:"
    for simics_file in "${simics_files[@]}"; do
        # Extract the relative path from the simics directory
        local relative_path="${simics_file#$simics_dir/}"
        print "$index) $relative_path"
        index=$((index+1))
    done

    get_config_or_ask "CONFIG_SIMICS_SCRIPT_CHOICE" "Select a Simics script by number (1-${#simics_files[@]}): " "0"

    if [[ $SIMICS_SCRIPT_CHOICE =~ ^[0-9]+$ ]] && [ "$SIMICS_SCRIPT_CHOICE" -ge 1 ] && [ "$SIMICS_SCRIPT_CHOICE" -le "${#simics_files[@]}" ]; then
        selected_script="${simics_files[$((SIMICS_SCRIPT_CHOICE-1))]}"
        print "You have selected: $selected_script"
    else
        print_error "Invalid selection. Exiting."
        exit 1
    fi

    # Save the selected script path in a variable
    SIMICS_SCRIPT_PATH="${selected_script#$simics_dir/}"
}

deploy_in_simics() {
    # Path to your PowerShell script
    ps1_script_path="run_instances_in_simics.ps1"
    if [ ! -f "$ps1_script_path" ]; then
        # If the file does not exist, use the alternative path
        ps1_script_path="deploy_tool/run_instances_in_simics.ps1"
    fi

    ask_which_simics_script

    ### TODO Add seed + iter_num + instrument to config_file TODO ###

    # Arguments to pass to the PowerShell script
    start_number=1
    end_number=$num_of_instances

    command="powershell.exe -ExecutionPolicy Bypass -File \"$ps1_script_path\" \"$start_number\" \"$end_number\" \"$SIMICS_SCRIPT_PATH\" \"$ASAN\" \"$INSTRUMENT_TYPE\""

    # Print the command
    print "Executing command: $command"

    # Execute the command
    eval $command    
}

deploy() {
	print_title "Deploy"

    print "Killing previously running EseFuzzer..."
    powershell.exe -Command "Get-Process EseFuzzer -ErrorAction SilentlyContinue | Stop-Process"
    print "EseFuzzer.exe Killed"

    open_peach

    # check if $SIMICS_CHOICE exists, if not ask the user
    if [ -z "$SIMICS_CHOICE" ]; then
        ask_in_or_out_simics
    fi

    if [ "$SIMICS_CHOICE" == "1" ]; then
        deploy_in_simics
    elif [ "$SIMICS_CHOICE" == "2" ]; then
        deploy_out_simics
    else
        print_error "Invalid SIMICS_CHOICE. Exiting."
        exit 1
    fi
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
    print_title "Zabbix"

    # Check if Zabbix agent is running
    if ! is_zabbix_agent_running; then
        print "Zabbix agent is not running. Starting Zabbix agent..."
        # Start the Zabbix agent service
        sudo service zabbix-agent start

        # Check if the Zabbix agent started successfully
        if is_zabbix_agent_running; then
            print "Zabbix agent started successfully."
        else
            print_warning "Failed to start Zabbix agent."
        fi
    else
        print "Zabbix agent is already running."
    fi
}

remove_directory() {
    print_title "Remove existing ese1"

    local DIR=$1
    local MOUNT_POINT="$BASE_ESE_FOLDER/core/fuzzer_gen4"

    # Unmount the filesystem
    if mountpoint -q "$MOUNT_POINT"; then
        print "Unmounting $MOUNT_POINT"
        run_command sudo umount "$MOUNT_POINT"
        print "Unmounted successfully."
    fi

    # Check if the directory exists
    if [ -d "$DIR" ]; then
        print "Removing directory: $DIR"
        run_command sudo rm -rf "$DIR"
        print "Directory removed successfully."
    else
        print "ese1 Directory does not exist or has already been removed."
    fi
}

export_clang() {
    print_title "Export CC=clang"

    # Define the path to the build.sh file
    BUILD_SH_FILE="$BASE_ESE_FOLDER/core/build.sh"

    # Prompt the user to ask if they want to use clang as the compiler
    get_config_or_ask "CONFIG_USE_CLANG" "Do you want to use clang as the compiler? (y/n): " "y"

    # Convert the user input to lowercase
    USE_CLANG=$(echo "$USE_CLANG" | tr '[:upper:]' '[:lower:]')

    # If the user wants to use clang, modify the build.sh file
    if [[ "$USE_CLANG" == "y" || "$USE_CLANG" == "yes" ]]; then
        # Use sed to modify the CC line in build.sh to use clang
        run_command sed -i 's/CC=${CC:-${CC_DEF}}/CC=${CC:-clang}/' "$BUILD_SH_FILE"
        print "Compiler set to clang in build.sh."
    fi
}

enable_ubsan() {
    print_title "UBSAN Enablement"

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
    print "The current value for UBSAN SANITIZE is $CURRENT_VALUE."
    get_config_or_ask "CONFIG_ENABLE_UBSAN" "Press Enter or type 'y' to toggle to ON, any other key to toggle to OFF: " "y"

    # Determine the new value based on user input
    NEW_VALUE="OFF"
    if [ -z "$ENABLE_UBSAN" ] || [[ "$ENABLE_UBSAN" =~ ^[Yy]$ ]]; then
        NEW_VALUE="ON"
    fi

    # Replace the value in the CMake file
    sed -i.bak -z "s/\($PATTERN[^\)]*\) \(ON\|OFF\)\(.*\)/\1 $NEW_VALUE\3/" "$CMAKE_FILE_PATH"

    # Inform the user of the change
    print "The value for UBSAN SANITIZE is now $NEW_VALUE."
}

enable_asan() {
    print_title "ASAN Enablement"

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
    print "The current value for ASAN HALT is $CURRENT_VALUE."
    get_config_or_ask "CONFIG_ENABLE_ASAN" "Press Enter or type 'y' to toggle to ON, any other key to toggle to OFF: " "y"

    # Determine the new value based on user input
    NEW_VALUE="OFF"
    if [ -z "$ENABLE_ASAN" ] || [[ "$ENABLE_ASAN" =~ ^[Yy]$ ]]; then
        NEW_VALUE="ON"
    fi

    # Replace the value in the CMake file
    sed -i.bak -z "s/\($PATTERN[^\)]*\) \(ON\|OFF\)\(.*\)/\1 $NEW_VALUE\3/" "$CMAKE_FILE_PATH"

    # Inform the user of the change
    print "The value for ASAN HALT is now $NEW_VALUE."
}

check_and_setup_repo() {
    print_title "Check repo command"

    if ! command -v repo &> /dev/null; then
        print_error "'repo' command not found. Run ./dev_tools.sh to set up 'repo' command."
        exit 1
    else
        print "'repo' command is already installed."
    fi
}

remove_fuzzer_mount_bug() {
    # Removing the mount fuzzer_gen4 cmd that causes the fuzzer folder to revert to a very old version
    # Define the line to remove
    LINE_TO_REMOVE="/home/secop/secop_tools/sfip.security.operation.team/fuzzer_gen4 /home/secop/ese1/core/fuzzer_gen4/ none bind 0 0"

    # Check if the line exists in the file
    if sudo grep -Fxq "$LINE_TO_REMOVE" /etc/fstab; then
        # If the line exists, remove it
        sudo sed -i "\|$LINE_TO_REMOVE|d" /etc/fstab
        echo "mount fuzzer_fen4 cmd removed from /etc/fstab"
    fi
}

ask_in_or_out_simics() {
    echo
    print "Do you want to deploy the fuzzer inside or outside Simics?"
    print "1) Inside Simics"
    print "2) Outside Simics"

    get_config_or_ask "CONFIG_SIMICS_CHOICE" "Enter your choice (1-2): " "0"

    case $SIMICS_CHOICE in
        1)
            print "Deploying inside Simics."
            add_fuzzer_to_start_simics_docker
            ;;
        2)
            print "Deploying outside Simics."
            ;;
        *)
            print_error "Invalid choice. Exiting."
            exit 1
            ;;
    esac
}


# =========================
#       Flows Section
# =========================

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
    get_updated_lighthose_tool
    open_simics
    choose_yaml_file
    ask_in_or_out_simics
    clone
    deploy
}

clone_deploy_flow() {
    start_zabbix
    choose_yaml_file
    ask_in_or_out_simics
    clone
    deploy
}

only_deploy_flow() {
    start_zabbix
    ask_for_num_of_instances
    choose_yaml_file
    ask_in_or_out_simics
    deploy
}

only_clone_flow() {
    choose_yaml_file
    ask_in_or_out_simics
    clone
}

update_fuzzer_flow() {
    get_fuzzer
    print_title "Flow Completed, For deploy Rerun. ONLY ESE1 has been updated!"
}

only_compile_flow() {
    enable_ubsan
    enable_asan
    export_clang
    compile
}

only_open_simics_flow() {
    open_simics
}

main() {
    print_title "Fuzzer Deployment Tool"
    print "===== Version: ${VERSION} ====="
    print

    # Check if a configuration file was provided as an argument
    if [ "$#" -eq 1 ]; then
        CONFIG_FILE="$1"
        load_config "$CONFIG_FILE"
    fi

    remove_fuzzer_mount_bug

    print "Select the flow you want to run:"
    print "1) Main Flow, Download everything from scratch & Deploy"
    print "2) Clone & Deploy Flow, Clone existing ese1 & Deploy"
    print "3) ONLY Update Peach & Fuzzer"    
    print "4) ONLY Clone Flow"
    print "5) ONLY Deploy Flow"
    print "6) ONLY Compile Flow"
    print "7) ONLY Open Simics Flow"
    print "8) Open Peach Fuzzer"

    get_config_or_ask "CONFIG_FLOW" "Enter your choice (1-8): " "0"

    case $FLOW in
        1)
            main_flow
            ;;
        2)
            clone_deploy_flow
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
            only_open_simics_flow
            ;;
        8)
            choose_yaml_file
            open_peach
            ;;
        *)
            print_error "Invalid choice. Exiting."
            exit 1
            ;;
    esac
}

main "$@"
