from ..test_abc import *

class OsseMfstFullFlowAbstractTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.expected_print =["Unrecoverable Error path was taken"]
        self.ese_log_path = self.monitor.ese_log
        
        # The next field is the only change between all OSSE tests. Every test will fill this field with its own data.
        self.data_to_corrupt = {}

    def execute_test(self):
        add_info_message('[OsseMfstFullFlowAbstractTest] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            shutil.copy( "../build/SPI_image.bin", "../build/SPI_image_backup.bin",)
            
            self.black_box_utils.corrupt_data_fullflow("../build/SPI_image.bin", self.data_to_corrupt) 
            time.sleep(2)

            self.simics_handler.open_simics()
            time.sleep(30)
            self.simics_handler.write_message_to_simics("c", delay=90)
            
            shutil.copy( "../build/SPI_image_backup.bin", "../build/SPI_image.bin",)
            time.sleep(5)
            
            if self.monitor.is_crashed() or not self.monitor.is_halt():
                self.crash_flow()
                add_info_message('[manifest_fwu_test] Exiting execute test')
                return TestStatus.TEST_FAILED

            data = self.simics_handler.verify_docker_alive_return_container_id()
            while (data!=""):
                add_info_message(f'************trying to quit simics!***********')
                self.simics_handler.quit_simics()
                data = self.simics_handler.verify_docker_alive_return_container_id()

            time.sleep(3)
            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[OsseMfstFullFlowAbstractTest] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR
