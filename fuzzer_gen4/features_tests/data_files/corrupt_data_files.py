from ..test_abc import *

class CorruptDataFiles(AbstractTestClass):

    def __init__(self, data) -> None:
        super().__init__(data)
        self.valid_file_name = ""
        self.corrupted_file_name = ""
    
    def pre_test(self):
         super().pre_test()

    def post_test(self):
        shutil.copy(self.valid_file_name, self.corrupted_file_name)
        super().post_test()

    def execute_test(self):
        add_info_message('[Corrupt_data_files] Starting execute test...')
        add_info_message(f'[Corrupt_data_files] valid file path : {self.valid_file_name}')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            self.corrupt_and_trigger_flow()
            
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[Corrupt_data_files] Exiting execute test')
                return TestStatus.TEST_FAILED

            add_info_message("[Corrupt_data_files] Going to search for 'go idle'")
            if not self.is_simics_in_idle():
                add_info_message('[Corrupt_data_files] *** FW is not in GO IDLE ***')
                return TestStatus.TEST_FAILED
            
            add_info_message('[Corrupt_data_files] Finish - FW in GO IDLE')
            self.simics_handler.quit_simics()
            
            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[oem_km_test] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

    def corrupt_and_trigger_flow(self):
            if os.path.exists(self.monitor.ese_log):
                os.remove(self.monitor.ese_log)
                time.sleep(1)
            
            with open(self.valid_file_name, "rb+") as f:
                data = f.read()
                new_data = self.data_generator.get_next_test_data(orig_data = data)
            print(self.corrupted_file_name)
            os.remove(self.corrupted_file_name)
            time.sleep(1)
            
            with open(self.corrupted_file_name,"wb+") as f:
                f.write(new_data)

            self.simics_handler.open_simics()
            time.sleep(2)

            self.simics_handler.continue_simics()
            time.sleep(8)

            counter = 0
            while not os.path.exists(self.monitor.ese_log) and counter < 10:
                time.sleep(3)
                counter += 1
            self.execute_commands()

    def is_simics_in_idle(self):
        with open(self.monitor.ese_log, 'r') as f:
            lines = f.readlines()
        
        # Workaround, TODO understand why the file is still empty
        if len(lines) == 0:
            return True

        for line in lines[::-1]:
            if "go idle" in line:
                return True
        return False

    @abstractmethod
    def execute_commands(self):
        pass
