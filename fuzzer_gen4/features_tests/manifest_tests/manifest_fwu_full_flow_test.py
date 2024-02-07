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

class ManifestFwuFullFlowTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.expected_print =["failed to read/validate patch manifest.Aborting"]
        self.monitor = Monitor(ese_env="lnl",
                               non_expected_prints=self.non_excpeted_prints,
                               expected_print=self.expected_print)
        self.ese_log_path = self.monitor.ese_log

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
        add_info_message('[manifest_fwu_full_flow_test] Starting execute test...')
        try:

            while True:
                with open("../build/SPI_image_backup.bin", "wb+") as f:
                    shutil.copy( "../build/SPI_image.bin", "../build/SPI_image_backup.bin",)

                time.sleep(2)
                # ese manifest - offset 549,196  size  2060
         
                #manifests = [{"name":"ese", "offset":  3240268, "data_size":5396}, {"name":"punit", "offset": 3633676, "data_size":1564}, {"name":"dmu", "offset":4309708, "data_size":1820}]
                manifests = [ {"name":"cpd", "offset": 4308992, "data_size":716},{"name":"bpdt", "offset": 6266880, "data_size":75},{"name":"dmu", "offset":4309708, "data_size":1820}]
                manifest = self.data_generator.rng.choice(manifests)
                add_info_message(manifest)
                add_info_message(manifest.get("data_size"))
                add_info_message(manifest.get("offset"))
                self.black_box_utils.corrupt_data_fullflow("../build/SPI_image.bin",offset=manifest.get("offset"), data_size=manifest.get("data_size") ) 
                time.sleep(2)

                self.simics_handler.open_simics("run_lnl_m.simics")
                time.sleep(20)
                self.simics_handler.write_message_to_simics("c", delay=90)
                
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
                time.sleep(3)
            print('complete run test')
        except Exception as err:
            print(err)
            self.post_test()
