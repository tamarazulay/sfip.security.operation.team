import argparse
import logging
import subprocess
import os


# Set up logging
logging.basicConfig(filename='script_runner.log', level=logging.INFO,
                    format='%(asctime)s %(levelname)s: %(message)s')


# Map the script name to the corresponding Python script file name
script_map = {
    'cet': os.path.join('..', 'CET_checker', 'cet_in_binary_check.py'),
    'canary': os.path.join('..', 'CanaryAnalyzer', 'canary_analyser.py'),
    'endbr': os.path.join('..', 'EndbrChecker', 'endbr_checker.py'),
    'func_ptr': os.path.join('..', 'FunctionPointerChecker', 'function_pointer_checker.py'),
}


def arg_parser():
    # Define the command-line arguments using argparse
    parser = argparse.ArgumentParser(description='Execute one or more ESE Security Tools.')
    parser.add_argument('scripts', nargs='+', choices=['cet', 'canary', 'endbr', 'func_ptr'], help='The tools to execute.')
    parser.add_argument('--elf_path', type=str, required=True, help='Path to the .elf file to be analyzed')
    parser.add_argument('--dp', type=str, help='Path to the dump file to be generated and analyzed')
    parser.add_argument('--dd', type=str, help='Delete the dump file after the test completes')
    parser.add_argument('--debug', type=str, help='Enable debug output')

    # Parse the command-line arguments
    args = parser.parse_args()
    return args


def exec_cmd(command):
    # Log the command that will be executed
    logging.info(f"Executing command: {' '.join(command)}")

    try:
        # Execute the command to run the current script
        subprocess.run(command, check=True)
        return True

    except subprocess.CalledProcessError as e:
        # Log the error message and captured output of the failed script execution
        logging.error(f"Script execution failed with exit code {e.returncode}. Error message:\n{e.stderr.decode()}")
    except Exception as e:
        # Log any other exceptions that may have occurred
        logging.error(f"An error occurred while executing the script: {str(e)}")

    return False


def main():
    # Loop through the specified scripts and execute each one
    for script in args.scripts:
        # Construct the command to execute the current script
        cmd = ['python', script_map[script], '--elf_path', args.elf_path]
        if args.dp:
            cmd.append('--dump_path')
            cmd.append(args.dp)
        if args.dd:
            cmd.append('-dd')
        if args.debug and script is not 'canary':
            cmd.append('-debug')

        exec_cmd(cmd)


if __name__ == '__main__':
    main()
