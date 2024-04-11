import os
import re
import inspect
import subprocess
import time
from .log_wrapper import *
from utils.utility import ProjectConfig
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
simics_logs_path = os.path.join(curr_dir, "..", "..","..", "simics_logs")

class Monitor:
    def __init__(self, ese_env="standalone", expected_print=["Unrecoverable Error path was taken"], non_expected_prints=["FW exception"]):
        self.ese_log = os.path.join(simics_logs_path, ProjectConfig.ese_env_to_log_file[ese_env])
        self.expected_prints = expected_print
        self.non_expected_prints = list.copy(non_expected_prints)
        self.current_line = 0
        self.last_line_number = 1

    def is_crashed(self):
        add_info_message('[Monitor:isCrashed] Checking for crash...')
        if self.look_for_string(self.non_expected_prints):
            add_info_message('[Monitor:isCrashed] Found Crash!')
            add_info_message('[Monitor:isCrashed] *** FW exception exist! ***\n')
            return True
        add_info_message('[Monitor:isCrashed] No Crash Found')
        return False

    def is_halt(self):
        add_info_message('[Monitor:isHalt] Checking for halt...')
        self.current_line = 0
        if self.look_for_string(self.expected_prints):
            add_info_message('[Monitor:isHalt] *** FW halt exist as expected! ***\n')
            return True
        add_info_message('[Monitor:isHalt] No Halt Found')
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

    def read_log(self, requested_string):
        '''
        read the last number of lines that haven't been read
        return a list of lines were found with the requested string 
        give it 3 tries
        '''
        # Use the 'tail' command to read from the last read line to the end of the log file
        found_lines = []
        tail_process = subprocess.Popen(['tail', '-n', '+' + str(self.last_line_number), self.ese_log], stdout=subprocess.PIPE)
        tail_output = tail_process.communicate()[0].decode().splitlines()

        new_lines = len(tail_output)
        if  new_lines == 0:
            tail_process.stdout.close()
            tail_process.kill()
            tail_process = subprocess.Popen(['tail', '-n', str(10), self.ese_log], stdout=subprocess.PIPE)
            tail_output = tail_process.communicate()[0].decode().splitlines()
        
        # Update the last line number
        new_last_number =  self.last_line_number + new_lines
        if new_last_number > self.last_line_number:
            self.last_line_number = new_last_number
            self.last_lines_numbers.append(self.last_line_number)
        
        # Process the new lines
        for line in tail_output:
            if requested_string in line:
                found_lines.append((line))
        tail_process.stdout.close()
        tail_process.kill()
        return found_lines
    
    
    def wait_for_log(self, requested_string, expected_num_of_strings = 1, timeout = 30):
        start_time = time.time()
        self.last_lines_numbers = []
        
        while True:
            elapsed_time = time.time() - start_time
            if elapsed_time >= timeout:
                add_info_message("[wait_for_log] Timeout reached. Exiting.")
                break

            found_lines = self.read_log(requested_string)
            if len(found_lines) >= expected_num_of_strings:
                add_info_message(f"[wait_for_log] Found expected string - {requested_string}")
                self.last_line_number = 1
                return True
            else:
                time.sleep(1)  # Wait for 1 second before retrying
        
        self.last_line_number = 1
        add_info_message(f'[wait_for_log] Last Lines: {self.last_lines_numbers}')
        return False
