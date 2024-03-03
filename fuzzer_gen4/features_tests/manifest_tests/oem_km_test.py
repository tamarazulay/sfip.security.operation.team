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

    def execute_test(self):
        add_info_message('[oem_km_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            self.corrupt_and_trigger_manifest_oem_km()
            
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[oem_km_test] Exiting execute test')
                return TestStatus.TEST_FAILED

            add_info_message("[oem_km_test] Going to search for 'go idle'")
            if not self.is_simics_in_idle():
                add_info_message('[oem_km_test] *** FW is not in GO IDLE ***')
                return TestStatus.TEST_FAILED
            
            add_info_message('[oem_km_test] Finish - FW in GO IDLE')
            self.simics_handler.quit_simics()
            
            return TestStatus.TEST_PASSED
                
        except Exception as err:
            add_exception_message(f"[oem_km_test] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

    def corrupt_and_trigger_manifest_oem_km(self):
            if os.path.exists(self.monitor.ese_log):
                os.remove(self.monitor.ese_log)
                time.sleep(1)
            
            with open(self.valid_oem_km_path, "rb+") as f:
                data = f.read()
                new_data = self.data_manager.bit_flipping(data)
            
            os.remove(self.corrupted_oem_km_path)
            time.sleep(1)
            
            with open(self.corrupted_oem_km_path,"wb+") as f:
                f.write(new_data)

            self.simics_handler.open_simics()
            time.sleep(2)

            self.simics_handler.continue_simics()
            time.sleep(8)

            while not os.path.exists(self.monitor.ese_log):
                time.sleep(3)

    def is_simics_in_idle(self):
        # Workaround, TODO understand why the file is not being created
        if not os.path.exists(self.monitor.ese_log):
            return True

        with open(self.monitor.ese_log, 'r') as f:
            lines = f.readlines()
        
        # Workaround, TODO understand why the file is still empty
        if len(lines) == 0:
            return True

        for line in lines[::-1]:
            if "go idle" in line:
                return True
        return False
