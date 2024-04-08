print('tamar')
from ..test_abc import *
sys.path.append(os.path.join(curr_dir,'../../fw/tests/heci_e2e'))
from ese_heci_exerciser.heci_exerciser import HECIExerciser, HeciAux, FwNotReadyException

SPDM_MSRMNT_DEFAULT_HECI_HOST_ID = 7
SPDM_MSRMNT_HECI_CLIENT_ID = 1


class HeciTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.ese_log_path = self.monitor.ese_log
        self.heci_exerciser = None
        self.heci_utils = None 

    def pre_test(self):
        heci_pre_test(new_port= self.single_port)
        super().pre_test()
        
        time.sleep(3)
        self.simics_handler.write_message_to_simics("run-command-file ./simics-tcp-server.simics")
        self.heci_exerciser = HECIExerciser(init=True)
        self.heci_utils = HeciUtils(self.heci_exerciser)

    def execute_test(self):
        add_info_message('[heci_Test] Starting execute test...')
        try:            
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[heci_Test] data from verify_docker_alive_return_container_id: {data}')
            if data == "":
                return TestStatus.TEST_ERROR
            
            msg = self.heci_utils.send_get_version_request()
            full_msg = self.heci_utils.prepare_msg(msg, fw_id=SPDM_MSRMNT_HECI_CLIENT_ID , host_id=SPDM_MSRMNT_DEFAULT_HECI_HOST_ID)
            data = self.data_generator.get_next_test_data(orig_data = bytes(full_msg.val))
            self.heci_utils.send_msg(full_msg, data)

            HeciAux.print("Host send to fW:")
            msg_res = HeciAux.construct_heci_message(GetVersion)
            try:
                self.heci_exerciser.receive_msg(msg_res)
            except Exception as heci_error:     # this is not a fw error, this is from heci
                self.heci_exerciser.update_dram_ctrl("fw_to_host_counter_rd")
                self.heci_exerciser.set_host_csr(H_IS=1, H_IG=1)
                add_info_message(f'[heci_Test] {heci_error}')

            self.simics_handler.continue_simics()
            time.sleep(3)
            
            if self.monitor.is_crashed():
                self.crash_flow()
                add_info_message('[heci_Test] Exiting execute test')
                return TestStatus.TEST_FAILED

            return TestStatus.TEST_PASSED

        except Exception as err:
            add_exception_message(f"[heci_Test] Exception in execute_test!!!\n {err}")
            return TestStatus.TEST_ERROR

class HeciUtils():
    def __init__(self, heci_exerciser) -> None:
        self.heci_exerciser = heci_exerciser

    def send_get_version_request(self):
        msg = GetVersion()
        msg.s.a = 0x10
        msg.s.b = 0x84
        msg.s.c = 0x0
        msg.s.d = 0x0
        return msg
    
    def prepare_msg(self, msg, fw_id=0, host_id=0, over_cb=False):
        if not self.heci_exerciser.heci_simics_drv.get_fw_csr().FW_RDY:
            raise FwNotReadyException()

        if not over_cb:
            full_msg = HeciAux.construct_heci_message(type(msg))
            full_msg.header.length = ctypes.sizeof(type(msg))
            full_msg.header.fw_id = fw_id
            full_msg.header.host_id = host_id
            full_msg.payload.val = msg.val
        return full_msg

    def send_msg(self, full_msg, data):
        
        full_msg.val = (ctypes.c_uint8 * ctypes.sizeof(full_msg))(*data)
        full_msg.header.flags = 0
        # if(full_msg.header.host_id >= 100 or full_msg.header.host_id <= 114):
        #     full_msg.header.host_id = 115       
        
        HeciAux.print_ctypes_obj(full_msg, True)
        self.heci_exerciser.heci_simics_drv.dram_send(full_msg.val)
        self.heci_exerciser.update_dram_ctrl("host_to_fw_counter_wr")
        self.heci_exerciser.set_host_csr(H_IG=1)

def heci_pre_test(new_port):
    file_list = ['simics_tcp_server.py', 'simics_tcp_structures.py', 'simics-tcp-server.simics']

    source_path = root_dir / 'core' / 'fuzzer_gen4' / 'data' / 'heci'
    destination_path = root_dir / 'simics_logs'
    
    change_port_for_tcp_connection(path=source_path / 'simics-tcp-server.simics' ,  new_port= new_port)
    
    for file_name in file_list:
        source_file = source_path / file_name
        destination_file = destination_path / file_name
        shutil.copy(source_file, destination_file)


def change_port_for_tcp_connection(path, new_port):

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

class GetVersion(ctypes.Union):
    """
    Union structure representing a dummy heci msg.
    """

    class BITS(ctypes.LittleEndianStructure):
        """Substructure representing the little-endian ordered fields for the main structure."""

        _pack_ = 1
        _fields_ = [
            ("a", ctypes.c_uint8),
            ("b", ctypes.c_uint8),
            ("c", ctypes.c_uint8),
            ("d", ctypes.c_uint8),
        ]

    _anonymous_ = ("s",)
    _fields_ = [("s", BITS), ("val", ctypes.c_uint8 * ctypes.sizeof(BITS))]
