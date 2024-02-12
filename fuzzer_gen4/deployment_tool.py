import os
import subprocess
import sys
import shutil
from pathlib import Path
import argparse

def run_all_folders(run_command, list_of_folders):
    for folder_path in list_of_folders:
        fuzzer_current_folder = f"{folder_path}/core/fuzzer_gen4"
        if 'ese1'  not in str(folder_path):
            run_command = f'{run_command} --slave'
        
        new_command = f'cmd.exe /s /c "start /wait wsl.exe --cd {fuzzer_current_folder} bash -c \'{run_command}\'"'
        os.environ['DISPLAY'] = ':0'
        # Run the command using subprocess
        subprocess.Popen(new_command, shell=True, cwd=fuzzer_current_folder)


def build_all_folders(build_command, list_of_folders):
    #Docker run command example
    #new_command = "docker run --pull=missing --rm -v /home/secop/idan/ese1:/build:z -v /home/secop/.ssh:/home/builder/.ssh/:z -v /home/secop/idan/ese1/.builder_history:/home/builder/.bash_history -w /build/core --entrypoint /bin/bash --hostname ese1 ger-registry.caas.intel.com/sfip-sw/efw-build:22.04 ./build.sh release -u aslr -r\n".encode()
        
    for folder_path in list_of_folders:
        registry="ger-registry.caas.intel.com/sfip-sw/efw-build:22.04 "
        SRC = folder_path
        print(f"SRC = {SRC}")
        projdir = "/build"
        home = "/home/secop/"
        DOCKER_HISTORY_FILE = f"{SRC}/.builder_history"
        BASE_PROJECT_NAME = os.path.basename(folder_path)
        print(f"BASE_PROJECT_NAME = {BASE_PROJECT_NAME}")
        docker_build_command = f"docker run --pull=missing --rm \
                                -v {SRC}:{projdir}:z \
                                -v {home}/.ssh:/home/builder/.ssh/:z \
                                -v {DOCKER_HISTORY_FILE}:/home/builder/.bash_history \
                                -w {projdir}/core \
                                --entrypoint /bin/bash \
                                --hostname {BASE_PROJECT_NAME} \
                                {registry} \
                                {build_command}".encode()
        subprocess.Popen(docker_build_command, cwd=f'{folder_path}/core/docker',shell= True).wait()
        print(f" {folder_path} Build Done!!!")
        

def duplicate_folders(base_folder, num_folders):

    try:
        name = "ese"
        abs_path = os.path.abspath(base_folder)
        if os.path.exists(abs_path):
            folder_to_deploy = Path(abs_path).parent
            print(f'folder to deply = {folder_to_deploy}')
        else:
            print(f"ese folder is not exist = {base_folder}")
            exit(1)
        list_of_folders = [abs_path] #adding ese1 absoulte path to list
        start_index = 2 
        for i in range(start_index , num_folders + 1 ):    
            folder_name = f"{name}{i}"
            folder_path = Path.joinpath(folder_to_deploy ,folder_name)
            if os.path.exists(folder_path):
                # Use shutil.rmtree to delete the folder and its contents
                shutil.rmtree(folder_path)
                print(f"Folder '{folder_path}' deleted.")
            shutil.copytree(base_folder, folder_path)
            print(f"Folder '{base_folder}' copied to '{folder_path}'.")
            list_of_folders.append(folder_path)

        return list_of_folders

    except Exception as err:
        print(f"Exception in duplicate_folders function {err}")
        exit(1)

def open_terminal_and_run_script(folder_name):
    command = f"wsl -e bash -c 'cd \"{folder_name}\" && nohup python3 script.py > script.log 2>&1 &'"
    subprocess.run(command, shell=True)


def parse_args(): 
    """
    parse command line arguments 
    """
    parser = argparse.ArgumentParser(description="the intel ese® fuzzer deployment script")
    parser.add_argument("--base_folder", default="/ese1", type=str, help="build release image")
    parser.add_argument("--number_of_instances", type=int, help="build release image")
    parser.add_argument("--build_command", default="./build.sh -c release -u aslr -r", type=str, 
                        help="build release image")
    parser.add_argument('--run_command', help='fuzzer run command')
    
    args = None

    try:
        if len(sys.argv) <= 3:
            parser.print_help()
            print("Usage: python script.py --base_folder <base_folder> --number_of_instances <2-12> --build_command <build command> --run_command <--run command>")
            sys.exit(1)
        if len(sys.argv) >= 1:
            args = parser.parse_args(sys.argv[1:]) 
        return args
    except NameError:
        pass


if __name__ == "__main__":
    #run example: python deployment_tool.py --base_folder ese1 --number_of_instances 2 --run_command "python ./runner.py --config_path config/ipcom_afl_random.yaml"
    args = parse_args()
    print(f'num of folders = {args.number_of_instances}')
    print(f'base_folder = {args.base_folder}')
    print(f'build_command = {args.build_command}')
    print(f'run_command = {args.run_command}')

    list_of_folder = []
    # Step 1: Duplicate the current folder to N folders
    if args.number_of_instances > 1 and args.base_folder:
        list_of_folder = duplicate_folders(args.base_folder, args.number_of_instances)
    elif os.path.exists(args.base_folder):
        list_of_folder = [args.base_folder]

    if args.build_command:
        print(f'now building images for all folders with command: {args.build_command}')
        build_all_folders(args.build_command, list_of_folder)
        build_command =  f'{args.build_command} -r -o build_no_instru'
        build_all_folders(build_command, list_of_folder)

    if args.run_command:
        print(f'now running all fuzzers with command: {args.run_command}')
        run_all_folders(args.run_command, list_of_folder)
