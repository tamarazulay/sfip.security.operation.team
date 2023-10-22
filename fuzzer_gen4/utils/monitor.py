import os
import re
import inspect
from .log_wrapper import *
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..", "..","..", "simics_logs")
from .coverage_feedback_utils import *

class Monitor:
    def __init__(self, ese_env = "standalone" , expected_print = [] , non_expected_prints = []): # failed to read/validate patch manifest.Aborting , FW exception!!!
        if ese_env == "standalone":
            self.ese_log = os.path.join(simics_logs_path ,"esesbx.ese.qemu.log")
        elif ese_env == "mtl":
            self.ese_log = os.path.join(simics_logs_path ,"mtl.ese.qemu.log")
        else: 
            raise Exception
        self.expected_prints = expected_print
        self.non_expected_prints = list.copy(non_expected_prints)
        self.current_line = 0
        self.coverage = Coverage_feedback_utils()

    def is_crashed(self):
        add_info_message('[Monitor:isCrashed] Checking for crash...')
        if self.look_for_string(self.non_expected_prints):
            add_info_message('[Monitor:isCrashed] Found Crash!')
            add_info_message('[Monitor:isCrashed] *** FW exception exist! ***\n')
            return True
        add_info_message('[Monitor:isCrashed] No Crash Found\n')
        return False

    def is_halt(self):
        add_info_message('[Monitor:isHalt] Checking for halt...')
        self.current_line = 0
        if self.look_for_string(self.expected_prints):
            add_info_message('[Monitor:isHalt] *** FW halt exist as expected! ***\n')
            return True
        add_info_message('[Monitor:isHalt] No Halt Found\n')
        return False

    def look_for_string(self, strings):
        with open(self.ese_log) as fp:
            x = fp.readlines()[self.current_line:]
            for line in x:
                for s in strings:
                    if re.search(s, string=line, flags=re.IGNORECASE):
                        return True
                self.current_line +=1
        return False
    
    def get_coverage(self):
        bitmap=self.coverage.get_feedback()
        return bitmap