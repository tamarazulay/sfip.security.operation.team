import sys
import os
import inspect
import ctypes
from pathlib import Path
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from ..test_abc import *
print(curr_dir)
sys.path.append(os.path.join(curr_dir,'../../fw/tests/heci_e2e'))
from ese_heci_exerciser.heci_exerciser import HECIExerciser, HeciAux, FwNotReadyException


class HeciTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        
        self.monitor = Monitor()
        self.ese_log_path = self.monitor.ese_log
        self.heci_exerciser = None

    def pre_test(self):
        file_list = ['simics_tcp_server.py', 'simics_tcp_structures.py', 'simics-tcp-server.simics']

        root_dir = Path(__file__).cwd().parent.parent

        source_path = root_dir / 'core' / 'fuzzer_gen4' / 'data' / 'heci'
        destination_path = root_dir / 'simics_logs'

        for file_name in file_list:
            source_file = source_path / file_name
            destination_file = destination_path / file_name
            shutil.copy(source_file, destination_file)

        super().pre_test()
        
        time.sleep(3)
        self.simics_handler.write_message_to_simics("run-command-file ./simics-tcp-server.simics")
        self.heci_exerciser = HECIExerciser(init=True)
        
    def execute_test(self):
        add_info_message('[heci_Test] Starting execute test...')
        try:            
            add_info_message(f"{'='*30}New Test Case{'='*30}")
            
            data = self.simics_handler.verify_docker_alive_return_container_id() 
            add_info_message(f'[heci_Test] data from verify_docker_alive_return_container_id: {data}')
            if data == "":
                return TestStatus.TEST_ERROR
            
            self.send_dummy_msg_request()
            msg_res = HeciAux.construct_heci_message(DummyMsg)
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

    def send_dummy_msg_request(self):
        msg = DummyMsg()
        msg.s.a = 0x55555555
        msg.s.b = 0x55555555
        msg.s.c = 0x55555555
        msg.s.d = 0x55555555

        self.send_msg(msg, fw_id=0xFD, host_id=7)

    def send_msg(self, msg, fw_id=0, host_id=0, over_cb=False):
        """
        Sends a message to the firmware over HECI using either the DRAM or the circular buffer.
        Args:
            msg (obj): The message object to send.
            fw_id (int, optional): The integer firmware ID of the client to send the message to.
                                   Default is 0.
            host_id (int, optional): The integer host ID of the client sending the message.
                                     Default is 0.
            over_cb (bool, optional): A boolean indicating whether to use the circular buffer for
                                      sending the message (True) or the DRAM (False). Default is
                                      False.
        """

        if not self.heci_exerciser.heci_simics_drv.get_fw_csr().FW_RDY:
            raise FwNotReadyException()

        if not over_cb:
            full_msg = HeciAux.construct_heci_message(type(msg))
            full_msg.header.length = ctypes.sizeof(type(msg))
            full_msg.header.fw_id = fw_id
            full_msg.header.host_id = host_id
            full_msg.payload.val = msg.val

        data  = self.data_generator.bit_flipping(bytes(full_msg.val))
        print(data)
        full_msg.val = (ctypes.c_uint8 * ctypes.sizeof(full_msg))(*data)
        full_msg.header.flags = 0
        if(full_msg.header.host_id >= 100 or full_msg.header.host_id <= 114):
            full_msg.header.host_id = 115
        HeciAux.print("Host send to fW:")
        if not over_cb:
            HeciAux.print_ctypes_obj(full_msg, True)
            self.heci_exerciser.heci_simics_drv.dram_send(full_msg.val)
            self.heci_exerciser.update_dram_ctrl("host_to_fw_counter_wr")
        else:
            HeciAux.print_ctypes_obj(msg, True)
            self.heci_exerciser.heci_simics_drv.cb_send(msg.val)

        self.heci_exerciser.set_host_csr(H_IG=1)

class DummyMsg(ctypes.Union):
    """
    Union structure representing a dummy heci msg.
    """

    class BITS(ctypes.LittleEndianStructure):
        """Substructure representing the little-endian ordered fields for the main structure."""

        _pack_ = 1
        _fields_ = [
            ("a", ctypes.c_uint32),
            ("b", ctypes.c_uint32),
            ("c", ctypes.c_uint32),
            ("d", ctypes.c_uint32),
        ]

    _anonymous_ = ("s",)
    _fields_ = [("s", BITS), ("val", ctypes.c_uint8 * ctypes.sizeof(BITS))]

