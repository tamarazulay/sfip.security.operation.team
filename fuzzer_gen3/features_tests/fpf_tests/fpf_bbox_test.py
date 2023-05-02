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

class FpfBboxTest(Test):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.black_box_utils = Black_box_utils()
        self.data_generator = Data_generator()
        self.monitor = Monitor(ese_env="standalone", non_expected_prints = self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log

    def post_test(self):
        super().post_test()

    def pre_test(self):
        try:
            super().pre_test()
        except Exception as err:
            print(err)

    def execute_test(self):
        try:
            print(f'run test of {__file__}')
            i=0
            while(i!=1):
                i+=1

                fuse_new_value = 0x61
                fuse_id = 0x4000a700
                self.black_box_utils.trigger_set_svn(fuse_id=fuse_id, fuse_new_value=fuse_new_value, sender="me", delay = 2)
                time.sleep(6)
                self.black_box_utils.trigger_get_svn(fuse_id=fuse_id, data_type=1, delay = 2)
                time.sleep(5)

                if(self.monitor.is_crashed() is True):
                    data = {"feature":"fpf", "data":""}
                    self.flow_in_crash(data)
                    self.simics_handler.quit_simics()

                    return
            self.simics_handler.quit_simics()
            print('complete run test')
        except Exception as err:
            print(err)
            self.post_test()
        
    def run_test(self):
        self.pre_test()
        self.execute_test()
        

