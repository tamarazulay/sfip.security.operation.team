from .corrupt_data_files import *

class OemKmTest(CorruptDataFiles):
    def __init__(self, data) -> None:
        super().__init__(data)
        data_files_folder = root_dir_path / 'products' / 'simics' / 'data_files'

        self.valid_file_name = data_files_folder / 'file_2_valid_oem_km.bin'
        self.corrupted_file_name = data_files_folder / 'file_2.bin'

        self.crack_bin = [self.valid_file_name]

    def execute_commands(self):
        pass
