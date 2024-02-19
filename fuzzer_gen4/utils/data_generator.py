from .log_wrapper import *
from .utility import MyRandom
from utils.peach_setup import *

#this file wil generate and send data to the fuzzer
class DataGenMethod(Enum): 
    """The method how new test data is being generated"""
    default=0
    bit_flipping=1
    peach=2

class DataGenerator(object):
    def __init__(self) -> None:
        rnd = MyRandom()
        self.seed = rnd.seed
        self.rng = rnd.rng

    def bit_flipping(self, data):
        try:
            add_info_message(f"[DataGenerator] Before bitflipping data length: {len(data)}")
            add_info_message(f"[DataGenerator] {data[:200]}{'...' if len(data) > 200 else ''}")
            
            l= len(data)
            
            if l < 10:
                n = 1
            else:
                n = int(l * 0.07) # 7% of the bytes to be modified
            for _ in range(0,n):
                r= self.rng.randint(0,l-1)
                value =(self.rng.randint(0,255)).to_bytes(1,'big')
                data= data[0:r] + value + data[r+1:]

            return data
        except Exception as err:
            add_exception_message(f'[DataGenerator] There has been an error in \
                                    bit_flipping function\n{err}')

    def pop_testcase(self, soc, smart_fuzzer=None):
        if not smart_fuzzer:
            smart_fuzzer = PeachSmartFuzzer()
        get_test_case_msg = smart_fuzzer.prepare_get_testcase_message()

        add_info_message("[DataGenerator] About to send get_test_case to server")
        test_case = smart_fuzzer.send_and_receive_data(soc, get_test_case_msg)

        time.sleep(1)
        add_info_message("[DataGenerator] Received test case from server")

        return test_case

   
    def get_next_test_data(self, orig_data=None, test_gen_method=DataGenMethod.default, soc=None, smart_fuzzer=None):
        """Get the next test input according to the data generation method.

        Args:
            orig_data: original test data
            test_gen_method (DataGenMethod, optional): data generation method. Defaults to DataGenMethod.default.
            soc (optional): socket to a remote Peach test data generator. Defaults to None.

        Returns:
            the next test input
        """
        
        if test_gen_method == DataGenMethod.bit_flipping: 
            return self.bit_flipping(orig_data) 
        
        if test_gen_method == DataGenMethod.peach or test_gen_method == DataGenMethod.default: 
            
            return self.pop_testcase(soc, smart_fuzzer=smart_fuzzer)
