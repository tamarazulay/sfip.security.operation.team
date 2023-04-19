import os
import time
from .log_wrapper import *
from .gdb_handler import GdbHandler
from .simics_handler import SimicsHandler


class Manager(object):
    def __init__(self, is_test_full_boot ,hostname = "localhost", port = "1235"):
        self.gdb_handler = GdbHandler()
        self.simics_handler = SimicsHandler()
        self.is_test_full_boot = False
        self.is_test_bbox_flow = False
        self.is_test_fuzz_flow = False
        self.is_test_fuzz_bbox_flow = False
        self.hostname = hostname
        self.port = port
        curr_dir = os.path.dirname(os.path.realpath(__file__))
        self.simics_logs_path = os.path.join(curr_dir, "..", "..","..", "simics_logs") #todo:check if this is correct path
        print(f'WOW !!!! self.simics_logs_path=  {self.simics_logs_path}')


    def create_gdb_fuzzer_env(self):
        add_info_message(f'in Manager::create_fuzzer_env')
        # set the host name and port - host name can be provided as first parameter of the script        
        _path = os.path.join(self.simics_logs_path, 'simics.log')
        if os.path.isfile(_path) :
            os.remove(_path)
        simics_log_file_path = open(_path,'w')
        simics_log_file_path.write(f'simics_log')
        simics_log_file_path.close()
        if(self.is_test_full_boot is True):
            return

        self.simics_handler.open_simics(self.is_test_full_boot)
        if(self.is_test_full_boot):
            time.sleep(120)
            os.write(self.simics_handler.pty, "\nnew-gdb-remote cpu =\"mtl.ese.processor0.core[0][0]\" port = 1235 architecture = x86 \n".encode())
        else: 
            time.sleep(1)
            os.write(self.simics_handler.pty, "\nnew-gdb-remote cpu =\"esesbx.ese.processor0.core[0][0]\" port = 1235 architecture = x86 \n".encode())
        time.sleep(1)
    
        elf_simics_log_file_path = "../build/efw.elf"
        self.gdb_handler.connect_debugger_using_gdb(self.hostname, self.port, elf_simics_log_file_path)
    
    def close_gdb_and_simics(self):
        try:
            if(self.is_test_full_boot is False):
                add_info_message("8*close gdb and simics")
                time.sleep(4)
                os.write(self.simics_handler.pty, "\nstop \n".encode())
                self.gdb_handler.gdb_execute("delete breakpoints")
                #self.gdb_handler.events.stop.disconnect(self.gdb_handler.my_breakpoint_handler) 
                self.gdb_handler.gdb_execute("kill")
                time.sleep(10)
                
            else:
                add_info_message("8*close gdb and simics")
                os.write(self.simics_handler.pty, "\nstop \n".encode())
                time.sleep(10)
                add_info_message("q completed")

            self.simics_handler.quit_simics()
            time.sleep(4)
            add_info_message("complete close gdb and simics")
        
        except Exception as err:
            self.simics_handler.quit_simics()
            add_exception_message(f'Exception!!! - Can not close_gdb_and_simics -- {err}')    

            
    # def recovery(self):
    #     try:
    #         time.sleep(5)
    #         flowsToFuzz.clear()
    #         ult_test_list.clear()
    #         self.close_gdb_and_simics()
    #         global ignore_signal
    #         ignore_signal = True
    #         self.simics_handler = SimicsHandler.SimicsHandler()
    #         self.gdb_handler = GdbHandler()
    #         self.monitor = Monitor.Monitor() 
    #         self.create_fuzzer_env()
    #         if (self.is_test_full_boot):
    #             print('**************start_fuzzing_full_flow -> recovery')
    #             self.start_fuzzing_full_flow()
    #         else:
    #             print('**************start_fuzzing -> recovery')
    #             self.start_fuzzing()
                    
    #     except Exception as err:
    #         add_exception_message(f'Exception!!! - Can not recovery the fuzzer')