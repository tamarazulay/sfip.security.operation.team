"""
Abstract class for all OSSE tests.
"""

from ..test_abc import AbstractTestClass, Path, shutil, time,\
                        add_info_message, add_exception_message, TestStatus,\
                        extract_data_from_bin_file, root_dir_path
from utils.parse_spi_image_map import get_all_osse_info

class OsseTest(AbstractTestClass):
    """
    Abstract class for all OSSE tests.
    """
    def __init__(self, data) -> None:
        super().__init__(data)

        self.expected_print = ["Unrecoverable Error path was taken"]
        self.ese_log_path = self.monitor.ese_log
        self.build_folder_path = root_dir_path / 'core' / 'build'
        self.spi_image_path = self.build_folder_path / "SPI_image.bin"
        self.spi_image_backup_path = self.build_folder_path / "SPI_image_backup.bin"
        self.extracted_osse = None

        # The next field is the only change between all OSSE tests.
        # Every test will fill this field with its own data.
        self.data_for_all_tests = get_all_osse_info(self.build_folder_path)
        self.data_to_corrupt = self.data_for_all_tests[self.data_from_test.feature]
        self.max_data_size = self.data_to_corrupt.get("max_length")
        print(f'data:\n {self.data_to_corrupt}')
        print(f'max_data_size:\n {(self.max_data_size)}')

    def pre_test(self):
        """
        Pre Test work
        Extracts the OSSE data from the SPI image and saves it to a file.
        """
        self.extracted_osse = extract_data_from_bin_file(bin_file=self.spi_image_path,
                                              dict_from_map=self.data_to_corrupt)

        with open('extracted_osse.bin', 'wb+') as file:
            file.write(self.extracted_osse)

        shutil.copy(self.spi_image_path, self.spi_image_backup_path)

        return super().pre_test()

    def post_test(self):
        """
        Post Test work
        """
        last_test_case = self.build_folder_path / 'spi_image_corrupted_last_test_case.bin'
        shutil.copy(self.spi_image_path, last_test_case)
        shutil.copy(self.spi_image_backup_path, self.spi_image_path)

        return super().post_test()

    def execute_test(self):
        """
        Execute the test
        """
        add_info_message('[OsseTest] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            status = self.black_box_utils.corrupt_data_fullflow(bin_file=self.spi_image_path,
                                                                dict_from_map=self.data_to_corrupt)

            if status == -1:
                return TestStatus.TEST_PASSED

            time.sleep(2)

            self.simics_handler.open_simics(is_asan=self.data_from_test.host_data.is_asan)
            time.sleep(30)
            self.simics_handler.continue_simics(wait_for_idle=True)
            time.sleep(5)

            self.feedback_interface.before_test()

            if self.is_coverage_cpp_device:
                self.coverage_handler.coverage_start()

            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[OsseTest] Exiting execute test')
                return TestStatus.TEST_FAILED

            status = self.feedback_interface.after_test(self.soc, self.smart_fuzzer_setup)
            self.feedback_interface.clear_bitmap()

            if self.is_coverage_cpp_device:
                self.coverage_handler.get_coverage()
                self.coverage_handler.load_script = False

            docker_alive = self.simics_handler.verify_docker_alive()
            while docker_alive:
                add_info_message('************trying to quit simics!***********')
                self.simics_handler.quit_simics()
                docker_alive = self.simics_handler.verify_docker_alive()

            shutil.copy(self.spi_image_backup_path, self.spi_image_path)

            time.sleep(3)
            return status

        except OSError as err:
            raise err

        except Exception as err:
            add_exception_message(f"[OsseTest] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR
