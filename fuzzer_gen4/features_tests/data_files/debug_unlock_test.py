from .corrupt_data_files import *

class DebugUnlockTest(CorruptDataFiles):
    def __init__(self, data) -> None:
        super().__init__(data)
        fuzzer_dir = Path(__file__).parents[4]  # Get base folder path ("ese1" for example)
        data_files_folder = fuzzer_dir / 'products' / 'simics' / 'data_files'
        
        self.valid_file_name = data_files_folder / 'file_3_oem_token.bin'
        self.corrupted_file_name = data_files_folder / 'file_3.bin'

        self.crack_bin = [self.valid_file_name]

    def execute_commands(self):
        self.black_box_utils.trigger_secure_debug_get_token_data()
