from .corrupt_data_files import *

class DebugUnlockTest(CorruptDataFiles):
    def __init__(self, data) -> None:
        super().__init__(data)
        data_files_folder = root_dir_path / 'products' / 'simics' / 'data_files'
        
        self.valid_file_name = data_files_folder / 'file_3_oem_token.bin'
        self.corrupted_file_name = data_files_folder / 'file_3.bin'

        self.crack_bin = [self.valid_file_name]

    def execute_commands(self):
        self.black_box_utils.trigger_secure_debug_get_token_data()
