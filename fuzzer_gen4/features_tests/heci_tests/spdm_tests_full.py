import array
from ..test_abc import *
sys.path.append(os.path.join(curr_dir,'../../fw/tests/heci_e2e'))
sys.path.append(os.path.join(curr_dir,'../../../core_ext/tests/utils/spdm_msrmnt'))
try:
    from ese_heci_exerciser.heci_exerciser import HECIExerciser, HeciAux, FwNotReadyException
    from spdm_msrmnt_tcp import TcpServer
except Exception as err:
    pass

SPDM_MSRMNT_HECI_CLIENT_ID = 2
SIZE_1K = 1024
SPDM_MSRMNT_HECI_MTU = 4 * SIZE_1K
SPDM_MSRMNT_DEFAULT_HECI_HOST_ID = 7
SPDM_MSRMNT_LOCAL_HOST = '127.0.0.1'
SPDM_MSRMNT_DEFAULT_PORT_ID = 2323
INDEX_ARR = [96, 99, 100, 101, 102]
SPDM_EMU_PATH = os.path.join(curr_dir,"../../../core_ext/tests/utils/spdm_msrmnt/spdm_requester_emu")

class Spdm_messages(Enum):
    get_version = 1
    get_capabilities = 2
    negotiate_algotithms = 3
    get_measurements = 4
    get_measurements_signed = 5
    get_digest = 6
    get_certificate = 7 

def run_spdm_emu_app(spdm_emu_path, args):
    return subprocess.Popen(args=f"{spdm_emu_path} {args}",shell=True)

