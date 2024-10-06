import shutil
from pathlib import Path

from .simics_handler import *
from .log_wrapper import *

class simics_cpp_device_afl_ngram:
    def __init__(self, cpu_name, ngram_size) -> None:
        self.simics_handler = SimicsHandler()
        self.load_script = False
        self.cpu_name = cpu_name
        self.ngram_size = ngram_size

        root_dir_path = Path(__file__).cwd().parent.parent
        self.simics_logs_path = root_dir_path / "simics_logs"

    def afl_start(self):
        self.simics_handler.stop_simics()
        if not self.load_script:
            self.simics_handler.write_message_to_simics("load-module module = afl_coverage")
            self.simics_handler.write_message_to_simics('@afl_instance = SIM_create_object(SIM_get_class("afl_coverage"), "afl_instance", [])')

            self.load_script = True

        self.simics_handler.write_message_to_simics(f"@afl_instance.ngram_size={self.ngram_size}")
        self.simics_handler.write_message_to_simics(f"@afl_instance.iface.afl_coverage.start_afl(conf.{self.cpu_name}.processor_number)")
        self.simics_handler.continue_simics()

    def get_feedback(self):
        coverage_file = 'afl_coverage.bin'
        self.simics_handler.stop_simics()
        self.simics_handler.write_message_to_simics(f'@afl_instance.iface.afl_coverage.end_afl("{coverage_file}",conf.{self.cpu_name}.processor_number)')
        self.simics_handler.continue_simics()

        # Define the paths
        source_file =        self.simics_logs_path / coverage_file
        destination_folder = self.simics_logs_path / 'coverage_saves'

        # Create the destination folder if it doesn't exist
        destination_folder.mkdir(parents=True, exist_ok=True)

        # Count the number of files in the destination folder
        file_count = len([name for name in destination_folder.iterdir() if name.is_file()])

        # Create the destination file path with the new index
        destination_file = destination_folder / f'coverage_{file_count}.bin'

        # Copy the source file to the destination with the new name
        shutil.copy2(source_file, destination_file)

        print(f'File saved as {destination_file}')

        with open(source_file, "rb") as f:
            res = f.read()

        source_file.unlink()

        return res
