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

class LayoutPointerFlowTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.expected_print =["Unrecoverable Error path was taken"]
        rom_unexpected_prints = ["ROM Default NM","ROM Default Trap Handler","ROM Page Fault"]
        self.non_excpeted_prints = rom_unexpected_prints + self.non_excpeted_prints
        self.monitor = Monitor(ese_env="lnl_osse",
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
                layout_pointer_offset_1= int(0xb09010)
                layout_pointer_offset_2 = layout_pointer_offset_1 + int(0x1000)
                layout_pointer = {"name":"image_layout", "offset1": layout_pointer_offset_1,"offset2": layout_pointer_offset_2, "data_size":44}
                self.black_box_utils.corrupt_data_fullflow("../build/SPI_image.bin",layout_pointer ) 
                time.sleep(2)

                self.simics_handler.open_simics("run_lnl_m.simics")
                time.sleep(30)
                self.simics_handler.write_message_to_simics("c", delay=120)
                
                shutil.copy( "../build/SPI_image_backup.bin", "../build/SPI_image.bin",)
                time.sleep(5)
                if self.monitor.is_crashed() is True or self.monitor.is_halt() is not True:
                    add_info_message('**********************verification************************')
                    self.simics_handler.quit_simics()
                    data = {"feature":"manifest", "data":""}
                    self.flow_in_crash(data)
                    return
                data = self.simics_handler.verify_docker_alive_return_container_id()
                while (data!=""):
                    add_info_message(f'************trying to quit simics!***********')
                    self.simics_handler.quit_simics()
                    data = self.simics_handler.verify_docker_alive_return_container_id()
                time.sleep(3)
        except Exception as err:
            add_error_message(err)
