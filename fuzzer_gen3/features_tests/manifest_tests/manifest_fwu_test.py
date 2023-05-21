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


class ManifestFwuTest(Test):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.black_box_utils = Black_box_utils()
        self.data_generator = Data_generator()
        self.data = data
        print (f'in Manifest_fwu_test')
        self.monitor = Monitor(ese_env="standalone", non_expected_prints = self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log
    
    def post_test(self):
        print (f'in post test - test.py'), 
        super().post_test()

    def pre_test(self):
        try:
            print (f'in Manifest_pre_test')

            super().pre_test()
            add_info_message("Pre test completed!")
            print("*********************Pre test completed!")
                       
        except Exception as err:
            add_error_message("exception in pre test!!!!")
            add_error_message(err)

    def execute_test(self):
        try:
            print(f'run test of {__file__}')
            i=0
            ese_size = self.black_box_utils.get_ese_image(socket = self.soc)
            while(True):
                i+=1

                self.black_box_utils.trigger_corrupted_fw_update_flow(ese_size, delay = 1,socket = self.soc) 
                time.sleep(2)
                if(self.monitor.is_crashed() is True):
                    data = {"feature":"manifest", "data":""}
                    self.flow_in_crash(data)
                    return
            self.simics_handler.quit_simics()
            print('complete run test')
        except Exception as err:
            add_error_message("exception in execute_test!!!!")
            add_error_message(err)
            self.post_test()
        
    def run_test(self):
        self.pre_test()
        self.execute_test()
        self.post_test()
        

