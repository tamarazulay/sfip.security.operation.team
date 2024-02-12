#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2023, Intel Corporation. All rights reserved.

import sys
import os
import inspect
from pathlib import Path
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from ..test_abc import *

class IpComBboxTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.monitor = Monitor(ese_env="standalone", non_expected_prints=self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log
        self.data = data

    def execute_test(self):
        add_info_message('[ip_com_bbox_test] Starting execute test...')
        try:
            add_info_message(f"{'='*30}New Test Case{'='*30}")

            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[manifest_fwu_test] data from verify_docker_alive_return_container_id: {data}')
            if data == "":
                return TestStatus.TEST_ERROR

            test_case = self.data_generator.get_next_test_data(test_gen_method=DataGenMethod.peach,
                                                                    soc=self.soc,
                                                                    smart_fuzzer=self.smart_fuzzer_setup)
            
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
