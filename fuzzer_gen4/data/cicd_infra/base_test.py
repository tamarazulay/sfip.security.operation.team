# INTEL CONFIDENTIAL
#
# Copyright (C) 2021 Intel Corporation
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

from enum import Enum
from pathlib import Path
import traceback
from ci_utils.ci_utils_factory import get_instance
from ci_utils.ci_utils_factory import Type
from log import logger
EFW_BASE = Path(__file__).resolve().parents[2]
default_ifwi_path = EFW_BASE.joinpath("core", "build", "SPI_image.bin")

class TestRes(Enum):
    PASSED  = 0
    FAILED  = 1
    WARNING = 2
    ERROR   = 3


class base_test():

    def pre_load(self) -> TestRes:
        '''
        preparation for setup before load
        image modification
        '''
        return TestRes.PASSED

    def _pre_boot(self) -> TestRes:
        '''
        preparation for setup before boot after image loading
        setup configuration, attributes, register. 
        '''
        return TestRes.PASSED

    def _pre_test(self) -> TestRes:
        '''
        test preparation. run before test start.
        '''
        return TestRes.PASSED
    
    def _collect_error_logs(self):
        pass
    
    def _test(self)-> TestRes:
        return TestRes.PASSED

    def run(self):
        '''
        this function execute the full test flow
        '''
        try:
            self._pre_boot()
            try:
                self.ci_utils.boot()
            except:
                pass
            if self._pre_test() != TestRes.PASSED:
                logger.error('pre_test failed')
                return TestRes.ERROR
            result = self._test()
            if result != TestRes.PASSED:
                logger.fatal('test failed')
                self._collect_error_logs()
            return result
        except Exception as e: 
            logger.info(f'exception: {e}')
            traceback.print_exc()
            return TestRes.ERROR

    def __init__(self,is_simics=True, image_path=None):
        self.is_simics = is_simics
        self.image_path = image_path if image_path else default_ifwi_path
        self.ci_utils = get_instance(Type.simics)
