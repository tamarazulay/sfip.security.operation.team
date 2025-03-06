from ..test_abc import *


class ManifestFwuTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.data = data
        self.ese_log_path = self.monitor.ese_log
        self.ese_bin_path =       fuzzer_dir_path / "ese_image.bin"
        self.corrupted_bin_file = fuzzer_dir_path / "corrupted.bin"
        self.original_data = None
        self.offset = 0
        self.length = 0
        self.dict_offset = {}

    def pre_test(self):
        #TODO: Dynimically get the ese_image from BBox
        ese_size = self.get_ese_image()
        self.max_data_size = ese_size
        super().pre_test()
        self.dict_offset = split_features_into_bin_files()
        self.offset = self.dict_offset["MANIFEST_DM"].get('offset')
        self.length = self.dict_offset["MANIFEST_DM"].get('length')
        self.original_data = self.get_original_data(bin_file=self.ese_bin_path)

    def execute_test(self):
        add_info_message('[manifest_fwu_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            docker_alive = self.simics_handler.verify_docker_alive()
            if not docker_alive:
                return TestStatus.TEST_ERROR

            self.corrupt_manifest_and_get_test_case()

            # check if corrupted file is bigger than original
            if self.corrupted_bin_file.stat().st_size > self.ese_bin_path.stat().st_size:
                add_info_message(f"[manifest_fwu_test] Corrupted file is bigger than original, skipping test")
                return TestStatus.TEST_PASSED

            self.black_box_utils.trigger_corrupted_fw_update_flow(ese_size=0, delay=4,
                                                                  ese_bin_path=self.ese_bin_path)

            # Check after test
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[manifest_fwu_test] Exiting execute test')
                return TestStatus.TEST_FAILED

            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[manifest_fwu_test] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

    def corrupt_manifest_and_get_test_case(self):
        corrupted_data = self.data_generator.get_next_test_data(orig_data=self.original_data)
        self.write_corrupt_data_to_spi(bin_file=self.ese_bin_path,
                                        new_corrupted_data=corrupted_data)

    def get_original_data(self, bin_file):
        with open(bin_file, 'rb+') as f_img:
            f_img.seek(self.offset)
            metadata = f_img.read(self.length)
            return metadata

    def write_corrupt_data_to_spi(self, bin_file, new_corrupted_data):
        shutil.copy(bin_file, self.corrupted_bin_file)
        if self.data.host_data.is_peach and \
            not self.data.host_data.peach_configuration["is_semi_smart"]:
            offset = 0
        else:
            offset = self.offset

        add_info_message(f"Manifest offset = {offset} \n self.data.host_data.is_peach = {self.data.host_data.is_peach}")
        with open(self.corrupted_bin_file, "rb+") as f:
            f.seek(offset)
            f.write(new_corrupted_data)

    def get_ese_image(self):
        #  Parse SPI_image file to get the ese region
        #  and save this as region as ese_image.bin file
        image_path = root_dir_path / "core" / "build_no_instru" / "SPI_image.bin"
        if not image_path.exists():
            image_path = root_dir_path / "core" / "build" / "SPI_image.bin"

        with open(image_path, 'rb') as spi_img:
            spi_img.seek(0x48)
            cse_start = spi_img.read(2)
            cse_start = int.from_bytes(cse_start, byteorder='little')

            spi_img.seek((cse_start * 0x1000) + 0x20)

            bpdt1_offset = spi_img.read(4)
            bpdt1_size = spi_img.read(4)
            bpdt1_offset = int.from_bytes(bpdt1_offset, byteorder='little')
            bpdt1_size = int.from_bytes(bpdt1_size, byteorder='little')

            ese_bpdt_address_in_file = (cse_start * 0x1000) + bpdt1_offset

            spi_img.seek(ese_bpdt_address_in_file)
            with open(self.ese_bin_path, 'wb') as ese_img:
                ese_img.write(spi_img.read(bpdt1_size))
        return self.ese_bin_path.stat().st_size
