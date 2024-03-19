from ..test_abc import *
from .corrupt_data_files import *

class OemKmTest(CorruptDataFiles):

    def __init__(self, data) -> None:
        super().__init__(data)
        self.valid_file_name = "../../products/simics/data_files/file_2_valid_oem_km.bin"
        self.corrupted_file_name = "../../products/simics/data_files/file_2.bin"
        