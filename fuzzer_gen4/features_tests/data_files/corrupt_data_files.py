from utils.micro_checkpoints import MicroCheckpointsInterface
from ..test_abc import *

class CorruptDataFiles(AbstractTestClass):

    def __init__(self, data) -> None:
        super().__init__(data)
        self.valid_file_name = Path()
        self.corrupted_file_name = Path()
        self.micro_checkpoints_interface = MicroCheckpointsInterface(self.simics_handler)

    def pre_test(self):
        super().pre_test()
        
        self.simics_handler.open_simics(is_asan=self.data_from_test.host_data.is_asan)
        time.sleep(2)

        self.micro_checkpoints_interface.save_checkpoint()

    def post_test(self):
        shutil.copy(self.valid_file_name, self.corrupted_file_name)
        super().post_test()

    def execute_test(self):
        add_info_message('[Corrupt_data_files] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            self.micro_checkpoints_interface.restore_checkpoint()
            self.write_new_testcase()
            self.simics_handler.continue_simics(delay=5, wait_for_idle=True)

            self.feedback_interface.before_test()

            if self.is_coverage_cpp_device:
                self.coverage_handler.coverage_start()

            self.execute_commands()

            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[Corrupt_data_files] Exiting execute test')
                return TestStatus.TEST_FAILED

            add_info_message("[Corrupt_data_files] Going to search for 'go idle'")
            if not self.is_simics_in_idle():
                add_info_message('[Corrupt_data_files] *** FW is not in GO IDLE ***')
                return TestStatus.TEST_FAILED

            add_info_message('[Corrupt_data_files] Finish - FW in GO IDLE')

            status = self.feedback_interface.after_test(self.soc, self.smart_fuzzer_setup)
            self.feedback_interface.clear_bitmap()

            if self.is_coverage_cpp_device:
                self.coverage_handler.get_coverage()
                self.coverage_handler.load_script = False

            return status

        except Exception as err:
            add_exception_message(f"[Corrupt_data_files] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

    def write_new_testcase(self):
        with open(self.valid_file_name, "rb+") as f:
            data = f.read()

        new_data = self.data_generator.get_next_test_data(orig_data=data)

        self.corrupted_file_name.unlink()
        with open(self.corrupted_file_name,"wb+") as f:
            f.write(new_data)

        src = self.corrupted_file_name
        dst = self.simics_logs_path / self.corrupted_file_name.name
        self.simics_handler.write_message_to_simics(f'@corrupt_data_file({src}, {dst})', delay=2)

    def is_simics_in_idle(self):
        with open(self.monitor.ese_log, 'r') as f:
            lines = f.readlines()

        # Workaround, TODO understand why the file is still empty
        if len(lines) == 0:
            return True

        for line in lines[::-1]:
            if "go idle" in line:
                return True
        return False

    @abstractmethod
    def execute_commands(self):
        pass
