"""
This module provides a DataGenerator class that generates new test data based on the given method.
"""

import sys
from time import sleep
from pathlib import Path


from utils.utility import MyRandom
from utils.peach_setup import PeachSmartFuzzer
from utils.config_parser import fuzzer_type
from .log_wrapper import add_info_message, add_exception_message


class DataGenerator:
    """Generates new test data based on the given method."""
    def __init__(self, soc=None, test_gen_method=fuzzer_type.local_bit_flipping,
                 peach_obj: PeachSmartFuzzer=None) -> None:
        rnd = MyRandom()
        self.seed = rnd.seed
        self.rng = rnd.rng
        self.soc = soc
        self.test_gen_method = test_gen_method
        self.peach_obj = peach_obj

    def bit_flipping(self, data, verbose=True):
        """Bit flipping data generation method."""
        try:
            if verbose:
                add_info_message(f"[DataGenerator] Before bitflipping data length: {len(data)}")
                add_info_message(f"[DataGenerator] {data[:200]}{'...' if len(data) > 200 else ''}")

            length = len(data)

            if length < 10:
                num_bytes_to_modify = 1
            else:
                num_bytes_to_modify = int(length * 0.07) # 7% of the bytes to be modified

            for _ in range(0, num_bytes_to_modify):
                random_index = self.rng.randint(0, length-1)
                value = (self.rng.randint(0, 255)).to_bytes(1, 'big')
                data = data[0:random_index] + value + data[random_index+1:]

            return data

        except Exception as err:
            add_exception_message(f'[DataGenerator] There has been an error in \
                                    bit_flipping function\n{err}')
            return None

    def peach_pop_testcase(self):
        """Get the next test case from the Peach server."""
        if not self.peach_obj:
            add_exception_message("[DataGenerator] There is no peach object. Exiting fuzzer")
            sys.exit(1)

        get_test_case_msg = self.peach_obj.prepare_get_testcase_message()

        add_info_message("[DataGenerator] Going to send get_test_case to server")
        test_case = self.peach_obj.send_and_receive_data(self.soc, get_test_case_msg)

        sleep(1)
        add_info_message("[DataGenerator] Received test case from server")

        return test_case

    def get_next_test_data(self, orig_data=None, verbose=True):
        """Get the next test data based on the method."""
        test_case = None

        if self.test_gen_method == fuzzer_type.local_bit_flipping:
            if orig_data is None:
                add_exception_message("[DataGenerator] No original data to modify. Exiting fuzzer")
                sys.exit(1)

            test_case = self.bit_flipping(orig_data, verbose)

        else:
            # use peach to get test case
            if self.soc is None:
                add_exception_message("[DataGenerator] No soc. Exiting fuzzer")
                sys.exit(1)

            test_case = self.peach_pop_testcase()

        if test_case == "":
            add_exception_message('[DataGenerator] test_case is None. Exiting fuzzer')
            sys.exit(1)

        if test_case is not None:
            save_testcase(test_case)

        return test_case

def save_testcase(data):
    """
    Save the testcase to a file
    """
    # Ensure the "testcases" directory exists
    testcases_dir = Path('testcases')
    testcases_dir.mkdir(exist_ok=True)

    # Count the number of existing testcase files
    existing_testcases = list(testcases_dir.glob('testcase_*.bin'))
    testcase_number = len(existing_testcases)

    # Save the new testcase to a file
    testcase_filename = f'testcase_{testcase_number}.bin'
    testcase_path = testcases_dir / testcase_filename
    with testcase_path.open('wb') as testcase_file:
        testcase_file.write(data)

    # Log the saving action
    add_info_message(f"[DataGenerator] Saved testcase to {testcase_path}")