class SpdmFullFlowTests(AbstractTestClass):
    
    def __init__(self, data) -> None:
        super().__init__(data)
        self.ese_log_path = self.monitor.ese_log
        self.SpdmFlow = None
        self.run_spdm_emu = False
        
        SPDM_REQUEST_CODE_GET_VERSION= [0x10,0x84, 0x0, 0x0]
        SPDM_REQUEST_CODE_GET_CAPABILITIES = [0x12, 0xE1, 0x00, 0x00, 0x00, 0x11, 0x00, 0x00, 0xC6, 0xF3, 0x02, 0x00, 0x00, 0x10, 0x00, 0x0, 0x0, 0x10, 0x0, 0x0]
        SPDM_REQUEST_CODE_NEGOTIATE_ALGORITHMS = [0x12, 0xe3, 0x1,0x0, 0x24, 0x0, 0x1, 0x0, 0x80, 0x0, 0x0, 0x0, 0x2, 0x0, 0x0, 0x0, 0x0, 0x0,0x0, 0x0, 0x0, 0x0,0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x0, 0x4, 0x20, 0x80, 0x0]
        SPDM_REQUEST_CODE_GET_MEASUREMENTS = [0x12, 0xE0, 0x0,0xFF]
        SPDM_REQUEST_CODE_GET_MEASUREMENTS_SIGNED = [0x12,0xe0,0x01,0xff,0x62,0xa6,0x18,0xe5,0xe6,0x23,0xfb,0x06,0x4c,0xb0,0x07,0xea,0xf1,0x6d,0x69,0xb4,0x4c,0xa3,0x0b,0xf7,0x28,0x56,0xad,0x86,0x09,0x62,0x5e,0x97,0xa0,0x80,0x42,0x8d,0x00]
        SPDM_REQUEST_CODE_GET_DIGEST = [0x12, 0x81, 0x0, 0x0]
        SPDM_REQUEST_CODE_GET_CERTIFICATE = [0x12,0x82,0x0,0x0,0x0,0x0,0x0,0x4]

        self.spdm_messages_to_fuzz_signed = {
        Spdm_messages.get_version                    : SPDM_REQUEST_CODE_GET_VERSION, 
        Spdm_messages.get_capabilities               : SPDM_REQUEST_CODE_GET_CAPABILITIES,
        Spdm_messages.negotiate_algotithms           : SPDM_REQUEST_CODE_NEGOTIATE_ALGORITHMS,
        Spdm_messages.get_digest                     : SPDM_REQUEST_CODE_GET_DIGEST,
        Spdm_messages.get_certificate                : SPDM_REQUEST_CODE_GET_CERTIFICATE,
        Spdm_messages.get_measurements_signed        : SPDM_REQUEST_CODE_GET_MEASUREMENTS_SIGNED
        }
        self.spdm_messages_to_fuzz_unsigned = {
        Spdm_messages.get_version                    : SPDM_REQUEST_CODE_GET_VERSION, 
        Spdm_messages.get_capabilities               : SPDM_REQUEST_CODE_GET_CAPABILITIES,
        Spdm_messages.negotiate_algotithms           : SPDM_REQUEST_CODE_NEGOTIATE_ALGORITHMS,
        Spdm_messages.get_measurements               : SPDM_REQUEST_CODE_GET_MEASUREMENTS,
        }
        self.messages_to_fuzz = [Spdm_messages.get_version]
        self.flow_to_fuzz = self.spdm_messages_to_fuzz_unsigned

    def pre_test(self):
        
        if(self.run_spdm_emu):
            os.chmod(SPDM_EMU_PATH, 0o755)

        file_list = ['simics_tcp_server.py', 'simics_tcp_structures.py', 'simics-tcp-server.simics']
        source_path = root_dir / 'core' / 'fuzzer_gen4' / 'data' / 'heci'
        destination_path = root_dir / 'simics_logs'
        for file_name in file_list:
            source_file = source_path / file_name
            destination_file = destination_path / file_name
            shutil.copy(source_file, destination_file)
        self.change_port_for_tcp_connection(path=source_path / 'simics-tcp-server.simics' ,  new_port= self.single_port)

        super().pre_test()
        self.simics_handler.open_simics(port=self.single_port)
        time.sleep(30)
        self.simics_handler.write_message_to_simics("run-command-file ./simics-tcp-server.simics")
        self.simics_handler.write_message_to_simics("run-command-file ../core/fw/tests/heci_e2e/exerciser_cfg.simics")

        time.sleep(3)
        self.simics_handler.write_message_to_simics("c", delay=90)
        add_info_message(" spdm flow init:")

        self.SpdmFlow = SpdmFlow(self.data_generator)
        add_info_message(" spdm SpdmHeciExerciser init:")
        
        self.SpdmFlow.heci_exe = SpdmHeciExerciser(new_port = self.single_port)
        add_info_message(" completed pre test6!")
        if(self.run_spdm_emu):
            self.SpdmFlow.spdm_setup(SPDM_EMU_PATH)

    def change_port_for_tcp_connection(self, path, new_port):

    # Set the path to your simics file and the new port number
        simics_file_path = path

        # Read the .simics file
        with open(simics_file_path, 'r') as file:
            file_content = file.read()

        # Define a regular expression pattern to find the port number line
        # This is assuming the line looks something like "port_number = xxxx;"
        # You will need to adjust the pattern based on the actual content of your file
        port_pattern = re.compile(r'(port\s*=\s*)\d+')
        # Replace the existing port number with the new port number
        modified_content = port_pattern.sub(r'\g<1>{}'.format(new_port), file_content)

        # Write the modified content back to the file (or to a new file if preferred)
        with open(simics_file_path, 'w') as file:
            file.write(modified_content)
        print("complete change")


    def execute_test(self):
        add_info_message('[spdm_Test] Starting execute SPDM test...')
        try:            
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[spdm_Test] data from verify_docker_alive_return_container_id: {data}')
            if data == "":
                return TestStatus.TEST_ERROR
            
            message = random.choice(self.messages_to_fuzz) 
            add_info_message(f'[spdm_Test] going to fuzz the spdm message = {Spdm_messages(message).name}')

            self.SpdmFlow.spdm_run(flow_to_fuzz =self.flow_to_fuzz,message_to_fuzz= message, useSpdmEmu= self.run_spdm_emu)

            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[heci_Test] Exiting execute test')
                return TestStatus.TEST_FAILED

            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[heci_Test] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

def construct_heci_message(payload_size=0):
        class HeciMsg(ctypes.Union):
            class BITS(ctypes.LittleEndianStructure):
                _pack_ = 1
                _fields_ = [
                    ('payload', payload_size * ctypes.c_uint8),
                ]
            _anonymous_ = ('s',)
            _fields_ = [('s', BITS), ('val', ctypes.c_uint8 * ctypes.sizeof(BITS))]

        return HeciMsg()

