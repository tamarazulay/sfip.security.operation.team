from .log_wrapper import *
from utils.utility import MyRandom
from utils.peach_setup import *
from utils.config_parser import fuzzer_type

class DataGenMethod(Enum): 
    """The method how new test data is being generated"""
    default=0
    bit_flipping=1
    peach=2

class DataGenerator(object):
    def __init__(self, soc=None, test_gen_method=fuzzer_type.local_bit_flipping, peach_obj: PeachSmartFuzzer=None) -> None:
        rnd = MyRandom()
        self.seed = rnd.seed
        self.rng = rnd.rng
        self.soc = soc
        self.test_gen_method = test_gen_method
        self.peach_obj = peach_obj

    def bit_flipping(self, data):
        try:
            add_info_message(f"[DataGenerator] Before bitflipping data length: {len(data)}")
            add_info_message(f"[DataGenerator] {data[:200]}{'...' if len(data) > 200 else ''}")

            l = len(data)

            if l < 10:
                n = 1
            else:
                n = int(l * 0.07) # 7% of the bytes to be modified

            for _ in range(0, n):
                r = self.rng.randint(0, l-1)
                value = (self.rng.randint(0, 255)).to_bytes(1, 'big')
                data = data[0:r] + value + data[r+1:]

            return data

        except Exception as err:
            add_exception_message(f'[DataGenerator] There has been an error in \
                                    bit_flipping function\n{err}')

    def peach_pop_testcase(self):
        if not self.peach_obj:
            add_exception_message(f"[DataGenerator] There is no peach object. Exiting fuzzer")
            exit(1)

        get_test_case_msg = self.peach_obj.prepare_get_testcase_message()

        add_info_message("[DataGenerator] Going to send get_test_case to server")
        test_case = self.peach_obj.send_and_receive_data(self.soc, get_test_case_msg)

        time.sleep(1)
        add_info_message("[DataGenerator] Received test case from server")

        return test_case

    def get_next_test_data(self, orig_data=None):
        """Get the next test input according to the data generation method.

        Args:
            orig_data: original test data
            test_gen_method (DataGenMethod, optional): data generation method. Defaults to DataGenMethod.default.
            soc (optional): socket to a remote Peach test data generator. Defaults to None.

        Returns:
            the next test input
        """
        test_case = None
        
        if self.test_gen_method == fuzzer_type.local_bit_flipping:
            if orig_data == None:
                add_exception_message(f"[DataGenerator] Can't use local bit flipping without original data to modify. Exiting fuzzer")
                exit(1)

            test_case = self.bit_flipping(orig_data)

        else:
            # use peach to get test case
            if self.soc is None:
                add_exception_message(f"[DataGenerator] Can't use peach without soc. Exiting fuzzer")
                exit(1)

            test_case = self.peach_pop_testcase()

        if test_case == None:
            add_exception_message(f'[DataGenerator] test_case is None. Exiting fuzzer')
            exit(1)

        return test_case
