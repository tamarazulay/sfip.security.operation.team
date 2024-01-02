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

class FpfBboxTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.monitor = Monitor(ese_env="standalone", non_expected_prints=self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log

    def post_test(self):
        super().post_test()

    def pre_test(self):
        try:
            super().pre_test()
        except Exception as err:
            add_exception_message(f'[fpf_bbox_test] Exception in pre_test\n{err}')

    def execute_test(self):
        add_info_message('[fpf_bbox_test] Starting execute test...')
        try:
            while True:
                fuse_new_value = 0x61
                fuse_id = 0x4000a700

                self.black_box_utils.trigger_set_svn(fuse_id=fuse_id,
                                                     fuse_new_value=fuse_new_value,
                                                     sender="me",
                                                     delay=2)

                self.black_box_utils.trigger_get_svn(fuse_id=fuse_id,
                                                     data_type=1,
                                                     delay=2)

                if self.monitor.is_crashed():
                    data = {"feature": "fpf", "data": ""}
                    self.flow_in_crash(data)
                    add_info_message('[fpf_bbox_test] Exiting execute test')
                    return

        except Exception as err:
            add_exception_message(f'[fpf_bbox_test] Exception in execute_test\n{err}')

    def run_test(self):
        try:
            self.pre_test()
            self.execute_test()
        except Exception as e:
            add_error_message(f'[run_test] {e}')
        finally:
            self.post_test()
