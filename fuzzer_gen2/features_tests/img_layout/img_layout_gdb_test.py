import sys
from pathlib import Path
import inspect
import time
import os
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
print(f'the cirr dir is {curr_dir}')
#print("In module products sys.path[0], __package__ ==", sys.path[0], __package__)
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.log_wrapper import *
from utils.simics_handler import *
from ..test_gdb import *

class ImageLayoutGdbTest (TestGdb):
    def __init__(self, data) -> None:
        print (f'in ImageLayoutGdbTest')
        print(data)

        self.simics_handler = SimicsHandler()
        self.ult_test_list = []
        self.flowsToFuzz = []
        print("**********************************************************************")
        
        #for test in data.internal_parms:
        ult_data = data.inject_method.internal_parms
        print(ult_data.function_name)
        print (f"55555555555555555555{ult_data.fuzz_varriable}55555555555555555555")
        print(data.feature.name)
        self.ult_test_list.append(ult_data)
        self.flowsToFuzz.append(FlowToFuzz(ult_data.function_name,ult_data.dynamic_data, ult_data.ult_test_name,
            ult_data.fuzz_parameters,feature = data.feature.name))
        self.flowsToFuzz.append(FlowToFuzz("img_layout_validate_cpd", "num_of_entries", "img_layout_ult_validate_cpd_pos", True, "","img_layout_tests"))

        super().__init__(data, self.flowsToFuzz, False, "img_layout_validate_bpdt" )
        
    def post_test(self):
        return super().post_test()
    
    def pre_test(self):
        print (f'in ImageLayoutGdbTest.pre_test')
        self.create_gdb_fuzzer_env()
        time.sleep(2)
        gdb.events.stop.connect(self.my_breakpoint_handler) 
        self.gdb_handler.gdb_set_breakpoint(["tester_ev_hdlr_sys_init"])
        add_info_message('----------------------------------------------')
        self.gdb_handler.gdb_set_breakpoint(["tester_init"], False)
        
        #print (str(ult_test_list) )
        for ult_test in self.ult_test_list:
            self.gdb_handler.gdb_set_breakpoint([ult_test], False)
        
        time.sleep(2) # waiting to idle 

    def execute_test(self):
        return super().execute_test()

    def run_test(self):
        add_info_message('in run_test of test gdb leaf')

        print(f'run test of {__file__}')
        self.pre_test()
        super().run_test()

        #self.simics_handler.quit_simics()
        
        