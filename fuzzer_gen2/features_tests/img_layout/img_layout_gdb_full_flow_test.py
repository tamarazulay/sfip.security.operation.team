import sys
from pathlib import Path
import inspect
import time
import os
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.log_wrapper import *
from utils.simics_handler import *
from ..test_gdb import *
from utils.monitor import *

class ImageLayoutFullFlowTest (TestGdb):
    #def __init__(self, ult_test_data) -> None:
    def __init__(self, data) -> None:
        print("ImageLayoutFullFlowTest.__init__")
        print({data})
        self.simics_handler = SimicsHandler()

        self.flowsToFuzz = []
        func_data = data.inject_method.internal_parms
        self.function_name = func_data.function_name
        self.flowsToFuzz.append(FlowToFuzz(f"{self.function_name}", f"{func_data.dynamic_data}"))
        
        super().__init__(data, self.flowsToFuzz, True, f"{self.function_name}")
        self.is_full_flow = True
        print (f'in ImageLayoutFullFlowTest')
        self.monitor = Monitor(ese_env="mtl", non_expected_prints = self.non_excpeted_prints)
        
    def post_test(self):
        return super().post_test()
    
    def pre_test(self):
        self.create_gdb_fuzzer_env()
        time.sleep(2)
        gdb.events.stop.connect(self.my_breakpoint_handler) 
        gdb.events.cont.connect(self.breakpoint_handler_in_con) 
        self.gdb_handler.gdb_set_breakpoint([f"{self.function_name}"])
        time.sleep(10) # waiting to idle 

    def execute_test(self):
        return super().execute_test()

    def run_test(self):
        print(f'run test of {__file__}')
        self.pre_test()
        super().run_test()
        

        
        