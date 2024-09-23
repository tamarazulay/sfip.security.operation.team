from pathlib import Path
import pathlib

from utils.simics_handler import *

class SimicsCoverageCppDeviceUtils:
    def __init__(self) -> None:
        self.simics_handler = SimicsHandler()
        self.load_script = False
        root_dir_path = Path(__file__).cwd().parent.parent
        self.simics_logs_path = root_dir_path / "simics_logs"
  

    def coverage_start(self):
        if not self.load_script:
            self.simics_handler.write_message_to_simics(f"load-module module = cpp_dev", delay=2)
            self.simics_handler.write_message_to_simics(f'@cpp_dev_instance = SIM_create_object(SIM_get_class("cpp_dev"), "cpp_dev_instance", [])', delay=2)
            self.load_script = True
        self.simics_handler.stop_simics()
        self.simics_handler.write_message_to_simics(f"@cpp_dev_instance.iface.lighthouse.start_trace()", delay=2)
        self.simics_handler.continue_simics()

    def get_coverage(self):
        # Define the paths
        destination_folder = self.simics_logs_path / 'ezcov_files'
        merge_file_path= destination_folder/'ezcov_merged.ezcov'
        # Create the destination folder if it doesn't exist
        destination_folder.mkdir(parents=True, exist_ok=True)
        # Create ezcov merge file if does not exist.
        f = open(merge_file_path, "a")

        destination_file = 'ezcov_temp.ezcov'
        destination_file_path = destination_folder / destination_file

        self.simics_handler.stop_simics()
        self.simics_handler.write_message_to_simics(f'@cpp_dev_instance.iface.lighthouse.end_trace("/workspace/simics_logs/ezcov_files/{destination_file}","/workspace/core/build/efw.elf")', delay=2)
        
        self.union_cov(input_file1= destination_folder/'ezcov_merged.ezcov', input_file2=destination_file_path)
        try:
            os.remove(destination_file_path)
            print(f"File '{destination_file_path}' deleted successfully.")
        except FileNotFoundError: 
            print(f"File '{destination_file_path}' not found.")


        self.simics_handler.continue_simics()

    def union_cov(self, input_file1, input_file2):
        union_file=input_file1
        unioun_cov=set()

        # for file in os.listdir(input_dir):
        with open(input_file1, "r") as f:
            unioun_cov|=set(f.readlines()[1:])
        
        try:
            with open(input_file2, "r") as f:
                unioun_cov|=set(f.readlines()[1:])
        except FileNotFoundError:
            pass

        # before overwrinting the union file, i want to check if union_cov has new data that arent in the file and just print the new data
        # Read the existing contents of the union file
        try:
            with open(union_file, "r") as f:
                existing_data = set(f.readlines()[1:])
        except FileNotFoundError:
            existing_data = set()

        # Find new data
        new_data = unioun_cov - existing_data

        # Print the new data
        if new_data:
            for line in new_data:
                add_info_message(f'New data: {line}')

        with open(union_file,"w") as f:
            f.write('EZCOV VERSION: 1\n') 
            for line in unioun_cov:
                f.write(line)
