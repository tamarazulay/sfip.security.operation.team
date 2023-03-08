import os
import re
import inspect
from datetime import datetime
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..", "..","..", "simics_logs")

class Monitor(object):
    def __init__(self, ese_env = "standalone" , expected_print = [] , non_expected_prints = []): # failed to read/validate patch manifest.Aborting , FW exception!!!
        if(ese_env == "standalone"):
            self.ese_log = os.path.join(simics_logs_path ,"esesbx.ese.qemu.log")
        elif (ese_env == "mtl"):
            self.ese_log = os.path.join(simics_logs_path ,"mtl.ese.qemu.log")
        else: 
            raise Exception
        self.expected_prints = expected_print
        self.non_expected_prints = list.copy(non_expected_prints)
        self.current_line = 0

    def is_crashed(self):
        print(f'in Monitor::isCrashed')
        if(self.look_for_string(self.non_expected_prints) is True):
            print(f'*** FW exception exist!!!! ***')
            return True
        return False

    def is_halt(self):
        print("is_halt?")
        self.current_line = 0
        if(self.look_for_string(self.expected_prints) is True):
            print(f'*** FW halt exist as expected! ***')
            return True
        return False

    def look_for_string(self, strings):
        with open(self.ese_log) as fp:
            x = fp.readlines()[self.current_line:]
            for line in x:
                for str in strings:
                    if(re.search(f"{str}" , string=line ,flags=re.IGNORECASE) is not None ):
                        return True
                self.current_line +=1
        return False