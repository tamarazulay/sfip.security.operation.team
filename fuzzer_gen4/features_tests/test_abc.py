from abc import ABC, abstractmethod
from utils.peach_setup import *
import os
import inspect
import sys
import datetime
import signal
import struct
import shutil
import ctypes
import hashlib
from pathlib import Path

curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
fuzzer_dir =  os.path.join(curr_dir, "..", "..", "fuzzer_gen4")
sys.path.append(fuzzer_dir)
simics_logs_path = os.path.join(curr_dir, "..", "..", "..", "simics_logs")

root_dir = Path(__file__).cwd().parent.parent

from utils.peach_setup import *
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from utils.feedback_interface import *
from utils.monitor import *
from utils.utility import *
from utils.simics_handler import SimicsHandler
from utils.config_parser import fuzzer_type, flow, feature
from utils.log_manager import Record, LogManager

class AbstractTestClass(ABC):
    def __init__(self, data):
        signal.signal(signal.SIGTSTP, self.exit_handler)
        signal.signal(signal.SIGINT, self.exit_handler)
        self.instance = str(os.path.basename(os.path.dirname(
                                            os.path.dirname(
                                                os.path.dirname(
                                                    os.path.abspath(curr_dir))))))
        self.instance_id = str(self.instance)[3:]
        self.create_monitor_file()
        try:
            port_offset = int(self.instance_id)
        except:
            port_offset = 0
        self.single_port = 1235 + port_offset
        self.data_from_test = data
        self.simics_handler = SimicsHandler()
        self.simics_handler.project = self.data_from_test.project
        self.delay = 2
        self.smart_fuzzer_setup = None
        self.is_master =  False
        self.soc = None
        self.cli = None
        self.rc = None
        self.ids = None
        self.is_post_test_done = False
        self.max_data_size = 0
        self.data_generator = None
        self.monitor = Monitor(ese_env=self.data_from_test.project)
        self.feedback_interface = FeedbackInterface(self.data_from_test)

    @abstractmethod
    def execute_test(self):
        pass
    
    # @abstractmethod
    # def dynamic_load(self):
    #     pass

    def pre_test(self):
        # preparation for the test
        add_info_message('[TestABC] Starting pre test...')
        self.smart_fuzzer_setup = PeachSmartFuzzer(instance_id = self.simics_handler.root_dir)
        self.log_manager = LogManager(str(self.data_from_test.host_data.log_server_ip),8080)
        self.is_master = self.data_from_test.host_data.is_master
        ip = self.data_from_test.host_data.ip  # get Host ip
        username = self.data_from_test.host_data.host_name
        password = self.data_from_test.host_data.host_password
        data_model = self.data_from_test.host_data.data_model
        seed = self.data_from_test.host_data.seed
        iter_number = self.data_from_test.host_data.iter_number
        port = 8080     # the same port as used by the server
        
        #in case the crack_path is dynamiclly we must check if crack path is None and if so 
        #to get the crack from test itself like storage_full_flow test
        if self.data_from_test.host_data.crack_path:
            self.crack_bin = self.data_from_test.host_data.crack_path
        
        self.create_connection_with_peach(ip, username, password, data_model, seed, iter_number, port)
        
        ### init Data Generator
        self.data_generator = DataGenerator(soc=self.soc,
                                            test_gen_method=self.data_from_test.fuzzer_type,
                                            peach_obj=self.smart_fuzzer_setup)
        self.black_box_utils = BlackBoxUtils(self.data_generator)
        
        self.open_simics_log_file()
        
        if self.data_from_test.flow != flow.full_flow:
            self.open_simics()

            # will clear the bit map just in case we are in AFL feedback
            self.feedback_interface.clear_bitmap()

        add_info_message('[TestABC] Pre Test Completed\n')

    def send_log_record_to_server(self):
        self.rec = Record(project=str(self.data_from_test.project), fuzzingType=str(self.data_from_test.fuzzer_type),
                     name=str(self.data_from_test.feature), instrument=str(self.data_from_test.host_data.instrument))
        self.log_manager.send_and_receive_data(self.rec)

    def open_simics(self):
        self.simics_handler.open_simics()
        self.simics_handler.continue_simics()

        cmd = "bp.console_string.wait-for $system.eseqconsole.con \"idle\" timeout=60"
        self.simics_handler.write_message_to_simics(cmd, delay=5)

    def open_simics_log_file(self):
        _path = os.path.join(simics_logs_path, "simics.log")
        if os.path.isfile(_path):
            os.remove(_path)

        with open(_path, 'w') as file:
            file.write('simics_log')

    def create_connection_with_peach(self, ip, username, password, data_model, seed, iter_number, port):
        #in case we in local_bit_flipping we dont need to create connection
        if self.data_from_test.fuzzer_type == fuzzer_type.local_bit_flipping:
            return
        
        #in case we in peach - we will create connection with peach
        try:
            self.cli = self.smart_fuzzer_setup.connect_and_run_service(ip=ip,
                                                                            username=username,
                                                                            password=password,
                                                                            data_model=data_model,
                                                                            seed=seed,
                                                                            iter=iter_number,
                                                                            fuzzer=self.data_from_test.fuzzer_type)
            if self.cli is None:
                add_exception_message('[TestABC] Error running service cli is None')
                exit(1)

            self.soc = self.smart_fuzzer_setup.connect_to_server(ip, port)
            
            if self.soc is None:
                add_exception_message('[TestABC] Error running service soc is None')
                exit(1)

            if self.is_master:
                if  self.data_from_test.fuzzer_type == fuzzer_type.peach_smart or \
                     self.data_from_test.fuzzer_type == fuzzer_type.peach_afl: # we only need to send XML in Smart and AFL
                    xml_path = self.data_from_test.host_data.xml_path
                    xml_data =  self.smart_fuzzer_setup.prepare_send_xml_message(xml_path)
                    self.smart_fuzzer_setup.send_and_receive_data(self.soc, xml_data)
                    self.smart_fuzzer_setup.xml_path = xml_path
                    self.smart_fuzzer_setup.xml_sent = True

                self.smart_fuzzer_setup.bin_list = self.crack_bin

                add_info_message(f'[TestABC] Sending {len(self.smart_fuzzer_setup.bin_list)} Bin Files to server...')
                for bin_path in self.smart_fuzzer_setup.bin_list:
                    if not os.path.exists(bin_path):
                        continue

                    bin_data = self.smart_fuzzer_setup.prepare_send_crack_bin_file_message(bin_path)
                    self.smart_fuzzer_setup.send_and_receive_data(self.soc, bin_data)

                add_info_message('[TestABC] Done Sending Bin Files')

                if self.data_from_test.host_data.strategy:
                    self.smart_fuzzer_setup.send_smart_fuzzer_strategy(self.soc, self.data_from_test.host_data.strategy)
                self.ids = self.smart_fuzzer_setup.send_smart_fuzzer_generate_model(self.soc , self.max_data_size)
            
        except Exception as e:
            add_exception_message(f"[TestABC] Exception in pre_test\n{e}")
            raise_exit_code()

    def post_test(self):
        add_info_message('[TestABC] Starting post test...')
        
        try:
            # Remove instance monitor file before exiting
            if self.instance_monitor_file.exists():
                self.instance_monitor_file.unlink()
            
            self.simics_handler.quit_simics()

            if self.data_from_test.fuzzer_type == fuzzer_type.peach_smart:
                self.smart_fuzzer_setup.clean_process(self.cli, self.rc)
                if self.soc:
                    self.soc.close()
        except:
            pass

        add_info_message('[TestABC] Post Test Completed')

    def run_test(self):
        try:
            tests_counter = 0
            error_counter = 0
            
            # self.dynamic_load()
            self.pre_test()
            
            while True:
                tests_counter += 1

                if self.data_from_test.flow != flow.full_flow:
                    # in full flow tests, the before_test feedback is inside the tests after opening simics
                    self.feedback_interface.before_test()
                
                status = self.execute_test()
                self.send_log_record_to_server()
                
                if status == TestStatus.TEST_PASSED:
                    if self.data_from_test.flow != flow.full_flow:
                        # in full flow tests, the after_test feedback is inside the tests before closing simics
                        status = self.feedback_interface.after_test(self.soc, self.smart_fuzzer_setup)
                    if status == TestStatus.TEST_PASSED:
                        add_info_message(f'[TestABC:run_test] Testcase #{tests_counter} passed.\n')
                        continue

                if status == TestStatus.TEST_ERROR:
                    add_info_message('[TestABC:run_test] Some unexpected error occured.\n')
                    error_counter += 1
                    if error_counter == 3:
                        add_info_message(f'[TestABC:run_test] Unexpected error count: {error_counter}. Going to Exit.\n')
                        break
                    
                    status = self.recovery()
                
                if status == TestStatus.TEST_FAILED:
                    add_info_message('[TestABC:run_test] Found crash.\n')
                    break

        except Exception as e:
            add_error_message(f'[TestABC:run_test] {e}')

        finally:
            if not self.is_post_test_done:
                self.post_test()
                self.is_post_test_done = True

    def recovery(self):
        add_info_message('[TestABC:recovery] Recovering...')
        
        if self.monitor.is_crashed():
            self.crash_flow()
            add_info_message('[TestABC:recovery] Exiting execute test')
            return TestStatus.TEST_FAILED
        
        if self.data_from_test.flow != flow.full_flow:
            self.open_simics()

            # will clear the bit map just in case we are in AFL feedback
            self.feedback_interface.clear_bitmap()

    def save_flow(self):
        try:
            fuzzer_log_dir = os.path.join(fuzzer_dir, "fuzzer_logs")

            fuzz_log = f'random seed {self.data_generator.seed}\n'
            prev_fuzzed = self.data_from_test.get("data", "")
            if prev_fuzzed != "":
                fuzz_log += '\n'.join([f'{str(arg.name)}={str(arg.value_data_list)}' for arg in prev_fuzzed[0].args])
            fuzz_log += f"\n\n{'=' * 25}\n\n"

            if not os.path.exists(fuzzer_log_dir):
                os.mkdir(fuzzer_log_dir)

            now = datetime.now()
            date_path = now.strftime("%d_%m_%Y_%H_%M_%S")
            crash_folder_path = os.path.join(fuzzer_log_dir, date_path)
            os.mkdir(crash_folder_path)

            dt_string = now.strftime("crash_%d_%m_%Y_%H_%M_%S.log")
            crash_path = os.path.join(crash_folder_path, dt_string)
            with open(crash_path, 'x') as crash_file:
                crash_file.write(fuzz_log)

                with open(self.monitor.ese_log, "r") as ese_log:
                    crash_file.write(ese_log.read())

            fuzzer_log = os.path.join(crash_folder_path, "fuzzer.log")
            with open(fuzzer_log, 'a'):
                shutil.copyfile('fuzzer.log', fuzzer_log)

            if self.data_from_test.get("feature", "") == "manifest":
                corrupted_path = os.path.join(crash_folder_path, "corrupted.bin")
                with open(corrupted_path, 'wb+'):
                    shutil.copy("corrupted.bin", corrupted_path)

            return crash_folder_path

        except Exception as exc:
            add_exception_message(f'[TestABC] Exception in save_flow\n{exc}')

    def crash_flow(self):
        add_info_message('[TestABC] Starting Flow In Crash...')
        send_mail_in_exception(self.instance)
        add_info_message('[TestABC] Flow In Crash Completed')

    def rerun(self):
        self.run_test()

    def exit_handler(self, signum, frame):
        if not self.is_post_test_done:
            self.post_test()
            self.is_post_test_done = True
        exit(1)

    def create_monitor_file(self):
        # Create file for Zabbix to monitor this instance
        # Define the directory path
        dir_path = Path("/mnt/c/instances_running")

        # Check if the directory exists, if not, create it
        dir_path.mkdir(parents=True, exist_ok=True)

        self.instance_name = Path(__file__).parents[3].name
        # Define the file path
        self.instance_monitor_file = dir_path / self.instance_name

        # Create the file
        with open(self.instance_monitor_file, "w") as file:
            file.write("")
