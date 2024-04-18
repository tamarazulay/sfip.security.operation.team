from ..test_abc import *
from .heci_test import *
SPDM_MSRMNT_DEFAULT_HECI_HOST_ID = 7
SPDM_MSRMNT_HECI_CLIENT_ID = 2


class HeciFullFlowTest(AbstractTestClass):

    def __init__(self, data) -> None:
        super().__init__(data)
        self.ese_log_path = self.monitor.ese_log
        self.heci_exerciser = None
        self.heci_utils = None 
        self.max_data_size = 1024
        
    def pre_test(self):
        
        heci_pre_test(new_port= self.single_port)
        super().pre_test()

        self.simics_handler.open_simics(port = self.single_port)
        time.sleep(30)
        self.feedback_interface.clear_bitmap()
        self.simics_handler.write_message_to_simics("run-command-file ./simics-tcp-server.simics")
        self.simics_handler.write_message_to_simics("run-command-file ../core/fw/tests/heci_e2e/exerciser_cfg.simics")
        time.sleep(3)
        self.simics_handler.write_message_to_simics("c", delay=90)

        self.args = { "dram_space" :"$system.mb.south.ese.uma_dram_space",
                "heci_dev_port": "$system.mb.south.host_ese_heci_f0->self_port",
                "processor": "$system.mb.south.ese.processor0.core[0][0]",
                "router": "$system.mb.south.gpsb_router",
                "host": "127.0.0.1",
                "port" : self.single_port }
        
        self.heci_exerciser = HECIExerciser(init=True,arguments = self.args)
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


