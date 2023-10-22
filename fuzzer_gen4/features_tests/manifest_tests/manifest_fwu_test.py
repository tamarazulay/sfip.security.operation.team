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
            i=0
            ese_size = self.black_box_utils.get_ese_image(socket = self.soc, is_master = self.is_master, smart_fuzzer=self.smart_fuzzer_setup)
            while(True):
                pass
                i+=1
                test_case_data = self.black_box_utils.trigger_corrupted_fw_update_flow(ese_size, delay = 1,socket = self.soc, smart_fuzzer=self.smart_fuzzer_setup) 
                time.sleep(2)
                if self.monitor.is_crashed():
                    data = {"feature":"manifest", "data":""}
                    self.flow_in_crash(data)
                    add_info_message('[manifest_fwu_test] Exiting execute test')
                    return
                if self.data.host_data.is_feedback:
                    bitmap = self.coverage.get_feedback()
                    self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap, test_case_data)
            
            self.simics_handler.quit_simics()
            add_info_message('Complete to run the test')
        except Exception as err:
            add_error_message(f"Exception in execute_test!!!\n {err}")
            self.simics_handler.quit_simics()
        
    def run_test(self):
        self.pre_test()
        self.execute_test()
        self.post_test()
        

