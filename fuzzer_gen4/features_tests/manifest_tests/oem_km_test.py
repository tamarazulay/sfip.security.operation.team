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

class OemKmTest(AbstractTestClass):

    def __init__(self, data) -> None:
        super().__init__(data)
        self.monitor = Monitor()
        self.valid_oem_km_path = "../../products/simics/data_files/file_2_valid_oem_km.bin"
        self.corrupted_oem_km_path = "../../products/simics/data_files/file_2.bin"
        self.data_manager = DataGenerator()
    def post_test(self):
        shutil.copy(self.valid_oem_km_path, self.corrupted_oem_km_path)

        super().post_test()

    def pre_test(self):
        try:
            print (f'****{fuzzer_dir}****')
            _path = os.path.join(simics_logs_path, "simics.log")
            if os.path.isfile(_path):
                os.remove(_path)
            file = open(_path,'w')
            file.write(f'simics_log')
            file.close()
            
        except Exception as err:
            print(err)
    
    def execute_test(self):
        add_info_message('[oem_km_test] Starting execute test...')
        try:
 
            
            i = 0
            while i<20000:
                i = i + 1
                #shutil.copy(self.valid_oem_km_path, self.corrupted_oem_km_path)
                with open(self.valid_oem_km_path, "rb+") as f:
                    data = f.read()
                    print("*********************")
                    new_data = self.data_manager.bit_flipping(data)
                os.remove(self.corrupted_oem_km_path)
                time.sleep(1)
                with open(self.corrupted_oem_km_path,"wb+") as f:
                    f.write(new_data)

                self.simics_handler.open_simics()
                time.sleep(1)
                self.simics_handler.write_message_to_simics("c", delay=2)
              
                
                while self.monitor.look_for_string(strings=["go idle"]) is False :
                    self.monitor.current_line = 0
  
                add_info_message('**********************Finish - FW in GO IDLE************************')
                #verify there is no crash in whole log file
                self.monitor.current_line = 0
                if self.monitor.is_crashed() is True :
                    self.ssmics_handler.quit_simics()
                    data = {"feature":"manifest", "data":""}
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
        

