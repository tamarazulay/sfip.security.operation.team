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
    
    def post_test(self):
        super().post_test()

    def pre_test(self):
        try:
            super().pre_test()
        except Exception as err:
            add_exception_message(f'[manifest_fwu_test] Exception in pre_test\n{err}')

    def execute_test(self):
        add_info_message('[manifest_fwu_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[manifest_fwu_test] {data }')
            if(data ==  ""):
                return -1
        
            # Start test
            if self.data.host_data.is_simics_feedback:
                self.simics_coverage.afl_start()

            self.black_box_utils.trigger_corrupted_fw_update_flow(ese_size=0,
                                                                    delay=4,
                                                                    socket=self.soc,
                                                                    smart_fuzzer=self.smart_fuzzer_setup)


            # Check after test
            if self.monitor.is_crashed():
                data = {"feature":"manifest", "data":""}
                self.flow_in_crash(data)
                add_info_message('[manifest_fwu_test] Exiting execute test')
                return

            # Feedback after test
            if self.data.host_data.is_feedback:
                bitmap = self.coverage.get_feedback()
                self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)

            if self.data.host_data.is_simics_feedback:
                bitmap = self.simics_coverage.get_feedback()
                self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)

        except Exception as err:
            add_exception_message(f"Exception in execute_test!!!\n {err}")

    def run_test(self):
        error_counter = 0
        self.pre_test()
        while(True):
            status = self.execute_test()
            if(error_counter == 3):
                break
            if (status == -1):
                error_counter = error_counter +1
                self.recovery()
        self.post_test()


    def recovery(self):
        add_info_message('[manifest_fwu_test] recovery')
        if self.monitor.is_crashed():
            data = {"feature":"manifest", "data":""}
            self.flow_in_crash(data)
            add_info_message('[manifest_fwu_test] Exiting execute test')
            return
        self.simics_handler.open_simics()
        self.simics_handler.continue_simics()

        if self.data_from_test.host_data.is_feedback:
            self.coverage.get_feedback()
        


