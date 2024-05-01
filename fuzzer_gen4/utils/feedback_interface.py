from utils.coverage_feedback_utils import *
from utils.simics_coverage_utils import *
from utils.utility import TestStatus, ProjectConfig

class FeedbackInterface:
    def __init__(self, config_data) -> None:
        self.coverage = None
        self.simics_coverage = None
        
        cpu_name = ProjectConfig.feedback_env_to_cpu[config_data.project]
        
        if config_data.host_data.peach_configuration['is_feedback']:
            self.coverage = Coverage_feedback_utils(cpu_name=cpu_name)
        
        if config_data.host_data.peach_configuration['is_simics_feedback']:
            self.simics_coverage = simics_coverage_utils(cpu_name=cpu_name)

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
            
    def after_test(self, soc, smart_fuzzer_setup):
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
