from ..test_abc import *

class OsseMfstFullFlowAbstractTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.expected_print =["Unrecoverable Error path was taken"]
        self.ese_log_path = self.monitor.ese_log
        self.spi_image_path = "../build/SPI_image.bin"
        self.spi_image_backup_path = "../build/SPI_image_backup.bin"
        
        # The next field is the only change between all OSSE tests. Every test will fill this field with its own data.
        self.data_for_all_tests = {
            feature.oskm_cpd:       {"name": "cpd",           "offset1": int(0xb91000), "offset2": int(0xb91000+0xcc000), "data_size": 44},
            feature.oskm_mfst:      {"name": "mfst",          "offset1": int(0xb910ec), "offset2": int(0xb910ec+0xcc000), "data_size": 5196},
            feature.osrt_cpd:       {"name": "cpd",           "offset1": int(0xb97000), "offset2": int(0xb97000+0xcc000), "data_size": 92},
            feature.osrt_mfst:      {"name": "mfst",          "offset1": int(0xb9711c), "offset2": int(0xb9711c+0xcc000), "data_size": 1112},
            feature.ossr_cpd:       {"name": "cpd",           "offset1": int(0xb66000), "offset2": int(0xb66000+0xcc000), "data_size": 140},
            feature.ossr_mfst:      {"name": "mfst",          "offset1": int(0xb6614c), "offset2": int(0xb6614c+0xcc000), "data_size": 2476},
            feature.osse_bpdt:      {"name": "bpdt",          "offset1": int(0xb65000), "offset2": int(0xb65000+0xcc000), "data_size": 60},
            feature.layout_pointer: {"name": "image_layout",  "offset1": int(0xb09010), "offset2": int(0xb09010+0x1000),  "data_size": 88}
        }
        self.data_to_corrupt = self.data_for_all_tests[self.data_from_test.feature]

    def pre_test(self):
        metadata = extract_data_from_bin_file(bin_file=self.spi_image_path,
                                              data=self.data_to_corrupt)
        
        with open('extracted_osse.bin', 'wb+') as f:
            f.write(metadata)

        return super().pre_test()
    
    def execute_test(self):
        add_info_message('[OsseMfstFullFlowAbstractTest] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            shutil.copy(self.spi_image_path, self.spi_image_backup_path,)
            
            self.black_box_utils.corrupt_data_fullflow(bin_file=self.spi_image_path,
                                                       data=self.data_to_corrupt)
            time.sleep(2)

            self.simics_handler.open_simics()
            time.sleep(30)
            self.simics_handler.continue_simics(delay=90)
            
            shutil.copy(self.spi_image_backup_path, self.spi_image_path,)
            time.sleep(5)
            
            if self.monitor.is_crashed() or not self.monitor.is_halt():
                self.crash_flow()
                add_info_message('[manifest_fwu_test] Exiting execute test')
                return TestStatus.TEST_FAILED

            data = self.simics_handler.verify_docker_alive_return_container_id()
            while data != "":
                add_info_message(f'************trying to quit simics!***********')
                self.simics_handler.quit_simics()
                data = self.simics_handler.verify_docker_alive_return_container_id()

            time.sleep(3)
            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[OsseMfstFullFlowAbstractTest] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR
