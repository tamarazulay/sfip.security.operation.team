from ..test_abc import *
from .corrupt_data_files import *

class UepTest(CorruptDataFiles):
    def __init__(self, data) -> None:
        super().__init__(data)
        fuzzer_dir = Path(__file__).parents[4]  # Get base folder path ("ese1" for example)
        data_files_folder = fuzzer_dir / 'products' / 'simics' / 'data_files'
        
        self.valid_file_name = data_files_folder / 'file_0_original.bin'
        self.corrupted_file_name = data_files_folder / 'file_0.bin'


    def execute_commands(self):
        pass
