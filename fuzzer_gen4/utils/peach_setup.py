import socket
import select
import errno
import time
from pathlib import Path
#from .data_generator import *
from pypsexec.client import Client
from enum import Enum
from struct import *
from .config_parser import strategy
from .log_wrapper import *

class SmartFuzzerMsgStatus(Enum):
    START_MSG = 0
    END_MSG = 1

class SmartFuzzerCommand(Enum):
    SEND_XML = 0
    SEND_BIN = 1
    GET_TEST_CASE = 2
    SET_STRATEGY = 3
    SET_FEEDBACK = 4
    GENERATE_MODEL = 5
    
class FuzzerStatus(Enum):
    SUCCESS = 0
    FAILED = 1
    

class CommandDataStruct:
    def __init__(self, data):
        self.data = data

    @classmethod
    def from_byte_array(cls, byte_array):
        return cls(byte_array)

class CommandDataHeader:
    def __init__(self, command_id, status, data_size):
        self.command_id = command_id
        self.status = status
        self.data_size = data_size

    @classmethod
    def from_byte_array(cls, byte_array):
        command_id, status, data_size = unpack('<iii', byte_array)
        return cls(command_id, status, data_size)
    
class CommandStruct:
    def __init__(self, header, data):
        self.header = header
        self.data = data

    @classmethod
    def from_byte_array(cls, byte_array):
        header_size = calcsize('<iii')
        header_bytes = byte_array[:header_size]
        data_bytes = byte_array[header_size:]

        header = CommandDataHeader.from_byte_array(header_bytes)
        data = CommandDataStruct(data_bytes)

        return cls(header, data)


class PeachSmartFuzzer:
    xml_sent = False
    bin_sent = False
    xml_path = None
    bin_path = None
    
    def __init__(self, instance_id) -> None:
        add_info_message(f"[PeachSetup] Instance id: {instance_id}")
        init_instance_id = 0
        self.id = init_instance_id.to_bytes(4, 'big')
        self.test_case = None

    def prepare_send_xml_message(self, xml_file_path):
        add_info_message('[PeachSetup] Preparing XML file to send to server')
        with open(xml_file_path, "r") as xml_file:
            file_contents = xml_file.read()
			
        my_str_as_bytes = str.encode(file_contents, encoding="utf-8")
        xml_length = len(my_str_as_bytes)
        x = pack(f"<ii{xml_length}s", int(SmartFuzzerCommand.SEND_XML.value),
                 xml_length+8, my_str_as_bytes)
        return x

    def prepare_send_crack_bin_file_msg(self, bin_path):
        
        add_info_message('[PeachSetup] Preparing Crack bin file to send to server')
        with open(bin_path, "rb") as crack_bin_file:
            bin_content = crack_bin_file.read()
        bin_length = len(bin_content)
        x = pack(f"<ii{bin_length}s", int(SmartFuzzerCommand.SEND_BIN.value),
                bin_length+8, bin_content)
        return x

    def prepare_get_testcase_message(self):
        add_info_message('[PeachSetup] Preparing GetTestCase to send to server')
        my_str_as_bytes = self.id
        id_length = len(my_str_as_bytes)
        x = pack(f"<ii{id_length}s", int(SmartFuzzerCommand.GET_TEST_CASE.value)
                 ,int(12)
                 ,my_str_as_bytes)
        return x

    def handle_received_header(self, header):
        parsed_header = CommandDataHeader.from_byte_array(header)
        add_info_message(f'[handle_received_header] Header received: {parsed_header.__dict__}')

        if parsed_header.status != FuzzerStatus.SUCCESS.value:
            add_exception_message('[send_and_receive_data][ERROR] Received status error from peach, Exiting Fuzzer')
            exit(1)
            
        return parsed_header

    def handle_received_data(self, data, command_id):
        parsed_command = CommandDataStruct.from_byte_array(data)
        
        if command_id == SmartFuzzerCommand.GET_TEST_CASE.value:
            data = self.parse_command_get_test_case(parsed_command)
            add_info_message(f"[PeachSetup] TestCase: {data[:100]}{'...' if len(data) > 100 else ''}")
            self.save_testcase(data)
        else:
            self.parse_command_default(parsed_command)

        return data

    def save_testcase(self, data):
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
        add_info_message(f"[PeachSetup] Saved testcase to {testcase_path}")

    def parse_command_default(self, parsed_command):
        add_info_message(f'[parse_command_default] {parsed_command.__dict__}')
        
    def parse_command_get_test_case(self, parsed_command):
        # add_info_message(f'[parse_command_get_test_case] {parsed_command.__dict__}')
        self.id = parsed_command.data[:4]
        add_info_message(f"[PeachSetup] Received testcase belong to id {int.from_bytes(self.id, byteorder='little')}")
        self.test_case = parsed_command.data[4:]
        return self.test_case

    def send_and_receive_data(self, soc, data, non_blocking=False):
        # here we send the message request
        add_info_message('[PeachSetup] Sending to server...')
        soc.sendall(data)
        
        # here we get the response from server 
        add_info_message('[PeachSetup] Receiving from server...')
        
        # In case the server will take time to answer, avoid socket disconnection
        if non_blocking:
            message_from_server = None
            soc.setblocking(False)
        
            while message_from_server is None:
                try:
                    message_from_server = soc.recv(1024)
                except socket.error as e:
                    # Handle the case where no data is available yet
                    if e.errno == errno.EWOULDBLOCK:
                        add_info_message("[PeachSetup] No data available yet.")
                        time.sleep(2)
                    else:
                        # Handle other socket errors
                        add_info_message(f"[PeachSetup] Socket error:{e}")
                except Exception as err:
                    add_info_message(f"[PeachSetup] exception:\n{err}")
            
            soc.setblocking(True)
        else:
            message_from_server = soc.recv(1024)

        header_size = 12
        
        recv_header = message_from_server[:header_size]

        header = self.handle_received_header(recv_header)

        recv_data = message_from_server[header_size:]
        expected_data_size_from_server = header.data_size
        add_info_message(f'[PeachSetup] The data_size_from_server: {expected_data_size_from_server}')

        rec_data_size = len(message_from_server) - header_size
        add_info_message(f'[PeachSetup] The data_size_from_server without header: {rec_data_size}')

        i = 0
        while rec_data_size != expected_data_size_from_server:
            print(f"[PeachSetup] Progress: {i}/{(expected_data_size_from_server // 1024) - 1}", end='\r')
            i += 1
            data = soc.recv(1024)
            recv_data += data
            rec_data_size += len(data)
        print()

        data = self.handle_received_data(recv_data, header.command_id)

        add_info_message('[PeachSetup] Done receiving from server')
        add_debug_message(f"[PeachSetup] Data received: {repr(recv_data)[:200]}{'...' if rec_data_size > 200 else ''}")
        return data

    def send_bitmap(self, soc, bitmap):
        print()
        add_info_message('[PeachSetup] Sending bitmap to server')
        add_info_message(f"[PeachSetup] The id is {int.from_bytes(self.id, byteorder='little')}")
        # id_as_bytes = self.id #str.encode(self.id, encoding="utf-8")
        # id_len = len(id_as_bytes)
        
        data_len = len(bitmap)
        test_len = len(self.test_case)
        total_msg = data_len + len(self.id) + 12 + test_len
        
        add_info_message(f"[PeachSetup] Send_bitmap_data, size is {data_len}, test len: {test_len}, msg size: {total_msg} ")
        send_bitmap_message = pack(f"<ii{len(self.id)}si{test_len}s{data_len}s", 
                                   int(SmartFuzzerCommand.SET_FEEDBACK.value), 
                                   total_msg,
                                   self.id,
                                   test_len,
                                   self.test_case,
                                   bitmap)
        
        self.send_and_receive_data(soc, send_bitmap_message)
        add_info_message("[SendBitmap] Complete to send bitmap to server")
        print()

    def send_smart_fuzzer_strategy(self, soc, strategy_to_set):
        print()
        add_info_message('[PeachSetup] Sending Strategy to server')
        if strategy_to_set is None or strategy_to_set not in [s.name for s in strategy]:
            add_exception_message('[PeachSetup] Invalid Strategy')
            return
        strategyBytes = strategy[strategy_to_set].value.to_bytes(4, "little")
        msg = pack("<ii4s", int(SmartFuzzerCommand.SET_STRATEGY.value),int(12), strategyBytes)
        self.send_and_receive_data(soc, msg)
        add_info_message('[PeachSetup] Done Sending Strategy to server')
        print()

    def send_smart_fuzzer_generate_model(self, soc , max_data_size = 0):
        print()
        add_info_message('[PeachSetup] Sending generate model to server')
        msg = pack("<iii", int(SmartFuzzerCommand.GENERATE_MODEL.value),int(12), max_data_size)
        data = self.send_and_receive_data(soc, msg, non_blocking=True)
        add_info_message('[PeachSetup] Done Sending generate model')
        print()
        return data

    def run_exe(self, c, ip, data_model, seed, iteration_number, fuzzer):
        add_info_message('[run_exe] Running EseFuzzer.exe...')
        # below commands check if ese fuzzer peach server is alreay running
        is_peach_running = False
        r = c.run_executable('tasklist.exe')
        new = r[0].splitlines()
        for ran in new:
            if "EseFuzzer.exe" in str(ran):
                is_peach_running = True
                add_info_message('[run_exe] EseFuzzer.exe is already running')

        if not is_peach_running:
            args = ' '.join([data_model, ip, seed, iteration_number, str(fuzzer.value)])
            c.run_executable("C://Peach_ESE_fuzzer//EseFuzzer.exe",
                                            asynchronous = True,
                                            working_dir = "C://Peach_ESE_fuzzer",
                                            arguments=args)

        add_info_message('[run_exe] EseFuzzer.exe is up')

    def connect_and_run_service(self, ip, username, password, data_model, fuzzer, seed=None, iter=None):
        try:
            add_info_message('[connect_and_run_service] Running service...')
            add_info_message(f'[connect_and_run_service] IP: {ip}')

            cli = Client(ip, username, password)
            cli.connect()
            cli.create_service()

            add_info_message('[connect_and_run_service] Service created')

            # after creating the service, you can run multiple exe's without
            # reconnecting
            self.run_exe(cli, ip, data_model, seed, iter, fuzzer)
            return cli
        except Exception as e:
            add_exception_message(f'[peach_setup] Exception in connect and run service function:\n{e}')
            try:
                cli.cleanup()
            except Exception:
                return None

    def connect_to_server(self, ip, port):
        add_info_message(f'[connect_to_server] Connecting to server...{ip}:{port}')
        try:
            time.sleep(3)
            soc = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            soc.settimeout(None)
            soc.connect((ip, port))
            add_info_message('[connect_to_server] Server Connected')

        except Exception as e:
            add_exception_message(f'[peach_setup] Exception in connect to server function:\n{e}')
            return None

        return soc

    def clean_process(self, cli, rc):
        cli.run_executable("taskkill", asynchronous=False, arguments=f"/f /pid {rc}")
        cli.remove_service()
