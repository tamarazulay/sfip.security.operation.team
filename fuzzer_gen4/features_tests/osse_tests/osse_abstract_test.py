from ..test_abc import *
from utils.parse_spi_image_map import get_all_osse_info

class OsseMfstFullFlowAbstractTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.expected_print =["Unrecoverable Error path was taken"]
        self.ese_log_path = self.monitor.ese_log
        self.spi_image_path = "../build/SPI_image.bin"
        self.spi_image_backup_path = "../build/SPI_image_backup.bin"
        
        # The next field is the only change between all OSSE tests. Every test will fill this field with its own data.
        self.data_for_all_tests = get_all_osse_info('../build')
        self.data_to_corrupt = self.data_for_all_tests[self.data_from_test.feature]
        self.max_data_size = self.data_to_corrupt.get("max_length")
        print(f'data:\n {self.data_to_corrupt}')
        print(f'max_data_size:\n {(self.max_data_size)}')
        
    def pre_test(self):
        self.extracted_osse = extract_data_from_bin_file(bin_file=self.spi_image_path,
                                              dict_from_map=self.data_to_corrupt)
        
        with open('extracted_osse.bin', 'wb+') as f:
            f.write(self.extracted_osse)

        shutil.copy(self.spi_image_path, self.spi_image_backup_path)

        return super().pre_test()
    
    def post_test(self):
        shutil.copy(self.spi_image_path, '../build/spi_image_corrupted_last_test_case.bin')
        shutil.copy(self.spi_image_backup_path, self.spi_image_path)
        
        return super().post_test()
    
    def execute_test(self):
        add_info_message('[OsseMfstFullFlowAbstractTest] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            status = self.black_box_utils.corrupt_data_fullflow(bin_file=self.spi_image_path,
                                                                dict_from_map=self.data_to_corrupt)

            if status == -1:
                return TestStatus.TEST_PASSED

            time.sleep(2)

            self.simics_handler.open_simics()
            time.sleep(30)
            self.simics_handler.continue_simics()
            time.sleep(5)
            
            self.feedback_interface.before_test()
            
            found_halt = self.monitor.wait_for_log(self.expected_print[0], timeout=240)
            
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[OsseMfstFullFlowAbstractTest] Exiting execute test')
                return TestStatus.TEST_FAILED

            if not found_halt:
                self.save_buffer()
                add_info_message('[OsseMfstFullFlowAbstractTest] Simics has booted with the fuzzed testcase. Saved it for later review')

            status = self.feedback_interface.after_test(self.soc, self.smart_fuzzer_setup)
            self.feedback_interface.clear_bitmap()

            data = self.simics_handler.verify_docker_alive_return_container_id()
            while data != "":
                add_info_message(f'************trying to quit simics!***********')
                self.simics_handler.quit_simics()
                data = self.simics_handler.verify_docker_alive_return_container_id()

            shutil.copy(self.spi_image_backup_path, self.spi_image_path)

            time.sleep(3)
            return status

        except Exception as err:
            add_exception_message(f"[OsseMfstFullFlowAbstractTest] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

    def save_buffer(self):
        try:
            dst_folder = Path('/mnt/c/boot_buffers')
            buffer_src = Path('last_test_case.bin')
            
            # Read the contents of the file and compute the SHA-256 hash
            with open(buffer_src, 'rb') as f:
                file_contents = f.read()
                file_hash = hashlib.sha256(file_contents).hexdigest()

            # Use hash for unique naming
            new_file_name = f"{file_hash}{buffer_src.suffix}"
            
            dst_folder.mkdir(parents=True, exist_ok=True)
            dst_file = dst_folder / new_file_name
            shutil.copy2(buffer_src, dst_file)
            
        except Exception as e:
            add_info_message(f'[save_buffer] Something got wrong while saving buffer.\n{e}')
