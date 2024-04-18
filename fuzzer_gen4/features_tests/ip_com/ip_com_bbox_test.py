from ..test_abc import *

class IpComBboxTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.ese_log_path = self.monitor.ese_log
        self.data = data
        self.max_data_size = 1000
        
    def execute_test(self):
        add_info_message('[ip_com_bbox_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[manifest_fwu_test] data from verify_docker_alive_return_container_id: {data}')
            if data == "":
                return TestStatus.TEST_ERROR

            org_data = self.get_original_data() #need this only for local bit flipping
            test_case = self.data_generator.get_next_test_data(orig_data=org_data)

            if len(test_case) > 1000:
                return TestStatus.TEST_PASSED

            formatted_data = ''.join([f'\\x{byte:02x}' for byte in test_case])
            test_case = bytes(formatted_data, 'utf-8')

            if len(test_case) == 0:
                return TestStatus.NO_MORE_TESTS

            # send the buffer
            self.black_box_utils.trigger_write_ipc_msg(test_case, delay=1)

            # check for crash...
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[ip_com_bbox_test] Exiting execute test')
                return TestStatus.TEST_FAILED

            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f'[ip_com_bbox_test] Exception in execute_test\n{err}')
            return TestStatus.TEST_ERROR

    def get_original_data(self):
        if self.data.host_data.crack_path is not None and isinstance(self.data.host_data.crack_path, list) \
                and self.data.host_data.crack_path:
                return random.choice(self.data.host_data.crack_path)
        else:
            return None
