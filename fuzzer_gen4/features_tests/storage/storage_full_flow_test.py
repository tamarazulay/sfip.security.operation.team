from ..test_abc import *
from utils.utility import _manuf_cfg_header_t_no_data, _manuf_cfg_header_t_with_data


class StorageFullFlowTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.spi_image_path  = root_dir_path / 'core' / 'build' / 'SPI_image.bin'
        self.spi_image_corrupted_path = root_dir_path / 'core' / 'build' / 'SPI_image_corrupted.bin'
        self.decompose_folder_location = root_dir_path / 'core' / 'build' / 'SPI_image'
        self.sphy_file_location = find_file_in_dir(self.decompose_folder_location,
                                                   'sphy_cfg', 'bin')
        if not self.sphy_file_location:
            raise FileNotFoundError("[StorageFullFlowTest] sphy file is not exist")
        self.ese_log_path = self.monitor.ese_log
        self.data = data
        self.sphy_offset = None
        self.sphy_size = None
        self.sphy_content = None

    def pre_test(self):
        add_info_message("[Pre Test][Storage]")
        if not self.spi_image_path.exists() or not self.sphy_file_location.exists():
            add_error_message("[Pre Test][Storage] SPI image or sphy are not exist\nExiting test")
            exit(1)

        shutil.copy(self.spi_image_path, self.spi_image_corrupted_path)

        self.sphy_offset, self.sphy_size = self.get_offset_and_size_of_targeted_data_in_spi_image(self.sphy_file_location)
        with open(self.spi_image_corrupted_path, 'rb+') as file:
            file.seek(self.sphy_offset)
            self.sphy_content = file.read(self.sphy_size)

        extracted_sphy_from_spi_file = fuzzer_dir_path / 'extracted_sphy.bin'

        with open(extracted_sphy_from_spi_file, 'wb') as file:
            file.write(self.sphy_content)

        self.crack_bin = [extracted_sphy_from_spi_file]

        return super().pre_test()

    def corrupt_storage_in_spi_image(self):
        if not self.sphy_file_location.exists():
            raise FileNotFoundError(f"[storage_full_flow_test] file {self.sphy_file_location} is not exist")

        target_sequence =  b'\xFF' * 16
        fitc_offset = len(target_sequence) + self.search_target_bytes_in_spi_image(target_sequence,
                                                                                    direction_forward=False,
                                                                                    end_index=self.sphy_offset)

        with open(self.spi_image_corrupted_path, 'rb+') as file:
            new_sphy_content = self.data_generator.get_next_test_data(orig_data=self.sphy_content)
            file.seek(self.sphy_offset)
            file.write(new_sphy_content)

            # Move the file pointer to the fitc table offset
            # and get the data of the fitc table
            file.seek(fitc_offset)
            fitc_content = file.read()
            fitc_struct = _manuf_cfg_header_t_no_data().bytes_to_struct(fitc_content)
            fitc_data_struct = _manuf_cfg_header_t_with_data(size=fitc_struct.size,
                                                             data_offset=sizeof(_manuf_cfg_header_t_no_data)
                                                             ).bytes_to_struct(fitc_content)

            # Calculate and update CRC field
            crc32_on_data = crc32_for_bytes_list(fitc_data_struct.data)

            data_crc_offset_in_struct = getattr(_manuf_cfg_header_t_no_data, "data_crc").offset
            data_crc_offset_from_fitc = fitc_offset + int(data_crc_offset_in_struct)
            file.seek(data_crc_offset_from_fitc)

            crc_bytes = struct.pack('<I', crc32_on_data)
            file.write(crc_bytes)

    def get_offset_and_size_of_targeted_data_in_spi_image(self, file):
        with open(file, 'rb') as f:
            # Read all bytes from the file into a variable
            target_bytes = f.read()
            size = len(target_bytes) - 1
            offset = self.search_target_bytes_in_spi_image(target_bytes)
        return offset, size

    def search_target_bytes_in_spi_image(self, target_bytes, direction_forward=True,
                                         end_index=-1):
        add_info_message(f'[storage_full_flow_test] searching the target bytes {target_bytes[0:4]}...')
        with open(self.spi_image_corrupted_path, 'rb') as spi_image_file:
            buffer = spi_image_file.read()
        if buffer:
            if direction_forward:
            # Search for the target bytes in the current buffer
                index = buffer.find(target_bytes)
            elif not direction_forward:
                index = buffer.rfind(target_bytes, 0, end_index)
            if index != -1:
                # Match found, calculate the absolute offset
                return index

        raise IndexError(f"[storage_full_flow_test] couldnt find the targeted data\nexit the test")

    def execute_test(self):
        add_info_message('[storage_full_flow_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            self.corrupt_storage_in_spi_image()
            time.sleep(2)

            self.simics_handler.open_simics(spi_image_corrupted=True, is_asan=self.data_from_test.host_data.is_asan)
            time.sleep(60)
            self.simics_handler.continue_simics(wait_for_idle=True)
            time.sleep(120)

            self.feedback_interface.before_test()
            if self.is_coverage_cpp_device:
                self.coverage_handler.coverage_start()
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[storage_full_flow_test] Exiting execute test')
                return TestStatus.TEST_FAILED

            status = self.feedback_interface.after_test(self.soc, self.smart_fuzzer_setup)
            self.feedback_interface.clear_bitmap()
            if self.is_coverage_cpp_device:
                self.coverage_handler.get_coverage()
                self.coverage_handler.load_script = False
            self.simics_handler.quit_simics()

            return status

        except Exception as err:
            add_exception_message(f'[storage_full_flow_test] Exception in execute_test\n{err}')
            return TestStatus.TEST_ERROR
