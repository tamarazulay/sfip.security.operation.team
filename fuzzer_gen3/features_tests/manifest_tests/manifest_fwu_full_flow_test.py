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

class ManifestFwuFullFlowTest(Test):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.black_box_utils = Black_box_utils()
        self.data_generator = Data_generator()
        
        print (f'in ManifestFwuFullFlowTest')
        self.expected_print =["failed to read/validate patch manifest.Aborting"]
        self.monitor = Monitor(ese_env="mtl", non_expected_prints = self.non_excpeted_prints, expected_print=self.expected_print)
        self.ese_log_path = self.monitor.ese_log
    
    def post_test(self):
        print (f'in post test - test.py'), 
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
        try:
            print(f'run test of {__file__}')

            i=0
            while(i!=5):
                i+=1
                f = open("../build/SPI_image_backup.bin", "wb+")
                shutil.copy( "../build/SPI_image.bin", "../build/SPI_image_backup.bin",)
                f.close()
                time.sleep(2)
                # ese manifest - offset 549,196  size  2060
                manifests = [{"name":"punit", "offset": 5255548, "data_size":1292}, {"name":"dmu", "offset":4600140, "data_size":1292}]
                manifest = Random.rng.choice(manifests)
                add_info_message(manifest)
                add_info_message(manifest.get("data_size"))
                add_info_message(manifest.get("offset"))
                self.black_box_utils.corrupt_manifest("../build/SPI_image.bin",offset=manifest.get("offset"), data_size=manifest.get("data_size") ) 
                time.sleep(2)

                f = open("../build/SPI_image.bin", "wb+")
                shutil.copy("corrupted.bin", "../build/SPI_image.bin")
                f.close()

                self.simics_handler.open_simics("run_mtl_m.simics")
                time.sleep(80)
                self.simics_handler.write_message_to_simics("c")
                time.sleep(90)
                
                shutil.copy( "../build/SPI_image_backup.bin", "../build/SPI_image.bin",)
                time.sleep(2)
                time.sleep(5)
                if self.monitor.is_crashed() is True or self.monitor.is_halt() is not True:
                    add_info_message('**********************verification************************')
                    self.simics_handler.quit_simics()
                    data = {"feature":"manifest", "data":""}

                    self.flow_in_crash(data)
                    return
                self.simics_handler.quit_simics()
            print('complete run test')
        except Exception as err:
            print(err)
            self.post_test()
        
    def run_test(self):
        self.pre_test()
        self.execute_test()
        

