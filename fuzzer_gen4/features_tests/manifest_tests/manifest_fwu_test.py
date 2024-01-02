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
            while(True):
                pass
                i+=1
                self.black_box_utils.trigger_corrupted_fw_update_flow(ese_size=0, \
                    delay = 1,socket = self.soc, smart_fuzzer=self.smart_fuzzer_setup, data_model = self.data_from_test.host_data.data_model ) 
                if self.monitor.is_crashed():
                    data = {"feature":"manifest", "data":""}
                    self.flow_in_crash(data)
                    add_info_message('[manifest_fwu_test] Exiting execute test')
                    return
                if self.data.host_data.is_feedback:
                    bitmap = self.coverage.get_feedback()
                    add_info_message("now sending bitmap message")
                    self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)

        except Exception as err:
            add_exception_message(f"Exception in execute_test!!!\n {err}")

    def run_test(self):
        try:
            self.pre_test()
            self.execute_test()
        except Exception as e:
            add_error_message(f'[run_test] {e}')
        finally:
            self.post_test()
