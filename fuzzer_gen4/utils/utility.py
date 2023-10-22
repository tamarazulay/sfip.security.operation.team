import random
import shutil
import smtplib
import socket
import sys
from .log_wrapper import *
from .data_generator import *
#from pypsexec.client import Client

class MyRandom:

    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(MyRandom, cls).__new__(cls)
            cls.instance.seed = random.randrange(sys.maxsize)
            cls.instance.rng = random.Random(cls.instance.seed)
        return cls.instance


class Argument:
    def __init__(self, arg_name, arg_type, arg_value):
        self.name = arg_name
        self.type = arg_type
        self.value_data_list = arg_value    # type, size, address, value
        self.old_value = 0
        self.is_fuzzed = False


class FlowToFuzz:
    def __init__(self, flow_name, dynamic_data="", ult_name="",
                 is_fuzz_parameters=True, fuzz_variable="", feature=""):
        self.flow_name = str(flow_name)
        self.ult_name = str(ult_name)
        self.is_fuzz_parameters = is_fuzz_parameters
        self.fuzz_variable = str(fuzz_variable)
        self.dynamic_data = str(dynamic_data)
        self.args = []
        self.feature = feature
        
    def store_args(self, args):
        for arg in args:
            add_info_message(f'[store_args] {arg.name},{arg.type}, {arg.value_data_list}')
            self.args.append(Argument(arg.name,arg.type, arg.value_data_list))

def get_ese_image_from_spi_image(image_path):
    # Parse SPI_image file to get the ese region and save this as region as ese_image.bin file
    with open(image_path, 'rb') as spi_img:
        spi_img.seek(0x48)
        cse_start = int.from_bytes(spi_img.read(2), byteorder='little')

        spi_img.seek((cse_start * 0x1000) + 0x20)
        bpdt1_offset = spi_img.read(4)
        bpdt1_size = spi_img.read(4)
        bpdt1_offset = int.from_bytes(bpdt1_offset, byteorder='little')
        bpdt1_size = int.from_bytes(bpdt1_size, byteorder='little')

        ese_bpdt_address_in_file = (cse_start * 0x1000) + bpdt1_offset
        spi_img.seek(ese_bpdt_address_in_file)
        with open('ese_image.bin', 'wb') as ese_img:
            ese_img.write(spi_img.read(bpdt1_size))

    return bpdt1_size


def send_mail_in_exception(date):
    smtpServer='smtp.intel.com'      
    fromAddr='secop@intel.com'         
    #toAddr=['tamar.azulay@intel.com' ,  'idan.levy@intel.com' , 'izhak.haddad@intel.com' , 'zecharye.galitzky@intel.com' ]
    toAddr=['tamar.azulay@intel.com', 'idan.levy@intel.com' ]
    subject = 'ESE Fuzzer found an issue!!! :)' 
    msg = f'Subject:{subject}\n\nHello! \nPlease take a look, the log exists under {date} folder.\
            \n\n Host name: {socket.gethostname()}'
    server = smtplib.SMTP(smtpServer,25)
    for to in toAddr:
        server.sendmail(fromAddr, to, msg)
    server.quit()
