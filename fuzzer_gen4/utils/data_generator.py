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
            add_info_message(f'[DataGenerator] before bit_flipping data is: {data} -- {type(data)}')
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

    
    def send_receive_smart_data(self, soc, smart_fuzzer=None):
        if not smart_fuzzer:
            smart_fuzzer = PeachSmartFuzzer()
        get_test_case_msg = smart_fuzzer.prepare_get_testcase_message()
       
        add_info_message("[DataGenerator] About to send get_test_case to server")
        data = self.send_received_data(soc, get_test_case_msg)
        while(data is None):
            add_error_message("[DataGenerator] Data from peach is none, retrying to get test case data")
            data = self.send_received_data(soc, get_test_case_msg)

       
        time.sleep(1)
        add_info_message("[DataGenerator] Received test case from server")
        return data[4:] # eseX is exist in 0..3 byres
    
    def send_received_data(self, soc, data):
        try:
            add_info_message('[DataGenerator] Sending to server...')
            #soc.settimeout(30)
            soc.sendall(data)
            add_info_message('[DataGenerator] Receiving from server...')
            data_to_read_size = soc.recv(4)
            data_to_read_size = int.from_bytes(data_to_read_size,"little")
            add_info_message(f'[DataGenerator] The data size to receive: {data_to_read_size}')
            time.sleep(1)
            rec_data = soc.recv(data_to_read_size)
            rec_data_size = len(rec_data)
            while rec_data_size != data_to_read_size:
                data = soc.recv(data_to_read_size)
                rec_data += data
                rec_data_size += len(data)

            add_info_message('[DataGenerator] Done receiving from server')
            add_debug_message(f'[DataGenerator] Data received: {repr(rec_data)}')
            return rec_data
        except socket.timeout as e:
            add_info_message(f"[DataGenerator] TimeoutError none returned retrying to send the message \n {e}")
            return None
    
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
            
            return self.send_receive_smart_data(soc, smart_fuzzer=smart_fuzzer)
        
        

     