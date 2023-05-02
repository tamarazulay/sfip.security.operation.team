from .log_wrapper import *
from .utility import Random
import sys
from utils.peach_setup import *

#this file wil generate and send data to the fuzzer
class DataGenMethod(Enum): 
    """the method how new test data is being generated"""
    default=0
    bit_flipping=1
    peach=2

class Data_generator(object):
    def __init__(self) -> None:
        rnd = Random()
        self.seed = rnd.seed
        self.rng = rnd.rng
        print(f'the seed is ',rnd.seed)

    def bit_flipping(self, data):
        try:
            add_info_message(f'before: bit_flipping data is : {data} -- {type(data)}')
            l= len(data)
            n= int(l*7/100) # 7% of the bytes to be modified
            add_info_message(f' n changes - {n}')
            if(l<10): n=1
            for i in range(0,n): #
                r= self.rng.randint(0,l-1)
                value =(self.rng.randint(0,255)).to_bytes(1,'big')
                add_info_message(f' the location is {r}, {value}')
                data= data[0:r] + value + data[r+1:]
                
            return data
        except Exception as err:
            add_exception_message(f'Exception!!! -  bit fliping failed {err}')

    def send_receive_smart_data(self,soc, size =1024,lines=1):
        smart_fuzzer_setup = PeachSmartFuzzer()    
        get_test_case_data = smart_fuzzer_setup.send_smart_fuzzer_get_test_case()
        print(get_test_case_data)
        print("***going to send the get test case data! :)")
        i =0
        data = self.send_received_data(soc, get_test_case_data)
        time.sleep(1)
        add_info_message("Complete to send get test to peach env")
        return data
    def send_received_data(self, soc, data):
        soc.sendall(data)
        rec_data2 = soc.recv(4)
        print(f'THe data from c# is{rec_data2}\n the size is {int.from_bytes(rec_data2,"little")}')
        data_to_read = int.from_bytes(rec_data2,"little")
        time.sleep(1)
        rec_data = soc.recv(data_to_read)
        while(len(rec_data)!=data_to_read):
            data =  soc.recv(data_to_read)
            rec_data = rec_data + data
            print(f'the new size is {len(rec_data)}')

        print('received', repr(rec_data))
        return rec_data
    
    
    def get_next_test_data(self, orig_data, test_gen_method=DataGenMethod.default, soc=None):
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
            # TODO: PEACH CONNECTION
            return self.send_receive_smart_data(soc)
        
        pass 
        

     