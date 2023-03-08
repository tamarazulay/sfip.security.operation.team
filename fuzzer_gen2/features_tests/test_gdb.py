import copy
from .test_abc import *
import sys
import inspect
import time
import os
import threading
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))

sys.path.insert(0, curr_dir)
from utils.monitor import *
from utils.data_generator import *
from utils.log_wrapper import *
from utils.utility import FlowToFuzz, Argument
from utils.gdb_handler import GdbHandler
from utils.simics_handler import SimicsHandler
import ctypes
import gdb

FW_TESTER_HANDLER_FUNCTION = "tester_ev_hdlr_sys_init"


class TestGdb(Test):
    def __init__(self, data, flow_to_fuzz, is_full_flow, current_flow_to_fuzz) -> None:
        self.is_the_first_boot = False
        self.is_full_flow = is_full_flow
        self.ult_test_list = []
        self.prev_fuzzed = []
        self.current_feature = ""   #current feature to fuzz i.e. img_layout
        self.current_flow_to_fuzz = current_flow_to_fuzz
        self.data_generator = Data_generator()
        #self.simics_handler = SimicsHandler() decleare in abc
        self.gdb_handler = GdbHandler()
        self.non_excpeted_prints = ["bbb", "FW exception!!!"]
        self.is_timer_running = False
        self.is_interrupted = False
        self.monitor = Monitor(ese_env="standalone", non_expected_prints = self.non_excpeted_prints)
        self.is_last_arg_hit = False
        self.backup_flowToFuzz_list = copy.deepcopy(flow_to_fuzz)
        #verify flow to fuzz has values in case is_full_flow is false we are in ULT TESTS flows
        #else we are in Full flow and we can fuzz from first boot
        for x in flow_to_fuzz:
            print(x.flow_name)
        print(f'--------{self.is_full_flow }-------------------')
        if len(flow_to_fuzz):
            self.flowToFuzz_list = copy.deepcopy(flow_to_fuzz)
            self.current_feature = self.flowToFuzz_list[0].feature
            if self.is_full_flow is False:
                for flow in flow_to_fuzz:
                    self.ult_test_list.append(flow.ult_name)
                self.is_the_first_boot = True
            else:
                self.is_the_first_boot = False

        else:
            self.flowToFuzz_list = []

        #simics logs
        curr_dir = os.path.dirname(os.path.realpath(__file__))
        self.simics_logs_path = os.path.join(curr_dir, "..", "..","..", "simics_logs") #todo:check if this is correct path
        self.elf_file_path = os.path.join(curr_dir, "..", "..", "build", "efw.elf")
        print(f'WOW !!!! self.simics_logs_path=  {self.simics_logs_path}')


    def create_gdb_fuzzer_env(self):
        add_info_message(f'in create_gdb_fuzzer_env')
        # set the host name and port - host name can be provided as first parameter of the script        
        _path = os.path.join(self.simics_logs_path, 'simics.log')
        if os.path.isfile(_path) :
            os.remove(_path)
        simics_log_file_path = open(_path,'w')
        simics_log_file_path.write(f'simics_log')
        simics_log_file_path.close()

        script = "run_mtl_m.simics" if self.is_full_flow else "run_ideal_standalone.simics"
        self.simics_handler.open_simics(script)

        if(self.is_full_flow):
            command = "\nnew-gdb-remote cpu =\"mtl.ese.processor0.core[0][0]\" port = 1235 architecture = x86 \n".encode()
            time.sleep(140)
        else: 
            time.sleep(1)
            print(f'SAPIR !@# ')
            command = "\nnew-gdb-remote cpu =\"esesbx.ese.processor0.core[0][0]\" port = 1235 architecture = x86 \n".encode()
            
        os.write(self.simics_handler.pty, command)
        time.sleep(1)
    
        self.gdb_handler.connect_debugger_using_gdb(efw_elf = self.elf_file_path)
    
    def close_gdb_and_simics(self):
        try:
            add_info_message(f'close gdb and simics - full flow: {self.is_full_flow}')
            if not self.is_full_flow:
                add_info_message("close gdb and simics")
                time.sleep(4)
                os.write(self.simics_handler.pty, "\nstop \n".encode())
                self.gdb_handler.gdb_execute("delete breakpoints")
                #self.gdb_handler.events.stop.disconnect(self.gdb_handler.my_breakpoint_handler) Todo: verify we dont actually need to disconnect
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

            
    def recovery(self):
        try:
            time.sleep(5)
            self.flowToFuzz_list.clear()
            self.ult_test_list.clear()
            self.close_gdb_and_simics()
            self.is_timer_running = False

            # maybe we need to recall to test.pre_test and run?

            self.simics_handler = SimicsHandler()
            self.gdb_handler = GdbHandler()
            self.monitor.current_line = 0
            self.create_gdb_fuzzer_env()
            time.sleep(2)
            gdb.events.stop.connect(self.my_breakpoint_handler) 
            #gdb.events.cont.connect(self.breakpoint_handler_in_con) 
            self.run_test()
                    
        except Exception as err:
            add_exception_message(f'Exception!!! - Can not recovery the fuzzer --- {err}')
    
    
    def post_test(self):
        return super().post_test()


    def pre_test(self):
        return super().pre_test()
    

    def execute_test(self):
        return super().execute_test()

    def run_test(self):
        try:

            add_info_message('in run_test of test gdb')
            add_info_message('in :start_fuzzing')
            i = 0
            while True:
                add_info_message(f'In while: run true i={i}')
                i+=1
                if len(self.flowToFuzz_list) > 0 :
                    if self.is_last_arg_hit :
                        self.flowToFuzz_list.pop(0)
                        self.is_last_arg_hit = False
                    if len(self.flowToFuzz_list) == 0 :
                        add_info_message('%%%%%%%%%%%%%%%%%%flow to fuzz is zero!%%%%%%%%%%%%%%%%%%%%%%%%%%%')
                        self.flowToFuzz_list =  copy.deepcopy(self.backup_flowToFuzz_list)
                        for x in self.flowToFuzz_list:
                            add_info_message(x.flow_name)
                        add_info_message(f'%%%%%%%%%%%%%%%%%%{str(self.flowToFuzz_list[0])}%%%%%%%%%%%%%%%%%%%%%%%%%%%')

                    add_info_message(f'Setting bk according to the first element in flows to fuzz list:{self.flowToFuzz_list[0].flow_name}')
                    self.gdb_handler.gdb_set_breakpoint([self.flowToFuzz_list[0].flow_name])
                    add_info_message(f'Bk in {self.flowToFuzz_list[0].flow_name} is set')
                
                self.current_flow_to_fuzz = f"{self.flowToFuzz_list[0].flow_name}"
                add_info_message(f'\n\n the current flow to fuzz is {self.current_flow_to_fuzz}')
                self.gdb_handler.gdb_continue()
                add_info_message(f'\n\n after gdb continue')
                if( self.is_interrupted ==True):
                    return
                if(self.gdb_handler.is_breakpoint_hit):
                    add_info_message('checking crash?hit')           

                    if (self.monitor.is_crashed() == True):
                        add_info_message(f'crashed -**********{str(self.prev_fuzzed[0])} *********************************')
                        data = {"feature":"gdb", "data":self.prev_fuzzed}
                        self.close_gdb_and_simics()
                        self.flow_in_crash(data)
                        return
                    add_info_message('hit!!!!')
                        
                    for arg in self.flowToFuzz_list[0].args:
                        if(arg.is_fuzzed == True):
                            add_info_message('Return to the old data')
                            add_info_message(f'{arg.old_value}-Return to the old data')

                            arg.value_data_list[0]["value"] = arg.old_value
                    
                if i == 60:
                    self.close_gdb_and_simics()
                    return #self.simics_handler.quit_simics()
                       
        except Exception as err:
            if(self.is_full_flow is True and self.is_interrupted is True):
                return
            add_exception_message(f'Exception!!! - Can not start the fuzzer \n {err}') 

    def start_timer(self):
        print('-----------------------------------')
        now = datetime.now()
        dt_string = now.strftime("%d/%m/%Y %H:%M:%S")
        add_info_message(f'start fuzzing date: {dt_string}')	
        t = threading.Timer(60.0, self.timeout_handler)
        t.start()   
        self.is_timer_running = True

    def timeout_handler(self):
        add_info_message('Timpout handler ***************************************>>>>')
        now = datetime.now()
        add_info_message('-----------------------------------')
        dt_string = now.strftime("%d/%m/%Y %H:%M:%S")
        add_info_message(f'stop fuzzing date: {dt_string}')		
        self.is_interrupted = True
        self.is_timer_running = False

        if(self.monitor.is_crashed()):
            data = {"feature":"gdb", "data":self.prev_fuzzed[0]}
            self.close_gdb_and_simics()
            self.flow_in_crash(data)
        else:
            add_info_message("no crash going to kill your simics")
            self.close_gdb_and_simics()
            add_info_message("closed")

            self.rerun()

    def handle_ult_tester_infra(self):
        self.gdb_handler.gdb_execute ('set g_primary_usages[0].configurable = 1')
        self.gdb_handler.gdb_execute ('set g_primary_usages[1].configurable = 1')
        self.gdb_handler.gdb_execute ('set g_primary_usages[2].configurable = 1')
        self.gdb_handler.gdb_execute ('set g_primary_usages[3].configurable = 1')
        self.gdb_handler.gdb_execute ('set g_primary_usages[4].configurable = 1')
        self.gdb_handler.gdb_execute ('set g_test_ind = 0')

    def handle_ult_test(self,event, flow_to_fuzz):
        add_info_message('handle_ult_test')
        add_info_message(f'{event.breakpoint.location}, {flow_to_fuzz.ult_name}, {self.current_flow_to_fuzz}, {flow_to_fuzz.flow_name} ')
        #in case we stop in ULT test BP, but we want other ult_test to run 
        if(event.breakpoint.location != flow_to_fuzz.ult_name and self.current_flow_to_fuzz==flow_to_fuzz.flow_name ) :
            self.gdb_handler.gdb_execute('set g_fuzz_loop_in_test = 0')
            return 
        else:
            self.is_the_first_boot = False #no fuzzing at first boot
            self.gdb_handler.gdb_execute('set g_fuzz_loop_in_test = 1')

    def handle_fuzz_mode_in_tester_infra(self):
        print('fffffffffffffffffffffffffffffffffffffffffffff')
        self.gdb_handler.gdb_execute('bt')
        self.gdb_handler.gdb_execute(f'set g_fuzz_loop_in_test=1')
        self.gdb_handler.gdb_execute(f'set g_fuzz_endless_loop=1')
        
        add_info_message(f'set g_fuzz_test_feature="{self.current_feature}"')
        self.gdb_handler.gdb_execute(f'set g_fuzz_test_feature="{self.current_feature}"')
    
    def breakpoint_handler_in_con(self,event):
        
        if (isinstance(event, gdb.ContinueEvent)):
                add_info_message(f"continue event")

    def my_breakpoint_handler(self, event):
        try: 
            if isinstance(event, gdb.StopEvent):
                if(isinstance(event, gdb.BreakpointEvent)):
                    add_info_message(f"{event.breakpoint.location}")
                if (isinstance(event, gdb.BreakpointEvent)):
                        if(event.breakpoint.location == ""):
                            add_info_message('stop event in break point handler')
                else: 
                    if(self.is_full_flow is True and self.is_timer_running is True):
                        self.is_stop_event = True
                        self.gdb_handler.gdb_execute("delete breakpoints")
                        gdb.events.stop.disconnect(self.my_breakpoint_handler) 
                        #gdb.events.cont.disconnect(self.breakpoint_handler_in_con) 
                        add_info_message("going to kill simics from handler")
                        self.gdb_handler.gdb_execute('kill')
                    return
                
            if (isinstance(event, gdb.BreakpointEvent)):
                add_info_message(f"[breakpoint_handler] the event location is {event.breakpoint.location}\n {self.current_flow_to_fuzz}**")
                self.current_event = event
            add_info_message(str(self.ult_test_list))
            if (event.breakpoint.location in self.ult_test_list):  
                add_info_message(f"in ult bk {str(self.ult_test_list)}")
                self.handle_ult_test(event, self.flowToFuzz_list[0])    #flowToFuzz[0] -> current flow we want to fuzz

            elif event.breakpoint.location == "tester_init":
                self.handle_ult_tester_infra()

            #telling FW Ult that we are in Fuzz mode
            elif event.breakpoint.location == FW_TESTER_HANDLER_FUNCTION:
                if(self.is_the_first_boot == True):
                    add_info_message("In FW_TESTER_HANDLER_FUNCTION")
                    self.handle_fuzz_mode_in_tester_infra()
            
            elif event.breakpoint.location == f"{self.current_flow_to_fuzz}":
                add_info_message(f'self.is_the_first_boot {self.is_the_first_boot}')
                if(self.current_flow_to_fuzz == event.breakpoint.location): # check if we want to fuzz this flow
                    if(self.is_full_flow and self.is_timer_running is False):
                        add_info_message('starting timer :)')
                        self.start_timer()
                        
                    if(self.is_full_flow is False and self.is_the_first_boot):
                        add_info_message('first boot - we are not changing the data')
                        return
                    add_info_message(f'Current flow to Fuzz: {self.current_flow_to_fuzz}')             
                    add_info_message('checking crash?')           
                    if(self.monitor.is_crashed()):
                        data = {"feature":"gdb", "data":self.prev_fuzzed}
                        self.close_gdb_and_simics()
                        self.flow_in_crash(data)
                        return
                    add_info_message(f' the dynamic data is: {self.flowToFuzz_list[0].dynamic_data}' )
                    
                    if(len(self.flowToFuzz_list[0].args) == 0): # in first time
                        add_info_message(f'in first time {self.flowToFuzz_list[0].dynamic_data, self.flowToFuzz_list[0].fuzz_varriable, self.flowToFuzz_list[0].is_fuzz_parameters}')
                        function_params_data = self.gdb_handler.gdb_get_function_parameters_data(self.flowToFuzz_list[0].dynamic_data, self.flowToFuzz_list[0].fuzz_varriable, self.flowToFuzz_list[0].is_fuzz_parameters)
                        add_info_message(f'complete - gdb_get_function_parameters_data')
                        if(function_params_data is None):
                            raise_exit_code()
                        add_info_message(f'size of args {len(function_params_data)}')
                        self.flowToFuzz_list[0].args = function_params_data
                        for arg in self.flowToFuzz_list[0].args :
                            add_info_message(f'*****!!!!!!!!!*****{str(arg.name) }  is fuzzed:  {arg.is_fuzzed}   len is  {len(arg.value_data_list)}********')
                       
                    else:   #NOT FIRST RUN - ACTUALLY FUZZING NOW
                        # for arg in self.flowToFuzz_list[0].args:
                        #     if(arg.is_fuzzed == True):
                        #         add_info_message('Return to the old data')
                        #         add_info_message(f'{arg.old_value}-Return to the old data')

                        #         arg.value_data_list[0]["value"] = arg.old_value
                        #         add_info_message(f'{arg.value_data_list[0]["value"]}-is the old data?')
                        # for arg in self.gdb_handler.args_list :
                        #      temp_arg_list ={"is_fuzzed":arg.is_fuzzed,"old_value":arg.value_data_list}

                        # temp_arg_list = self.gdb_handler.args_list.copy()   #copy.deepcopy(self.gdb_handler.args_list) 
                                                   
                        # for idx,arg in enumerate(temp_arg_list):
                        #     self.flowToFuzz_list[0].args[idx].is_fuzzed = arg.is_fuzzed
                        #     if(arg.is_fuzzed == True):
                        #         self.flowToFuzz_list[0].args[idx].old_value = arg.old_value
                        tamar = self.gdb_handler.gdb_get_function_parameters_data(self.flowToFuzz_list[0].dynamic_data, self.flowToFuzz_list[0].fuzz_varriable, self.flowToFuzz_list[0].is_fuzz_parameters)
                        for arg in tamar:
                            add_info_message(f'*****!!!!!!!tamar!!*****{str(arg.name) }  is fuzzed:  {arg.is_fuzzed}   len is  {len(arg.value_data_list)}********')
                       
                        # function_params_data = self.flowToFuzz_list[0].args   #  ----- what is this mean?
                        
                    if (len(self.ult_test_list) == 0):        #if not ult test (so its full flow)
                        
                        arg = Random.rng.choice(self.flowToFuzz_list[0].args)   #IDAN TRY !!!!!! self.rng.choice(self.flowToFuzz_list[0].args)
                        add_info_message(arg)
                        self.fuzz_argument_in_function(arg)
                        add_info_message("????????????DDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDD")
                        return
                    else:
                        number_of_args = 1
                        for arg in self.flowToFuzz_list[0].args :
                            add_info_message(f'*****$$$$$$$$$*****{len(self.flowToFuzz_list[0].args)}********')
                            
                            add_info_message(f'*****$$$$$$$$$*****{str(arg.name) }  is fuzzed:  {arg.is_fuzzed} len is  {len(arg.value_data_list)}********')
                            if(arg.is_fuzzed == False ):
                                arg.old_value = arg.value_data_list[0]["value"]

                                self.fuzz_argument_in_function(arg)
                                add_info_message("after the else?????? bye")
                                if(len(self.flowToFuzz_list[0].args) == number_of_args):
                                    self.is_last_arg_hit = True
                                    self.gdb_handler.gdb_execute(f'set g_fuzz_loop_in_test=0')
                                return

                            number_of_args+=1
                            add_info_message(f'finish number_of_args ++ ')

        except Exception as e:
            add_error_message(f'there has been an issue with handler \n{e}')
            raise Exception(e)

    def fuzz_argument_in_function(self, arg):
        arg.old_value = arg.value_data_list[0]["value"]
        add_info_message(f'in fuzz_argument_in_function old value is {arg.old_value}')

        for idx in range(len(arg.value_data_list)):
            if((bool(Random.rng.getrandbits(1)) == True )or len(arg.value_data_list)==1 ):
                if( type(arg.value_data_list[idx]["value"]) is list):
                    val = arg.value_data_list[idx]["value"]
                elif(arg.value_data_list[idx]["size"] == 4):
                    val  = ctypes.c_uint32(int(arg.value_data_list[idx]["value"]))
                elif(arg.value_data_list[idx]["size"] == 1):
                    val  = ctypes.c_uint8(int(arg.value_data_list[idx]["value"]))
                elif(arg.value_data_list[idx]["size"] == 2):
                    val  = ctypes.c_uint16(int(arg.value_data_list[idx]["value"]))
                else:
                    val  = ctypes.c_uint64(int(arg.value_data_list[idx]["value"]))
                                    
                val_in_bytes = bytes(val)
                                    
                new_value =  self.data_generator.bit_flipping(val_in_bytes) 
                if( type(arg.value_data_list[idx]["value"]) is list):
                    new_value_decoded = new_value
                else:
                    new_value_decoded = int.from_bytes(new_value, 'little')
                # testssssssssssssssssssssssssssssssssssssss
                if(arg.name == "header_marker"):
                    new_value_decoded = 0
                arg.value_data_list[idx]["value"] = new_value_decoded
        arg.is_fuzzed = True
        add_info_message(f'in fuzz_argument_in_function old value is: {arg.old_value}')
                            
        self.gdb_handler.gdb_change_function_parameters(arg)  
        add_info_message(f'finish gdb_change_function_parameters')
        
        #copy the old fuzzed data for logging in case of exception
        self.prev_fuzzed.clear()
        function_data = FlowToFuzz(self.flowToFuzz_list[0].flow_name)
        function_data.storeArgs(self.flowToFuzz_list[0].args)
        self.prev_fuzzed.append(function_data)
        add_info_message('--------????----------')       
        add_info_message(f'{str(self.prev_fuzzed)}')             
        self.gdb_handler.gdb_execute("bt")
        self.gdb_handler.is_breakpoint_hit = True
        
