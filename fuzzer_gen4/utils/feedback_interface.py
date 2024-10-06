from utils.coverage_feedback_utils import *
from utils.simics_coverage_utils import *
from utils.simics_cpp_device_afl import *
from utils.simics_cpp_device_afl_ngram import *
from utils.peach_setup import *
from utils.utility import TestStatus, ProjectConfig

import shutil
from pathlib import Path

class FeedbackInterface:
    def __init__(self, config_data) -> None:
        self.coverage = None
        self.simics_coverage = None

        cpu_name = ProjectConfig.feedback_env_to_cpu[config_data.project]

        if config_data.host_data.peach_configuration['is_feedback']:
            self.coverage = Coverage_feedback_utils(cpu_name=cpu_name)

        if config_data.host_data.peach_configuration['is_simics_feedback']:
            self.simics_coverage = simics_coverage_utils(cpu_name=cpu_name)

        if config_data.host_data.peach_configuration['is_simics_cpp_feedback']:
            root_dir = Path(__file__).cwd().parent.parent
            file_list = ['afl_coverage.so']
            source_path = root_dir / 'core' / 'fuzzer_gen4' / 'data' / 'feedback'
            destination_path = root_dir / 'simics_logs' / 'linux64' / 'lib'
            for file_name in file_list:
                source_file = source_path / file_name
                destination_file = destination_path / file_name
                destination_file.parent.mkdir(parents=True, exist_ok=True)  # Ensure the destination directory exists
                shutil.copy(source_file, destination_file)

            self.simics_coverage = simics_cpp_device_afl(cpu_name=cpu_name)
        
        if config_data.host_data.peach_configuration['is_ngram_feedback']:
            root_dir = Path(__file__).cwd().parent.parent
            file_list = ['afl_coverage.so']
            source_path = root_dir / 'core' / 'fuzzer_gen4' / 'data' / 'feedback' / 'ngram'
            destination_path = root_dir / 'simics_logs' / 'linux64' / 'lib'
            for file_name in file_list:
                source_file = source_path / file_name
                destination_file = destination_path / file_name
                destination_file.parent.mkdir(parents=True, exist_ok=True)  # Ensure the destination directory exists
                shutil.copy(source_file, destination_file)

            self.simics_coverage = simics_cpp_device_afl_ngram(cpu_name=cpu_name, ngram_size=config_data.host_data.ngram_size)

    def clear_bitmap(self):
        # Clean the bitmap
        if self.coverage:
            # Clean the flag to init the bitmap in next get_feedback call
            self.coverage.is_coverage_initialized = False

            self.coverage.get_feedback()

        # Clean the flag to load the afl python to simics in next boot
        if self.simics_coverage:
            self.simics_coverage.load_script = False

    def before_test(self):
        if self.simics_coverage:
            self.simics_coverage.afl_start()

    def after_test(self, soc, smart_fuzzer_setup: PeachSmartFuzzer):
        try:
            if self.coverage:
                bitmap = self.coverage.get_feedback()
                smart_fuzzer_setup.send_bitmap(soc, bitmap)

            if self.simics_coverage:
                bitmap = self.simics_coverage.get_feedback()
                smart_fuzzer_setup.send_bitmap(soc, bitmap)

            return TestStatus.TEST_PASSED

        except Exception as e:
            add_info_message(f'[FeedbackInterface] An error occured in after_test.\n{e}')
            return TestStatus.TEST_ERROR