class SpdmHeciExerciser(HECIExerciser):
    
    def __init__(self, new_port = 1235) -> None:
        print("gggggggggggggggggggggggggggggg")
        args = { "dram_space" :"$system.mb.south.ese.uma_dram_space",
                "heci_dev_port": "$system.mb.south.host_ese_heci_f0->self_port",
                "processor": "$system.mb.south.ese.processor0.core[0][0]",
                "router": "$system.mb.south.gpsb_router",
                "host": "127.0.0.1",
                "port" : new_port }
        super().__init__(True, True, arguments = args)        
    
    def send(self, req_msg, host_id = SPDM_MSRMNT_DEFAULT_HECI_HOST_ID):
        self.send_msg(req_msg, SPDM_MSRMNT_HECI_CLIENT_ID, host_id)

    def receive(self, resp_size):
        heci_msg = HeciAux.construct_heci_message(type(construct_heci_message(resp_size)))
        return self.receive_msg(heci_msg)
   
class SpdmFlow:

    def __init__(self, data_gen):
        self.tcp_server = None
        self.heci_exe = None
        self.spdm_emu_process = None
        self.data_gen = data_gen

    def spdm_run(self, flow_to_fuzz, message_to_fuzz, useSpdmEmu = False, heci_host_id = SPDM_MSRMNT_DEFAULT_HECI_HOST_ID):

        if(useSpdmEmu):
            spdm_req = self.tcp_server.receive_msg(SPDM_MSRMNT_HECI_MTU)
            add_info_message(f"msg : {spdm_req}")
            print(type(spdm_req))
            if not spdm_req:
                add_info_message('spdm_msrmnt_utils: new request is not received, break loop')
                return
            add_info_message("1")
            self.heci_exe.send(self.convert_req_to_heci_msg(spdm_req), heci_host_id)
            add_info_message("2")
            response = self.heci_exe.receive(SPDM_MSRMNT_HECI_MTU)
            add_info_message("3")
            self.tcp_server.send_msg(bytes(response.payload.val[:response.header.length]))
            add_info_message("4")
        else:
            for req_name, spdm_req_data in flow_to_fuzz.items():
                add_info_message(f"[SPDM TESTS] Going to send heci message => {req_name.name}")
                full_msg = self.convert_req_to_heci_msg(bytes(spdm_req_data))
                
                if(req_name == message_to_fuzz):
                    corrupted = self.data_gen.get_next_test_data(orig_data = bytes(full_msg.val))
                    add_info_message('after bit flipping:')
                    add_info_message(corrupted)
                    full_msg.val = (ctypes.c_uint8 * ctypes.sizeof(full_msg))(*corrupted)
                self.heci_exe.send(full_msg, heci_host_id)
                add_info_message("[SPDM TESTS] Complete send heci message")

                response = self.heci_exe.receive(SPDM_MSRMNT_HECI_MTU)
                add_info_message("[SPDM TESTS] Complete receive heci message")
    
    def spdm_setup(self, spdm_emu_path, args = '', port_id = SPDM_MSRMNT_DEFAULT_PORT_ID, host = SPDM_MSRMNT_LOCAL_HOST):
        add_info_message('[SPDM] spdm setup')
        
        self.tcp_server = TcpServer(host, port_id)
        self.tcp_server.start_tcp_server()
        #args = f'--auth_opt NO_OPS --meas_op 255_unsign'
        args = f'--meas_op 255_sign'
        self.spdm_emu_process = run_spdm_emu_app(spdm_emu_path, args)

        if self.tcp_server.wait_for_tcp_connection() is False:
            add_error_message('spdm_msrmnt_utils: tcp connect failure')
            exit(1)
        add_info_message("[SPDM] Spdm emu app is connected")
        
        return True

    def convert_req_to_heci_msg(self, request):
        data_array = array.array('B', request)
        c_uint8_array = (ctypes.c_uint8 * len(data_array)).from_buffer(data_array)
        payload = construct_heci_message(len(data_array))
        payload.val = c_uint8_array
        return payload

    
