"""
This module contains the implementation of the AbstractTestClass,
which is an abstract base class for test classes.
"""

from abc import ABC, abstractmethod
import os
import sys
import time
import signal
import struct
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from runner import root_dir_path, fuzzer_dir_path, running_in_simics
from utils.simics_coverage_cpp_device_utils import SimicsCoverageCppDeviceUtils
from utils.peach_setup import PeachSmartFuzzer
from utils.data_generator import DataGenerator
from utils.simics_handler import SimicsHandler
from utils.black_box_utils import BlackBoxUtils
from utils.feedback_interface import FeedbackInterface
from utils.monitor import Monitor
from utils.utility import *
from utils.config_parser import fuzzer_type, flow, feature
from utils.log_manager import Record, LogManager

class AbstractTestClass(ABC):
    def __init__(self, data):
        if not running_in_simics:
            signal.signal(signal.SIGTSTP, self.exit_handler)
            signal.signal(signal.SIGINT, self.exit_handler)

        self.data_from_test = data
        self.root_dir_name = root_dir_path.name
        self.simics_logs_path = root_dir_path / "simics_logs"

        self.simics_handler = SimicsHandler()
        self.simics_handler.project = self.data_from_test.project

        if running_in_simics:
            temp_instance = self.simics_handler.infra_write_read('$INSTANCE')
            self.instance = temp_instance if temp_instance else 'ese1'

            if self.instance == 'ese1':
                self.data_from_test.host_data.is_master = True
            else:
                self.data_from_test.host_data.is_master = False

        else:
            self.instance = root_dir_path.name

        self.instance_id = str(self.instance)[3:]
        try:
            port_offset = int(self.instance_id)
        except ValueError:
            port_offset = 0
        self.single_port = 1235 + port_offset

        self.create_monitor_file()
        self.delay = 2
        self.is_master =  False
        self.soc = None
        self.cli = None
        self.rc = None
        self.ids = None
        self.is_post_test_done = False
        self.max_data_size = 0
        self.data_generator = None

        self.smart_fuzzer_setup: Optional[PeachSmartFuzzer] = None
        self.black_box_utils: Optional[BlackBoxUtils] = None
        self.log_manager: Optional[LogManager] = None
        self.monitor = Monitor(ese_env=self.data_from_test.project)
        self.feedback_interface = FeedbackInterface(self.data_from_test)
        self.is_coverage_cpp_device = self.data_from_test.host_data.is_coverage_cpp_device
        if self.is_coverage_cpp_device:
            self.coverage_handler = SimicsCoverageCppDeviceUtils()

    @abstractmethod
    def execute_test(self):
        """
        Executes the test.
        """

    def pre_test(self):
        # preparation for the test
        add_info_message('[TestABC] Starting pre test...')
        self.smart_fuzzer_setup = PeachSmartFuzzer(instance_id=self.instance)
        self.log_manager = LogManager(str(self.data_from_test.host_data.log_server_ip), 8080)
        self.is_master = self.data_from_test.host_data.is_master
        ip =            self.data_from_test.host_data.ip  # get Host ip
        username =      self.data_from_test.host_data.host_name
        password =      self.data_from_test.host_data.host_password
        data_model =    self.data_from_test.host_data.data_model
        seed =          self.data_from_test.host_data.seed
        iter_number =   self.data_from_test.host_data.iter_number
        port = 8080     # the same port as used by the server

        # in case the crack_path is dynamiclly we must check if crack path is None and if so
        # to get the crack from test itself like storage_full_flow test
        if self.data_from_test.host_data.crack_path:
            self.crack_bin = self.data_from_test.host_data.crack_path

        self.connect_to_peach(ip, username, password, data_model, seed, iter_number, port)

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
        self.rec = Record(project=      str(self.data_from_test.project),
                          fuzzingType=  str(self.data_from_test.fuzzer_type),
                          name=         str(self.data_from_test.feature),
                          instrument=   str(self.data_from_test.host_data.instrument))
        self.log_manager.send_and_receive_data(self.rec)

    def open_simics(self):
        self.simics_handler.open_simics(is_asan=self.data_from_test.host_data.is_asan, coverage=self.data_from_test.is_simics_coverage)
        self.simics_handler.continue_simics(wait_for_idle=True, delay=5)

        if not self.check_simics_is_alive():
            self.recovery()

    def open_simics_log_file(self):
        _path = self.simics_logs_path / "simics.log"
        if _path.exists():
            _path.unlink()

        with open(_path, 'w') as file:
            file.write('simics_log')

    def connect_to_peach(self, ip, username, password, data_model, seed, iter_number, port):
        # in case we in local_bit_flipping we dont need to create connection
        if self.data_from_test.fuzzer_type == fuzzer_type.local_bit_flipping:
            return

        # in case we in peach - we will create connection with peach
        try:
            type_of_fuzzer = self.data_from_test.fuzzer_type
            if not running_in_simics:
                self.cli = self.smart_fuzzer_setup.connect_and_run_service( ip=ip,
                                                                            username=username,
                                                                            password=password,
                                                                            data_model=data_model,
                                                                            seed=seed,
                                                                            iter=iter_number,
                                                                            fuzzer=type_of_fuzzer)
                if self.cli is None:
                    add_exception_message('[TestABC] Error running service cli is None')
                    exit(1)

            self.soc = self.smart_fuzzer_setup.connect_to_server(ip, port)
            if self.soc is None:
                add_exception_message('[TestABC] Error running service soc is None')
                exit(1)

            if self.is_master:
                # we only need to send XML in Smart and AFL
                if type_of_fuzzer == fuzzer_type.peach_smart or\
                     type_of_fuzzer == fuzzer_type.peach_afl:
                    xml_path = self.data_from_test.host_data.xml_path
                    xml_data = self.smart_fuzzer_setup.prepare_send_xml_message(xml_path)
                    self.smart_fuzzer_setup.send_and_receive_data(self.soc, xml_data)
                    self.smart_fuzzer_setup.xml_path = xml_path
                    self.smart_fuzzer_setup.xml_sent = True

                self.smart_fuzzer_setup.bin_list = self.crack_bin

                num_bin_files = len(self.smart_fuzzer_setup.bin_list)
                add_info_message(f'[TestABC] Sending {num_bin_files} Bin Files to server...')
                for bin_path in self.smart_fuzzer_setup.bin_list:
                    if not Path(bin_path).exists():
                        continue

                    bin_data = self.smart_fuzzer_setup.prepare_send_crack_bin_file_msg(bin_path)
                    self.smart_fuzzer_setup.send_and_receive_data(self.soc, bin_data)

                add_info_message('[TestABC] Done Sending Bin Files')

                if self.data_from_test.host_data.strategy:
                    self.smart_fuzzer_setup.send_smart_fuzzer_strategy(self.soc, self.data_from_test.host_data.strategy)
                self.ids = self.smart_fuzzer_setup.send_smart_fuzzer_generate_model(self.soc , self.max_data_size)
        except OSError as err:
            add_exception_message(f"[TestABC] Exception in connect_to_peach\n{err}")
            # if error msg is "out of pty devices" we need to exit
            if "out of pty devices" in str(err):
                add_exception_message(f"[TestABC] Out of pty devices, exiting...")
                raise_exit_code()

        except Exception as e:
            add_exception_message(f"[TestABC] Exception in pre_test\n{e}")
            raise_exit_code()

    def post_test(self):
        add_info_message('[TestABC] Starting post test...')

        try:
            # Remove instance monitor file before exiting
            if self.instance_monitor_file.exists():
                self.instance_monitor_file.unlink()
        except:
            pass

        try:
            self.simics_handler.quit_simics()
        except:
            pass

        try:
            if self.data_from_test.fuzzer_type == fuzzer_type.peach_smart:
                self.smart_fuzzer_setup.clean_process(self.cli, self.rc)
                if self.soc:
                    self.soc.close()
        except:
            pass

        try:
            # Objdump the elf file
            add_info_message('[TestABC] Objdumping the elf file...')
            build_folder_path = root_dir_path / 'core' / 'build'
            elf_path = build_folder_path / 'efw.elf'
            dump_path = build_folder_path / 'efw.dump'
            objdump_cmd = f'objdump -d {elf_path} > {dump_path}'
            os.system(objdump_cmd)
            add_info_message('[TestABC] Objdump completed')
        except:
            pass

        add_info_message('[TestABC] Post Test Completed')

    def run_test(self):
        try:
            self.tests_counter = 0
            # error_counter = 0

            self.pre_test()

            while True:
                self.tests_counter += 1
                self.write_monitor_file_heartbeat()     # Update the monitor file for zabbix

                if self.data_from_test.flow != flow.full_flow:
                    # in full flow tests, the before_test feedback
                    # is inside the tests after opening simics
                    self.feedback_interface.before_test()
                    if self.is_coverage_cpp_device:
                        self.coverage_handler.coverage_start()
                    
                    if self.tests_counter % 100 == 0:
                        if self.data_from_test.is_simics_coverage:
                            self.simics_handler.output_coverage(self.tests_counter)

                    if not self.check_simics_is_alive():
                        add_info_message('[TestABC:run_test] Recovering...')
                        self.recovery()

                status = self.execute_test()
                self.send_log_record_to_server()

                if status == TestStatus.TEST_PASSED:
                    if self.data_from_test.flow != flow.full_flow:
                        # in full flow tests, the after_test feedback
                        # is inside the tests before closing simics
                        status = self.feedback_interface.after_test(self.soc,
                                                                    self.smart_fuzzer_setup)
                        if self.is_coverage_cpp_device:
                            self.coverage_handler.get_coverage()

                    if status == TestStatus.TEST_PASSED:
                        add_info_message(f'[TestABC:run_test] Testcase #{self.tests_counter} passed.\n')
                        continue

                if status == TestStatus.TEST_ERROR:
                    add_info_message('[TestABC:run_test] Some unexpected error occured.\n')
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
            if self.is_coverage_cpp_device:
                self.coverage_handler.load_script = False

        return TestStatus.TEST_PASSED

    def check_simics_is_alive(self):
        # before and after the write_message_to_simics read esesbx.log, to make sure that something was written
        if running_in_simics:
            return True

        try:
            if self.data_from_test.project == 'standalone':
                filename = 'esesbx.log'
            else:
                filename = 'lnl-m-a0.simics'
            
            log_file = self.simics_logs_path / filename

            before_size = log_file.stat().st_size
            self.simics_handler.write_message_to_simics("print-time", delay=1)
            after_size = log_file.stat().st_size

            # Check if the size has changed
            if before_size != after_size:
                return True
            else:
                add_info_message('[TestABC:check_simics_is_alive] Simics is not communicating')
                return False

        except Exception as e:
            add_exception_message(f'[TestABC:check_simics_is_alive] {e}')
            return False

    def crash_flow(self):
        add_info_message('[TestABC] Starting Flow In Crash...')
        save_ese_log_copy(self.monitor.ese_log)
        send_mail_in_exception(self.instance, self.data_from_test)
        add_info_message('[TestABC] Flow In Crash Completed')

    def rerun(self):
        self.run_test()

    def exit_handler(self, signum, frame):
        if not self.is_post_test_done:
            self.post_test()
            self.is_post_test_done = True
        exit(1)

    def create_monitor_file(self):
        return
        # Create file for Zabbix to monitor this instance
        # Define the directory path
        dir_path = Path("/mnt/c/instances_running")

        # Check if the directory exists, if not, create it
        dir_path.mkdir(parents=True, exist_ok=True)

        self.instance_name = Path(__file__).parents[3].name
        # Define the file path
        self.instance_monitor_file = dir_path / self.instance_name

        # Create the file
        self.write_monitor_file_heartbeat()

    def write_monitor_file_heartbeat(self):
        return
        with open(self.instance_monitor_file, "w") as file:
            file.write(str(time.time()))
