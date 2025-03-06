from ..test_abc import *
from .corrupt_data_files import *

class UepTest(CorruptDataFiles):
    def __init__(self, data) -> None:
        super().__init__(data)
        data_files_folder = root_dir_path / 'products' / 'simics' / 'data_files'
        
        self.valid_file_name = data_files_folder / 'file_0_original.bin'
        self.corrupted_file_name = data_files_folder / 'file_0.bin'


    def execute_commands(self):
        pass
