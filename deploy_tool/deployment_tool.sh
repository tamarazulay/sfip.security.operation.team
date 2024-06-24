#!/bin/bash

VERSION=1.1.1

ESE_FOLDER_NAME="ese1"
BASE_ESE_FOLDER="$HOME/$ESE_FOLDER_NAME"
STARTING_CWD=$(pwd)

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

# Define ANSI color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

print_error() {
    local msg="$1"
    echo -e "${RED}Error: ${msg}${NC}"
}

print_warning() {
    local msg="$1"
    echo -e "${YELLOW}Warning: ${msg}${NC}"
}

print_attention() {
    local msg="$1"
    echo -e "${GREEN}Warning: ${msg}${NC}"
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
        read -p "The folder $DEST_DIR already exists. Do you want to delete it and copy the new one? (Y/n): " user_choice

        # Default to 'yes' if the user presses Enter without any input
        user_choice=${user_choice:-y}

        # Convert the user input to lowercase
        user_choice=$(echo "$user_choice" | tr '[:upper:]' '[:lower:]')

        # If the user agrees, delete the existing directory
        if [[ "$user_choice" == "y" || "$user_choice" == "yes" ]]; then
            echo "Killing previously running EseFuzzer..."
            powershell.exe -Command "Get-Process EseFuzzer -ErrorAction SilentlyContinue | Stop-Process"
            echo "EseFuzzer.exe Killed"

            echo "Deleting existing folder..."
            sudo rm -rf "$DEST_DIR"

            # Check if the deletion was successful
            if [ $? -eq 0 ]; then
                echo "Deleted existing Peach successfully."
            else
                print_error "Failed to delete the existing Peach folder. Copy operation aborted."
                exit 1
            fi
        elif [[ "$user_choice" == "n" || "$user_choice" == "no" ]]; then
            echo "Copy operation aborted by user."
            return 1
        fi
    fi

    # Copy the folder from WSL to the C: drive
    echo "Copying $SOURCE_DIR ..."
    cp -r "$SOURCE_DIR" "$DEST_DIR"

    # Check if the copy operation was successful
    if [ $? -eq 0 ]; then
        echo "Copy operation completed successfully."
    else
        print_error "Copy operation failed."
    fi
}

chmod_sh() {
    cd deploy_tool
	chmod +x download_ese.sh
	chmod +x get_updated_fuzzer.sh
	chmod +x clone_script.sh
}

check_pyyaml_installed() {
    if pip show PyYAML > /dev/null; then
        echo "PyYAML is installed."
    else
        echo "PyYAML is not installed. Installing now..."
        pip install PyYAML
        if [ $? -ne 0 ]; then
            print_error "Failed to install PyYAML. Please install it manually."
            exit 1
        fi
    fi
}

download_ese() {
	print "Download ESE"

    # Define a list of available manifests
    manifests=("efwm-core_ult-base.xml" "efwm-core_ext_ult-base.xml" "efwm-osse_softrom_lnl_m-base.xml" "efwm-ese_soc_lnl_m-base.xml" "Other")

    echo "Please select a manifest to download:"
    select user_input_manifest in "${manifests[@]}"; do
        # If the user selects "Other", prompt for manual input
        if [[ "$user_input_manifest" == "Other" ]]; then
            read -p "Enter the custom manifest name: " user_input_manifest
        fi

        # Check if the user_input_manifest is not empty
        if [[ -n "$user_input_manifest" ]]; then
            break
        else
            print_warning "Invalid selection. Please try again."
        fi
    done

    echo "You selected: $user_input_manifest"

    ./deploy_tool/download_ese.sh "$user_input_manifest"
}

