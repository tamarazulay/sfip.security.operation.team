
from .simics_handler import *
from .log_wrapper import *
import os

curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..","..","..", "simics_logs")


class simics_cpp_device_afl:
    def __init__(self, cpu_name) -> None:
        self.simics_handler = SimicsHandler()
        self.load_script = False
        self.cpu_name = cpu_name

    def afl_start(self):
        self.simics_handler.stop_simics()
        if not self.load_script:
            self.simics_handler.write_message_to_simics("load-module module = afl_coverage")
            self.simics_handler.write_message_to_simics('@afl_instance = SIM_create_object(SIM_get_class("afl_coverage"), "afl_instance", [])')

            self.load_script = True

        self.simics_handler.write_message_to_simics(f"@afl_instance.iface.afl_coverage.start_afl(conf.{self.cpu_name}.processor_number)")
        self.simics_handler.continue_simics()

    def get_feedback(self):
        coverage_file = 'afl_coverage.bin'
        self.simics_handler.stop_simics()
        self.simics_handler.write_message_to_simics(f'@afl_instance.iface.afl_coverage.end_afl("{coverage_file}",conf.{self.cpu_name}.processor_number)')
        self.simics_handler.continue_simics()

        # Define the paths
        source_file = os.path.join(simics_logs_path, coverage_file)
        destination_folder = os.path.join(simics_logs_path, 'coverage_saves')

        # Create the destination folder if it doesn't exist
        os.makedirs(destination_folder, exist_ok=True)

        # Count the number of files in the destination folder
        file_count = len([name for name in os.listdir(destination_folder) if os.path.isfile(os.path.join(destination_folder, name))])

        # Create the destination file path with the new index
        destination_file = os.path.join(destination_folder, f'coverage_{file_count}.bin')

        import shutil
        # Copy the source file to the destination with the new name
        shutil.copy2(source_file, destination_file)

        print(f'File saved as {destination_file}')

        with open(os.path.join(simics_logs_path, coverage_file),"rb") as f:
            res = f.read()
        
        os.remove(os.path.join(simics_logs_path, coverage_file))
        
        return res
