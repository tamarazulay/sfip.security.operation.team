import random
import shutil
import smtplib
import socket
import sys
import os
from .log_wrapper import *
from .data_generator import *
#from pypsexec.client import Client
import time

class Random(object):
    seed = 0
    rng = 0

    def __new__(cls):
        print('ffffffffffffffffffffff')
        if not hasattr(cls, 'instance'):
            cls.instance = super(Random, cls).__new__(cls)
            cls.seed = random.randrange(sys.maxsize)
            cls.rng = random.Random(cls.seed)
        return cls.instance


class Argument:
    def __init__(self,name, type, value):
        self.name = name    #str
        self.type = type    #str
        self.value_data_list = value    #list   type,size,address,value
        self.old_value = 0
        self.is_fuzzed = False


class FlowToFuzz:
    def __init__(self,flow_name, dynamic_data ="", ult_name = "", is_fuzz_parameters = True, fuzz_varriable = "", feature = ""):
        self.flow_name = str(flow_name)
        self.ult_name = str(ult_name)
        self.is_fuzz_parameters = is_fuzz_parameters
        print(f'****%%#### {self.is_fuzz_parameters}')
        self.fuzz_varriable = str(fuzz_varriable)
        self.dynamic_data = str(dynamic_data)
        self.args = []
        self.feature = feature
        
    def storeArgs(self, args):
        for arg in args:
            add_info_message(f'store args: {arg.name},{arg.type}, {arg.value_data_list}')
            self.args.append(Argument(arg.name,arg.type, arg.value_data_list))


def corrupt_manifest(bin_file, offset , data_size):
        with open(bin_file, 'rb+') as f_img:
            f_img.seek(offset)
            metadata = f_img.read(data_size)
            #add_info_message('**********************************************')
            #add_info_message(metadata)
            new_coruupted_data = Data_generator.bit_flipping(metadata)
            #add_info_message('**********************************************')
            #add_info_message(new_coruupted_data)

            f = open("corrupted.bin", "wb+")
            shutil.copy(bin_file, "corrupted.bin")
            f.seek(offset)
            f.write(new_coruupted_data)
            f.close()


#  Parse SPI_image file to get the ese region
#  and save this as region as ese_image.bin file
#
def get_ese_image_from_spi_image(image_path):
    print (image_path)
    with open(image_path, 'rb') as spi_img:
        spi_img.seek(0x48)
        cse_start = spi_img.read(2)
        cse_start = int.from_bytes(cse_start, byteorder='little')
        print(f'cse start {cse_start}')
        spi_img.seek((cse_start * 0x1000) + 0x20)
        bpdt1_offset = spi_img.read(4)
        bpdt1_size = spi_img.read(4)
        bpdt1_offset = int.from_bytes(bpdt1_offset, byteorder='little')
        bpdt1_size = int.from_bytes(bpdt1_size, byteorder='little')
        print(f'bpdt1_offset start {bpdt1_offset}')
        print(f'bpdt1_size start {bpdt1_size}')
        ese_bpdt_address_in_file = (cse_start * 0x1000) + bpdt1_offset
        spi_img.seek(ese_bpdt_address_in_file)
        with open('ese_image.bin', 'wb') as ese_img:
            ese_img.write(spi_img.read(bpdt1_size))

        return bpdt1_size


def send_mail_in_exception(self, date):
    smtpServer='smtp.intel.com'      
    fromAddr='secop@intel.com'         
    #toAddr=['tamar.azulay@intel.com' ,  'idan.levy@intel.com' , 'izhak.haddad@intel.com' , 'zecharye.galitzky@intel.com' ]
    toAddr=['tamar.azulay@intel.com', 'idan.levy@intel.com' ]
    subject = 'ESE Fuzzer found an issue!!! :)' 
    msg = f'Subject:{subject}\n\nHello! \nPlease take a look, the log exists under {date} folder.\n\n Host name: {socket.gethostname()}' 
    server = smtplib.SMTP(smtpServer,25)
    for to in toAddr:
        server.sendmail(fromAddr, to, msg)
    server.quit()