get_fuzzer() {
	print "Download Fuzzer"
    ./deploy_tool/get_updated_fuzzer.sh
	
	print "Update Credentials"
    
	# Check if PyYAML is installed
    check_pyyaml_installed

    # Run the Python script to update the YAML file
    python update_credentials.py peach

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
    echo "Select a build command to run:"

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

    # Display the commands in sections with numbers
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
    read -p "Enter the number of the command you wish to run: " choice

    # Flatten the arrays for easy indexing
    local all_commands=("${no_sanitizer_commands[@]}" "${ubsan_commands[@]}" "${asan_commands[@]}")

    if [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le "${#all_commands[@]}" ]; then
        user_input_build_cmd=${all_commands[$choice-1]}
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

        # Run the Docker command with the user's build command
        docker run --pull=missing --rm -v "$BASE_ESE_FOLDER:/build:z" -v ~/.ssh:/home/builder/.ssh/:z -v "$BASE_ESE_FOLDER/.builder_history:/home/builder/.bash_history" -w /build/core --entrypoint /bin/bash --hostname "$BASE_ESE_FOLDER" ger-registry.caas.intel.com/sfip-sw/efw-build:22.04 $user_input_build_cmd

        # Ask the user if they want to compile again
        read -p "Do you want to compile again? (y/n): " compile_again

        # Check if the user input is 'n' or 'no' (case insensitive)
        if [[ "$compile_again" =~ ^[Nn]o?$ ]]; then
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
    read -p "Enter number of instances or press Enter for [$default_instances_num]: " input

    # Use the default value if no input was provided
    input=${input:-$default_instances_num}

    # Check if the input is a valid number
    if ! [[ "$input" =~ ^[0-9]+$ ]]; then
        print_warning "Error: Please enter a valid number."
        ask_for_num_of_instances  # Recursive call to ask again
    else
        num=$input
    fi

    num_of_instances=$num
}

clone() {
	print "Clone"
	
    sudo chown -R secop:secop "$BASE_ESE_FOLDER"

    print_warning "If you have some manual changes to do in the code, this is the time!"

    ask_for_num_of_instances

    ./deploy_tool/clone_script.sh $num_of_instances
}

choose_yaml_file() {
    local base_dir="$HOME/ese1/core/fuzzer_gen4/config"
    local yaml_files=($(find "$base_dir" -type f -name "*.yaml" ! -name "credentials.yaml" | sort))
    local index=1
    local choice
    local selected_yaml
    local previous_dir=""

    echo "Available YAML configuration files:"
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

    read -p "Select a YAML file by number (1-${#yaml_files[@]}): " choice

    # Validate the input
    if [[ $choice =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le "${#yaml_files[@]}" ]; then
        selected_yaml="${yaml_files[$((choice-1))]}"
        # Extract the relative path from the "config" subdirectory for the selected file
        local selected_relative_path="${selected_yaml#$base_dir/}"
        echo "You have selected: config/$selected_relative_path"
    else
        print_error "Invalid selection. Exiting."
        exit 1
    fi

    # Save the selected YAML file path in a variable, including the "config/" prefix
    YAML_FILE_PATH="config/$selected_relative_path"
}

inject_seed_or_iter_num() {
    echo

    # Prompt the user for a seed value
    read -p "Enter a seed value (or press Enter to skip): " seed

    # Check if the seed was provided
    if [[ -n "$seed" ]]; then
        echo "Seed provided: $seed"

        # Prompt the user for an iteration number
        read -p "Enter an iteration number (or press Enter to skip): " iteration_number

        # Check if the iteration number was provided
        if [[ -n "$iteration_number" ]]; then
            if ! [[ "$iteration_number" =~ ^[0-9]+$ ]]; then
                echo "Error: Iteration number must be a positive integer."
                exit 1
            fi
            echo "Iteration number provided: $iteration_number"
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
    ps1_script_path="deploy_tool/run_instances.ps1"

    # Arguments to pass to the PowerShell script
    start_number=1
    end_number=$num_of_instances
    config_file_path=$YAML_FILE_PATH

    # Prompt the user for the type of instrumentation to inject
    default_instrument="no_instrument"
    echo -ne "${YELLOW}Enter type of instrumentation to inject (asan / ubsan / no_instrument) or press Enter for [$default_instrument]: ${NC}"
    read user_input_instrument
    user_input_instrument=${user_input_instrument:-$default_instrument}

	# Run the PowerShell script using Windows PowerShell and pass the arguments
	# Construct the command
    command="powershell.exe -ExecutionPolicy Bypass -File \"$ps1_script_path\" \"$start_number\" \"$end_number\" \"$config_file_path\" \"$user_input_instrument\""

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
        sudo umount "$MOUNT_POINT"
        if [ $? -eq 0 ]; then
            echo "Unmounted successfully."
        else
            print_error "Failed to unmount $MOUNT_POINT. Aborting removal of directory."
            exit 1
        fi
    fi

    # Check if the directory exists
    if [ -d "$DIR" ]; then
        echo "Removing directory: $DIR"
        # Attempt to remove the directory and its contents
        sudo rm -rf "$DIR"

        # Check if the removal was successful
        if [ ! -d "$DIR" ]; then
            echo "Directory removed successfully."
        else
            echo "Failed to remove directory."
        fi
    else
        echo "ese1 Directory does not exist or has already been removed."
    fi
}

export_clang() {
    print "Export CC=clang"

    # Define the path to the build.sh file
    BUILD_SH_FILE="$BASE_ESE_FOLDER/core/build.sh"

    # Prompt the user to ask if they want to use clang as the compiler
    read -p "Do you want to use clang as the compiler? (y/n): " use_clang

    # Convert the user input to lowercase
    use_clang=$(echo "$use_clang" | tr '[:upper:]' '[:lower:]')

    # Default to 'yes' if the user presses Enter without any input
    use_clang=${use_clang:-y}

    # If the user wants to use clang, modify the build.sh file
    if [[ "$use_clang" == "y" || "$use_clang" == "yes" ]]; then
        # Use sed to modify the CC line in build.sh to use clang
        sed -i 's/CC=${CC:-gcc}/CC=${CC:-clang}/' "$BUILD_SH_FILE"
        if [ $? -ne 0 ]; then
            print_error "Failed to modify the compiler setting in build.sh."
            exit 1
        else
            echo "Compiler set to clang in build.sh."
        fi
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
    read -p "Press Enter or type 'y' to toggle to ON, any other key to toggle to OFF: " user_response

    # Determine the new value based on user input
    NEW_VALUE="OFF"
    if [ -z "$user_response" ] || [[ "$user_response" =~ ^[Yy]$ ]]; then
        NEW_VALUE="ON"
    fi

    # Replace the value in the CMake file
    sed -i.bak -z "s/\($PATTERN[^\)]*\) \(ON\|OFF\)\(.*\)/\1 $NEW_VALUE\3/" "$CMAKE_FILE_PATH"

    # Inform the user of the change
    echo "The value for UBSAN SANITIZE is now $NEW_VALUE."
}

enable_asan() {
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
    read -p "Press Enter or type 'y' to toggle to ON, any other key to toggle to OFF: " user_response

    # Determine the new value based on user input
    NEW_VALUE="OFF"
    if [ -z "$user_response" ] || [[ "$user_response" =~ ^[Yy]$ ]]; then
        NEW_VALUE="ON"
    fi

    # Replace the value in the CMake file
    sed -i.bak -z "s/\($PATTERN[^\)]*\) \(ON\|OFF\)\(.*\)/\1 $NEW_VALUE\3/" "$CMAKE_FILE_PATH"

    # Inform the user of the change
    echo "The value for ASAN HALT is now $NEW_VALUE."
}

check_and_setup_repo() {
    print "Check repo command exists"

    if ! command -v repo &> /dev/null; then
        echo "'repo' command not found. Running dev_tools.sh to set it up..."
        cd $HOME
        ./dev_tools.sh
        if [ $? -ne 0 ]; then
            echo "Failed to set up 'repo' command."
            return 1
        fi
        echo "'repo' command set up successfully."
        source ~/.bashrc
    else
        echo "'repo' command is already installed."
    fi

    if ! command -v repo &> /dev/null; then
        echo "Exiting. Open new terminal and run this tool again."
        exit 1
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
        read -p "The folder $DEST_DIR already exists. Do you want to delete it and copy the new one? (Y/n): " user_choice

        # Default to 'yes' if the user presses Enter without any input
        user_choice=${user_choice:-y}

        # Convert the user input to lowercase
        user_choice=$(echo "$user_choice" | tr '[:upper:]' '[:lower:]')

        # If the user agrees, delete the existing directory
        if [[ "$user_choice" == "y" || "$user_choice" == "yes" ]]; then
            # ask the user if to backup the exist data.csv
            backup_log_server_data

            echo "Deleting existing folder..."
            sudo rm -rf "$DEST_DIR"

            # Check if the deletion was successful
            if [ $? -eq 0 ]; then
                echo "Deleted existing Log Server successfully."
                should_compile=true
            else
                print_error "Failed to delete the existing Log Server folder. Copy operation aborted."
                exit 1
            fi
        elif [[ "$user_choice" == "n" || "$user_choice" == "no" ]]; then
            echo "Copy operation aborted by user."
            return 0
        fi
    else
        # If the directory does not exist, we will copy and compile
        should_compile=true
    fi

    # Copy the folder from WSL to the C: drive
    echo "Copying $SOURCE_DIR ..."
    cp -r "$SOURCE_DIR" "$DEST_DIR"

    # Check if the copy operation was successful
    if [ $? -eq 0 ]; then
        echo "Copy operation completed successfully."
        should_compile=true
    else
        print_error "Copy operation failed."
        return 1
    fi

    # Ask the user if they want to compile, only if the copy operation wasn't performed
    if [ "$should_compile" == false ]; then
        read -p "Do you want to compile the Log Server files? (Y/n): " compile_choice
        compile_choice=${compile_choice:-y}
        compile_choice=$(echo "$compile_choice" | tr '[:upper:]' '[:lower:]')
        if [[ "$compile_choice" == "n" || "$compile_choice" == "no" ]]; then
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
            read -p "The file $FILENAME exists on the Server files. Do you want to back it up before overwriting? (y/n) [y]: " answer
            answer=${answer:-y} # Set default value to 'y' if no input is given

            # Check the user's answer
            case $answer in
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
    # echo "Killing previously running EseFuzzer..."
    # powershell.exe -Command "Get-Process EseFuzzer -ErrorAction SilentlyContinue | Stop-Process"
    # echo "EseFuzzer.exe Killed"

    # Path to your PowerShell script
    server_path="C:\\log_server\\LogServer\\bin\\Debug\\LogServer.exe"

    # Default IP address
    default_ip="10.12.229.32"

    # Ask the user for an IP address with a default value
    read -p "Enter the IP address for the Log Server [$default_ip]: " ip
    ip=${ip:-$default_ip} # If the user presses Enter, use the default IP

    # Run the PowerShell script using Windows PowerShell and pass the arguments
    # Construct the command
    command="cmd.exe /C \"$server_path\" \"$ip\""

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

subflow() {
    check_and_setup_repo
    start_zabbix
    clone
    deploy
}

only_deploy_flow() {
    check_and_setup_repo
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

    # copy log_server files to Desktop
    copy_new_log_server

    # use powershell to run the server
    deploy_log_server
}

deploy_log_server_flow() {
    print "Deploy Log Server"

    # use powershell to run the server
    deploy_log_server
}

main() {
  print "Fuzzer Deployment Tool"
  echo "===== Version: ${VERSION} ====="
  echo
    
    chmod_sh
    echo "Select the flow you want to run:"
    echo "1) Main Flow, Download everything from scratch & Deploy"
    echo "2) Clone & Deploy Flow, Clone existing ese1 & Deploy"
    echo "3) ONLY Update Peach & Fuzzer"    
    echo "4) ONLY Clone Flow"
    echo "5) ONLY Deploy Flow"
    echo "6) ONLY Compile Flow"
    echo "7) Update & Deploy Log Server"
    echo "8) Deploy Log Server"

    read -p "Enter your choice (1-7): " choice

    case $choice in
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

main
