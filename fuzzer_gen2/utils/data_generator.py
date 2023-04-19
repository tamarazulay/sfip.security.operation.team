from .log_wrapper import *
from .utility import Random
import random
import sys
#this file wil generate and send data to the fuzzer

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
        

        