from abc import ABC, abstractmethod
from utils.peach_setup import *
import os
import inspect
import sys
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
fuzzer_dir =  os.path.join(curr_dir, "..","..","fuzzer_gen3")
sys.path.append(fuzzer_dir)
simics_logs_path = os.path.join(curr_dir, "..","..","..",  "simics_logs")
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from utils.monitor import *
from utils.utility import *
from utils.simics_handler import SimicsHandler

class Test(ABC):
    def __init__(self, data):
        self.non_excpeted_prints = ["bbb", "FW exception!!!"]
        self.data_from_test = data
        self.ese_log = os.path.join(simics_logs_path ,"esesbx.ese.qemu.log")
        if (not os.path.exists(self.ese_log)):
            self.ese_log = os.path.join(simics_logs_path ,"mtl.ese.qemu.log")  
        self.simics_handler = SimicsHandler()
        self.delay =2
        self.smart_fuzzer_setup = None
        self.soc = None
        self.cli = None
        self.rc = None
       
    #preparation for the test
    @abstractmethod
    def pre_test(self):
        print("tama is in******************------------------------------")
        if (self.data_from_test.host_data.is_smart is True):
            try:
                self.smart_fuzzer_setup = PeachSmartFuzzer()
                ip = self.data.host_data.ip  # get Host ip 
                xml_path = self.data.host_data.xml_path
                data_model = self.data.host_data.data_model
                crack_bin = self.data.host_data.crack_path
                port = 8080               # the same port as used by the server
                username1 = self.data.host_data.host_name 
                password1 = self.data.host_data.host_password  
                seed = self.data.host_data.seed  
                iter_number = self.data.host_data.iter_number  

                print("!@111111111111111",username1,password1)
                self.cli = self.smart_fuzzer_setup.connect_and_run_service(ip=ip , username=username1, password=password1, data_model=data_model, seed=seed, iter=iter_number)
                if self.cli is None: 
                    print('error connecting')
                    exit(1)
                #self.smart_fuzzer_setup.run_exe(self.cli, data_model=data_model, ip=ip , seed= seed, iteration_number= iter_number)
                
                self.soc = self.smart_fuzzer_setup.connect_to_server(ip, port)
                print('connect_to_server done')
                xml_data =  self.smart_fuzzer_setup.send_smart_fuzzer_xml_file(xml_path)
             
            
                self.smart_fuzzer_setup.send_init_smart_fuzzer(xml_data,  self.soc)
                self.smart_fuzzer_setup.xml_path = xml_path
                self.smart_fuzzer_setup.xml_sent = True
                self.smart_fuzzer_setup.bin_path = crack_bin
                time.sleep(1)

                if self.data_from_test.host_data.strategy is not None:
                    self.smart_fuzzer_setup.send_smart_fuzzer_strategy(self.data_from_test.host_data.strategy, self.soc)
               
            except Exception as e:
                print("[pre_test] Exception:", e)
                exit(1)
            
        else:
            print("isnot smart")
        print (f'****{fuzzer_dir}****')
        _path = os.path.join(simics_logs_path, "simics.log")
        if os.path.isfile(_path):
            os.remove(_path)
        file = open(_path,'w')
        file.write(f'simics_log')
        file.close()

        self.simics_handler.open_simics("run_ideal_standalone.simics")
        time.sleep(2)
        self.simics_handler.continue_simics()
        self.simics_handler.write_message_to_simics("bp.console_string.wait-for $system.eseqconsole.con \"idle\" timeout=60")
        time.sleep(2) # waiting to idle  
        pass

    #execute the primary test
    @abstractmethod
    def execute_test(self):
        pass

    #gather data from logs and closure of the test
    @abstractmethod
    def post_test(self):
        if(self.data_from_test.host_data.is_smart is True):
            self.smart_fuzzer_setup.clean_process(self.cli, self.rc)
            if self.soc:
                self.soc.close()
            print("is smart!")
        pass

    #fuzzer - while loop pre, post and execute function
    @abstractmethod
    def run_test(self):
        pass

    def save_flow(self):
        fuzzer_log_dir =  os.path.join(fuzzer_dir, "fuzzer_logs")
        fuzz_log = f'random seed {self.data_generator.seed} \n'
        if(self.data_from_test["data"]!= ""):
            args_and_values =""
            prev_fuzzed = self.data_from_test.get("data")
            if(prev_fuzzed !="" ):
                for arg in prev_fuzzed[0].args:
                    args_and_values += ', '.join([' ' + str(arg.name) +'='+ str(arg.value_data_list)])
            fuzz_log += f'{args_and_values} +\n  '
        if not os.path.exists(f"{fuzzer_log_dir}"):
            os.mkdir(f"{fuzzer_log_dir}")
        
        now = datetime.now()
        date_path = now.strftime("%d_%m_%Y_%H_%M_%S")
        crash_folder_path = os.path.join(f"{fuzzer_log_dir}", date_path)
        os.mkdir(crash_folder_path)

        dt_string = now.strftime("crash_%d_%m_%Y_%H_%M_%S.log")
        crash_path = os.path.join(crash_folder_path, dt_string)
        with open(crash_path, 'x') as crash_file:
            crash_file.write(fuzz_log)
            
            with open(self.ese_log, "r") as ese_log:
                crash_file.write(ese_log.read())
        
        fuzzer_log = os.path.join(crash_folder_path, "fuzzer.log")
        with open(fuzzer_log, 'a'):
            shutil.copyfile('fuzzer.log', fuzzer_log)
        
        if (self.data_from_test.get("feature") == "manifest"):
            corrupted_path = os.path.join(crash_folder_path, f"corrupted.bin")
            with open(corrupted_path, 'wb+'):
                shutil.copy("corrupted.bin", corrupted_path)
        return crash_folder_path

    def flow_in_crash(self, data_from_test):
        add_info_message('flow in crash')
        self.data_from_test = data_from_test
        crash_folder_path = self.save_flow()
        send_mail_in_exception(self, crash_folder_path)
        #self.run_test()
    def rerun(self):
        self.run_test()

