import sys
import os
import inspect
from pathlib import Path
import pathlib
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from ..test_abc import *
from .corrupt_data_files import *

class DebugUnlockTest(CorruptDataFiles):

    def __init__(self, data) -> None:
        super().__init__(data)
        fuzzer_dir =  os.path.join(curr_dir, "..", "..", "fuzzer_gen4")
        self.valid_file_name = os.path.join(fuzzer_dir, "..", "..", "products", "simics", "data_files", "file_3_oem_token.bin")
        self.corrupted_file_name = os.path.join(fuzzer_dir, "..", "..", "products", "simics", "data_files", "file_3.bin")

    def execute_commands(self):
        self.black_box_utils.trigger_secure_debug_get_token_data()
