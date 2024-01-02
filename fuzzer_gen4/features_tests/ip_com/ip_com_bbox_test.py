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

    def post_test(self):
        super().post_test()

    def pre_test(self):
        try:
            super().pre_test()

        except Exception as err:
            add_exception_message(f'[ip_com_bbox_test] Exception in pre_test\n{err}')

    def execute_test(self):
        add_info_message('[ip_com_bbox_test] Starting execute test...')
        try:
            while True:
                add_info_message(f"{'='*30}New Test Case{'='*30}")
                
                # fuzz the buffer
                test_case = self.data_generator.get_next_test_data(test_gen_method=DataGenMethod.peach,
                                                                        soc=self.soc,
                                                                        smart_fuzzer=self.smart_fuzzer_setup)

                if len(test_case) == 0:
                    add_info_message('[ip_com_bbox_test] No more testcases')
                    add_info_message('[ip_com_bbox_test] Exiting execute test')
                    return
                add_info_message(f'---- the len of test is {len(test_case)}-------')
                # send the buffer
                self.black_box_utils.trigger_write_ipc_msg(test_case, delay=1)

                # check for crash...
                if self.monitor.is_crashed():
                    self.flow_in_crash(self.data_from_test)
                    add_info_message('[ip_com_bbox_test] Exiting execute test')
                    return
                
                if self.data.host_data.is_feedback:
                    bitmap = self.coverage.get_feedback()
                    self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)

        except Exception as err:
            add_exception_message(f'[ip_com_bbox_test] Exception in execute_test\n{err}')

    def run_test(self):
        try:
            self.pre_test()
            self.execute_test()
        except Exception as e:
            add_error_message(f'[run_test] {e}')
        finally:
            self.post_test()
