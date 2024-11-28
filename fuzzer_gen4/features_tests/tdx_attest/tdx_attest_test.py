from ..test_abc import *

class TdxAttestTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.tdx_attest_path = root_dir_path / 'apps' / 'tdx' / 'tests' / 'bb_e2e' / 'tdx_attest.py'
        self.testcase_path = self.simics_logs_path / 'testcase.bin'

    def pre_test(self):
        self.crack_bin = [self.valid_data_path]

        super().pre_test()

        cicd_infra_path = root_dir_path / 'core' / 'fuzzer_gen4' / 'data' / 'cicd_infra'
        base_test_path = cicd_infra_path / 'base_test.py'
        e2e_runner_path = cicd_infra_path / 'run_e2e_test_simics.py'
        cicd_dest = root_dir_path / 'cicd' / 'e2e_tests'
        
        # copy base_test.py and run_e2e_test_simics.py to cicd/e2e_tests
        shutil.copy(base_test_path, cicd_dest)
        shutil.copy(e2e_runner_path, cicd_dest)

        tdx_attest_utils_path = root_dir_path / 'apps' / 'tdx' / 'tests' / 'utils' / 'tdx_attest_utils.py'
        if tdx_attest_utils_path.exists():
            tdx_attest_utils_path.unlink()

        tdx_attest_utils_data_path = root_dir_path / 'core' / 'fuzzer_gen4' / 'data' / 'tdx' / 'tdx_attest_utils.py'
        shutil.copy(tdx_attest_utils_data_path, tdx_attest_utils_path)

        with open(self.valid_data_path, 'rb') as f:
            self.valid_data = f.read()

        with open(self.testcase_path, 'wb') as f:
            f.write(self.valid_data)

        self.simics_handler.open_simics(extra_args=self.extra_args, is_asan=self.data_from_test.host_data.is_asan)

    def execute_test(self):
        add_info_message('[TdxAttestationTest] Starting execute test...')
        try:            
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            # wait for testcase to be used and removed
            testcase_used = False
            time_waited = 0
            interval = 3
            while not testcase_used:
                if not self.testcase_path.exists():
                    testcase_used = True
                    add_info_message('[TdxAttestationTest] Testcase used, continuing test')
                    break
                time.sleep(interval)
                time_waited += interval
                if time_waited >= 60:
                    add_info_message('[TdxAttestationTest] Timeout waiting for testcase to be used')
                    add_info_message('[TdxAttestationTest] Exiting loop')
                    return TestStatus.TEST_FAILED

            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[TdxAttestationTest] Exiting execute test')
                return TestStatus.TEST_FAILED

            testcase = None
            while not testcase:
                testcase = self.data_generator.get_next_test_data(orig_data=self.valid_data, verbose=False)

            with open(self.testcase_path, 'wb') as f:
                f.write(testcase)

            return TestStatus.TEST_PASSED

        except Exception as e:
            add_exception_message(f"[TdxAttestationTest] Exception in execute_test!!!\n {e}")
            return TestStatus.TEST_ERROR
