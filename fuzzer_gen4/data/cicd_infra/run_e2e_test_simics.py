# INTEL CONFIDENTIAL
#
# Copyright (C) 2022 Intel Corporation
#
# This software and the related documents are Intel copyrighted materials,
# and your use of them is governed by the express license under which
# they were provided to you ("License").
# Unless the License provides otherwise, you may not use, modify, copy,
# publish, distribute, disclose or transmit this software or the related
# documents without Intel's prior written permission.
#
# This software and the related documents are provided as is,
# with no express or implied warranties,
# other than those that are expressly stated in the License.

from math import fabs
import pathlib
from pathlib import Path
import sys
import os
import cli
import time
EFW_BASE = Path(__file__).resolve().parents[1]
sys.path.append(str(EFW_BASE.joinpath('cicd','e2e_tests')))
from e2e_runner import run_test, add_required_path_to_sys_path

def main():
    add_required_path_to_sys_path(simenv.product)
    test = simenv.test
    module = simenv.test_module
    ifwi_path = simenv.bios

    testcase_path = EFW_BASE.parent / 'simics_logs' / 'testcase.bin'
    testcase_ready = testcase_path.exists()
    while testcase_ready:
        test_res = run_test(test,module,ifwi_path)
        cli.simenv.test_res = test_res.value

        # remove the testcase.bin file
        if testcase_path.exists():
            testcase_path.unlink()
            testcase_ready = False
        time.sleep(3)
        
        # wait for testcase to be ready
        time_waited = 0
        interval = 3
        while not testcase_ready:
            if testcase_path.exists():
                testcase_ready = True
                print('New testcase is ready')
                break
            time.sleep(interval)
            time_waited += interval
            if time_waited >= 60:
                print('Timeout waiting for new testcase')
                print('Exiting loop')
                break
        
    cli.global_cmds.add_data_to_script_pipe(pipe=simenv.test_res_pipe,data=simenv.test_res)
    cli.run_command('stop')


if __name__ == "__main__":
     cli.sb_create(main,"test-script-branch")