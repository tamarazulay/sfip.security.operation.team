import socket
from .log_wrapper import *
#from .data_generator import *
from pypsexec.client import Client
import time
from enum import Enum
from struct import *
from .config_parser import strategy

class SmartFuzzerMsgStatus(Enum):
    START_MSG = 0
    END_MSG = 1

class SmartFuzzerCommand(Enum):
    SEND_XML = 0
    SEND_BIN = 1
    GET_TEST_CASE = 2
    SET_STRATEGY = 3

class PeachSmartFuzzer:
    
    xml_sent = False
    bin_sent = False
    xml_path = None
    bin_path = None
    
    def __init__(self) -> None:
        print("PeachSmartFuzzer")


    
    def send_smart_fuzzer_xml_file(self, xml_file_path):
        idan_xml = open(f"{xml_file_path}", "r")
        
        file_contents = idan_xml.read()
        print(f'---{len(file_contents)}---')
        my_str_as_bytes = str.encode(file_contents, encoding="utf-8")
        xml_length = len(my_str_as_bytes)
        #print(xml_length)
        x = pack(f"<ii{xml_length}s", int(SmartFuzzerCommand.SEND_XML.value), xml_length+8, my_str_as_bytes)
        #print(x)
        idan_xml.close()
        return x

    def send_smart_fuzzer_crack_bin_file(self, bin_path):
        
        crack_bin_file = open(f"{bin_path}", "rb")
        file_contents = crack_bin_file.read()
        #print(f'the file content is :{file_contents}\n\n\n\n******************************')
        bin_length = len(file_contents)  
        print(bin_length)
        x = pack(f"<ii{bin_length}s", int(SmartFuzzerCommand.SEND_BIN.value), bin_length+8, file_contents)
        crack_bin_file.close()
        return x

    def send_smart_fuzzer_get_test_case(self):
        nothing =""
        print("xoxoxoxoxo")
        x = pack("<ii", int(SmartFuzzerCommand.GET_TEST_CASE.value),int(8))
        return x
    
    def send_init_smart_fuzzer(self, xml_data, s):
        print('now send xml-------------------------------')
        s.sendall(xml_data)
        data = s.recv(1024)
        print('received after sending data', repr(data))
        

    def send_init_smart_fuzzer_crack(self, crack, s):
       
        print('now send bin-------------------------------')
        s.sendall(crack)
        data = s.recv(1024)
        print('received after sending crack', repr(data))
    
    def send_smart_fuzzer_strategy(self, strategy_parm, s): 
        print('=== in send_smart_fuzzer_strategy ===')
        print('strategy is', strategy_parm)
        if strategy_parm is None or strategy_parm not in [s.name for s in strategy]:
            print('invalid strategy')
            return
        strategyBytes = strategy[strategy_parm].value.to_bytes(4, "little")
        x = pack("<ii4s", int(SmartFuzzerCommand.SET_STRATEGY.value),int(12), strategyBytes)
        s.sendall(x)
        data = s.recv(1024)
        print('received after sending strategy', repr(data))

    def run_exe(self, c, ip, data_model , seed = None, iteration_number =None ):
        print('in run_exe')
        #C:\Users\sys_secop\Desktop\peach_sln_with_xml\isdc-sc.tfs-leftovers.fuzz.engine\EseFuzzer\bin\Debug
        # stdout, stderr, rc = c.run_executable("C://Users//sys_secop//Desktop//peach_sln_with_xml//isdc-sc.tfs-leftovers.fuzz.engine//EseFuzzer//bin//Debug//EseFuzzer.exe",
        #                                    asynchronous = True,
        #                                    working_dir = "C://Users//sys_secop//Desktop//peach_sln_with_xml//isdc-sc.tfs-leftovers.fuzz.engine//EseFuzzer//bin//Debug",
        #                                    arguments=f"{data_model} {ip}")                                     
        #  
        args = f"{data_model} {ip} "
        if seed is not None and iteration_number is not None: 
            args += f"{seed} {iteration_number}"
        stdout, stderr, rc = c.run_executable("C://Peach_ESE_fuzzer//EseFuzzer.exe",
                                           asynchronous = True,
                                           working_dir = "C://Peach_ESE_fuzzer",
                                           arguments = args)                                     
        
        return stdout,stderr,rc

    def connect_and_run_service(self, ip, username, password, data_model, seed=None, iter=None):
        try:
            print('in connect_and_run_service')

            print(f'{ip}, {username},{password}')
            cli = Client(ip, username, password)
            cli.connect()
            cli.create_service()
            # after creating the service, you can run multiple exe's without
            # reconnecting
            stdout, stderr, rc = self.run_exe(cli, ip, data_model, seed, iter)
            print(stderr)
            return cli#,stdout,stderr,rc
        except Exception as e:
            print(f'Exception in connect and run service function:\n{e}')
            cli.cleanup()



    def connect_to_server(self, ip, port):
        try:
            time.sleep(3)
            soc = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            soc.connect((ip, port))

        except Exception as e:
            print(f'Exception in connect to server function:\n{e}')
        return soc
       

    def clean_process(self, cli, rc):
        stderr, stdout, rc2= cli.run_executable("taskkill", asynchronous = False, arguments=f"/f /pid {rc}")
        cli.remove_service()