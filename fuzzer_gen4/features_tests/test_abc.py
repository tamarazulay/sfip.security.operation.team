from abc import ABC, abstractmethod
from utils.peach_setup import *
import os
import inspect
import sys
import datetime

curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
fuzzer_dir =  os.path.join(curr_dir, "..", "..", "fuzzer_gen4")
sys.path.append(fuzzer_dir)
simics_logs_path = os.path.join(curr_dir, "..", "..", "..", "simics_logs")

from utils.peach_setup import *
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from utils.coverage_feedback_utils import *
from utils.simics_coverage_utils import *
from utils.monitor import *
from utils.utility import *
from utils.simics_handler import SimicsHandler


class TestStatus(Enum): 
    """The returned status of the test"""
    TEST_PASSED = 0
    TEST_FAILED = 1
    TEST_ERROR = 2
    NO_MORE_TESTS = 3


class AbstractTestClass(ABC):
    def __init__(self, data):
        self.non_excpeted_prints = ["FW exception"] #looking for these prints in ese log
        self.data_from_test = data
        self.simics_handler = SimicsHandler()
        self.delay = 2
        self.smart_fuzzer_setup = None
        self.is_master =  False
        self.soc = None
        self.cli = None
        self.rc = None
        self.ids = None

        self.ese_log = os.path.join(simics_logs_path ,"esesbx.ese.qemu.log")
        if not os.path.exists(self.ese_log):
            self.ese_log = os.path.join(simics_logs_path ,"mtl.ese.qemu.log")
        
        self.data_generator = DataGenerator()
        self.black_box_utils = BlackBoxUtils(self.data_generator)
        self.coverage = Coverage_feedback_utils()
        self.simics_coverage = simics_coverage_utils()

    @abstractmethod
    def execute_test(self):
        pass

    def pre_test(self):
        # preparation for the test
        add_info_message('[TestABC] Starting pre test...')
        if self.data_from_test.host_data.is_smart:
            try:
                self.smart_fuzzer_setup = PeachSmartFuzzer(instance_id = self.simics_handler.root_dir)
                self.is_master = self.data.host_data.is_master
                ip = self.data.host_data.ip  # get Host ip
                username = self.data.host_data.host_name
                password = self.data.host_data.host_password
                data_model = self.data.host_data.data_model
                seed = self.data.host_data.seed
                iter_number = self.data.host_data.iter_number
                port = 8080     # the same port as used by the server
                xml_path = self.data.host_data.xml_path
                crack_bin = self.data.host_data.crack_path
                
                self.cli = self.smart_fuzzer_setup.connect_and_run_service(ip=ip,
                                                                           username=username,
                                                                           password=password,
                                                                           data_model=data_model,
                                                                           seed=seed,
                                                                           iter=iter_number,
                                                                           fuzzer=self.data_from_test.fuzzer)

                if self.cli is None:
                    raise Exception('[TestABC] Error running service')

                self.soc = self.smart_fuzzer_setup.connect_to_server(ip, port)
                
                if self.soc is None:
                    raise Exception('[TestABC] Error connecting to server')
                
                print()
                
                if self.is_master:
                    xml_data =  self.smart_fuzzer_setup.prepare_send_xml_message(xml_path)
                    self.smart_fuzzer_setup.send_and_receive_data(self.soc, xml_data)
                    self.smart_fuzzer_setup.xml_path = xml_path
                    self.smart_fuzzer_setup.xml_sent = True
                    self.smart_fuzzer_setup.bin_list = crack_bin
                
                    add_info_message(f'[TestABC] Sending {len(self.smart_fuzzer_setup.bin_list)} Bin Files to server...')
                    for bin_path in self.smart_fuzzer_setup.bin_list:
                        print()
                        if not os.path.exists(bin_path):
                            continue
                        
                        bin_data = self.smart_fuzzer_setup.prepare_send_crack_bin_file_message(bin_path)
                        self.smart_fuzzer_setup.send_and_receive_data(self.soc, bin_data)

                    add_info_message('[TestABC] Done Sending Bin Files')

                    if self.data_from_test.host_data.strategy:
                        self.smart_fuzzer_setup.send_smart_fuzzer_strategy(self.soc, self.data_from_test.host_data.strategy)
                    self.ids = self.smart_fuzzer_setup.send_smart_fuzzer_generate_model(self.soc)
            except Exception as e:
                add_exception_message(f"[TestABC] Exception in pre_test\n{e}")
                raise_exit_code()

        _path = os.path.join(simics_logs_path, "simics.log")
        if os.path.isfile(_path):
            os.remove(_path)

        with open(_path, 'w') as file:
            file.write('simics_log')

        self.simics_handler.open_simics("run_ideal_standalone.simics")
        self.simics_handler.continue_simics()

        cmd = "bp.console_string.wait-for $system.eseqconsole.con \"idle\" timeout=60"
        self.simics_handler.write_message_to_simics(cmd, delay=5)

        if self.data_from_test.host_data.is_feedback:
            self.coverage.get_feedback()

        add_info_message('[TestABC] Pre Test Completed\n')

    def post_test(self):
        # gather data from logs and closure of the test
        add_info_message('[TestABC] Starting post test...')

        self.simics_handler.quit_simics()

        if self.data_from_test.host_data.is_smart:
            self.smart_fuzzer_setup.clean_process(self.cli, self.rc)
            if self.soc:
                self.soc.close()

        add_info_message('[TestABC] Post Test Completed')

    def run_test(self):
        try:
            tests_counter = 0
            error_counter = 0
            self.pre_test()
            
            while True:
                tests_counter += 1

                # Start test
                if self.data.host_data.is_simics_feedback:
                    self.simics_coverage.afl_start()

                status = self.execute_test()
                
                if status == TestStatus.TEST_PASSED:
                    # Feedback after test
                    if self.data_from_test.host_data.is_feedback:
                        bitmap = self.coverage.get_feedback()
                        self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)

                    if self.data_from_test.host_data.is_simics_feedback:
                        bitmap = self.simics_coverage.get_feedback()
                        self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)
                    # TODO one interface
                    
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
            self.post_test()

    def recovery(self):
        add_info_message('[TestABC:recovery] Recovering...')
        
        if self.monitor.is_crashed():
            self.crash_flow()
            add_info_message('[TestABC:recovery] Exiting execute test')
            return TestStatus.TEST_FAILED
        
        # Clean the flag to load the afl python to simics in next boot
        if self.data_from_test.host_data.is_simics_feedback:
            self.simics_coverage.load_script = False
            
        # Clean the flag to init the bitmap in next boot
        if self.data_from_test.host_data.is_feedback:
            self.coverage.is_coverage_initialized = False
        
        self.simics_handler.open_simics()
        self.simics_handler.continue_simics()

        # Clean the bitmap
        if self.data_from_test.host_data.is_feedback:
            self.coverage.get_feedback()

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

                with open(self.ese_log, "r") as ese_log:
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
        send_mail_in_exception(fuzzer_dir)
        add_info_message('[TestABC] Flow In Crash Completed')

    def rerun(self):
        self.run_test()
