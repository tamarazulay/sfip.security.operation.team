import sys
import os
import inspect
from pathlib import Path
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from ..test_abc import *


class ManifestFwuTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.data = data
        self.monitor = Monitor(ese_env="standalone", non_expected_prints = self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log

    def pre_test(self):
        self.black_box_utils.get_ese_image()
        return super().pre_test()

    def execute_test(self):
        add_info_message('[manifest_fwu_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[manifest_fwu_test] data from verify_docker_alive_return_container_id: {data}')
            if data == "":
                return TestStatus.TEST_ERROR

            # Start test
            if self.data.host_data.is_simics_feedback:
                self.simics_coverage.afl_start()

            self.black_box_utils.trigger_corrupted_fw_update_flow(ese_size=0,
                                                                    delay=4,
                                                                    socket=self.soc,
                                                                    smart_fuzzer=self.smart_fuzzer_setup)

            # Check after test
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[manifest_fwu_test] Exiting execute test')
                return TestStatus.TEST_FAILED
            
            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[manifest_fwu_test] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR
