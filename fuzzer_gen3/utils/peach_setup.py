import socket
import time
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

class PeachSmartFuzzer:
    xml_sent = False
    bin_sent = False
    xml_path = None
    bin_path = None

    def __init__(self) -> None:
        add_info_message("[PeachSetup] Peach Smart Fuzzer")

    def create_msg_fuzzer_xml_file(self, xml_file_path):
        add_info_message('[PeachSetup] Preparing XML file to send to server')
        with open(xml_file_path, "r") as xml_file:
            file_contents = xml_file.read()

        my_str_as_bytes = str.encode(file_contents, encoding="utf-8")
        xml_length = len(my_str_as_bytes)
        x = pack(f"<ii{xml_length}s", int(SmartFuzzerCommand.SEND_XML.value),
                 xml_length+8, my_str_as_bytes)
        return x

    def create_msg_fuzzer_crack_bin_file(self, bin_path):
        add_info_message('[PeachSetup] Preparing Crack bin file to send to server')
        with open(bin_path, "rb") as crack_bin_file:
            file_contents = crack_bin_file.read()

        bin_length = len(file_contents)
        x = pack(f"<ii{bin_length}s", int(SmartFuzzerCommand.SEND_BIN.value),
                 bin_length+8, file_contents)
        return x

    def create_msg_fuzzer_get_test_case(self):
        add_info_message('[PeachSetup] Preparing GetTestCase to send to server')
        x = pack("<ii", int(SmartFuzzerCommand.GET_TEST_CASE.value),int(8))
        return x

    def send_to_server(self, s, msg):
        add_info_message('[SendToServer] Sending Message to server...')
        s.sendall(msg)
        data = s.recv(1024)
        add_info_message(f'[SendToServer] Received after sending: {repr(data)}')

    def send_smart_fuzzer_strategy(self, soc, strategy_to_set):
        add_info_message('[PeachSetup] Sending Strategy to server')
        add_info_message(f'[PeachSetup] Strategy = {strategy_to_set}')
        if strategy_to_set is None or strategy_to_set not in [s.name for s in strategy]:
            add_exception_message('[PeachSetup] Invalid Strategy')
            return

        strategyBytes = strategy[strategy_to_set].value.to_bytes(4, "little")
        msg = pack("<ii4s", int(SmartFuzzerCommand.SET_STRATEGY.value),int(12), strategyBytes)

        self.send_to_server(soc, msg)

    def run_exe(self, c, ip, data_model, seed, iteration_number):
        add_info_message('[run_exe] Running EseFuzzer.exe...')

        args = ' '.join([data_model, ip, seed, iteration_number])
        print('aaa')
        stdout, stderr, rc = c.run_executable("C://Peach_ESE_fuzzer//EseFuzzer.exe",
                                           asynchronous=True,
                                           working_dir="C://Peach_ESE_fuzzer",
                                           arguments=args)

        add_info_message('[run_exe] EseFuzzer.exe is up')
        return stdout, stderr, rc

    def connect_and_run_service(self, ip, username, password, data_model, seed=None, iter=None):
        try:
            add_info_message('[connect_and_run_service] Running service...')
            add_info_message(f'[connect_and_run_service] IP: {ip}')

            cli = Client(ip, username, password)
            cli.connect()
            cli.create_service()

            add_info_message('[connect_and_run_service] Service created')

            # after creating the service, you can run multiple exe's without reconnecting
            stdout, stderr, rc = self.run_exe(cli, ip, data_model, seed, iter)
            return cli

        except Exception as e:
            add_exception_message(f'[peach_setup] Exception in connect and run service function:\n{e}')
            try:
                cli.cleanup()
            except Exception:
                return None

    def connect_to_server(self, ip, port):
        add_info_message('[connect_to_server] Connecting to server...')
        try:
            time.sleep(3)
            soc = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            soc.connect((ip, port))
            add_info_message('[connect_to_server] Server Connected')

        except Exception as e:
            add_exception_message(f'[peach_setup] Exception in connect to server function:\n{e}')

        return soc

    def clean_process(self, cli, rc):
        cli.run_executable("taskkill", asynchronous=False, arguments=f"/f /pid {rc}")
        cli.remove_service()
