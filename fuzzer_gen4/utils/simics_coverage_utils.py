
from .simics_handler import *
from .log_wrapper import *
import os

curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..","..","..", "simics_logs")


class simics_coverage_utils(object):
    def __init__(self) -> None:
        self.simics_handler = SimicsHandler()
        self.load_script = False


    def afl_start(self):
        self.simics_handler.stop_simics()
        if not self.load_script:
            self.simics_handler.write_message_to_simics("run-python-file filename = /workspace/core/fuzzer_gen4/utils/simics_scripts/afl.py", delay=2)
            self.load_script = True
        self.simics_handler.write_message_to_simics("afl_start cpu_name=esesbx.ese.processor0.core[0][0]", delay=2)
        self.simics_handler.continue_simics()


    def get_feedback(self):
        self.simics_handler.stop_simics()
        self.simics_handler.write_message_to_simics("afl_end file_name = afl_coverage.bin cpu_name=esesbx.ese.processor0.core[0][0]", delay=2)
        self.simics_handler.continue_simics()
        with open(os.path.join(simics_logs_path,"afl_coverage.bin"),"rb") as f:
            return f.read()
