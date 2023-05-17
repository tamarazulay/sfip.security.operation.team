#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2023, Intel Corporation. All rights reserved.

import sys
import os
import inspect
from pathlib import Path
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)
from utils.data_generator import *
from utils.simics_handler import *
from utils.black_box_utils import *
from ..test_abc import *

class IpComBboxTest(Test):
    # IP COM MESSAGE FORMAT [<SEC SESSION ID #1>, <#2>, <RESERVED>, <GROUP>, <CMD-ID/IS-RSP>, <STATUS>, <DATA LEN #1>, <DATA LEN #2> <DATA... optional>]
    # IP COM MESSAGE FORMAT [       <#0>,         <#1>,    <#2>,     <#3>,        <#4>,         <#5>,       <#6>,           <#7>]
    """
    Short messages (fit in one chunk)
    """
    # ip_com_manuf_send_svn_update__bytes                = [0xff, 0xff, 0, 4, 1, 0, PARAM_LEN, _, SVN_USAGE, 0, 0, 0]
    ip_com_manuf_send_svn_update__bytes                  = [0xff, 0xff, 0, 4, 1, 0, 4, 0, 0xF, 0, 0, 0]
    ip_com_manuf_send_fuse_commit__bytes                 = [0xff, 0xff, 0, 4, 0, 0, 0, 0]
    # ip_com_manuf_send_get_fuse_value__bytes            = [0xff, 0xff, 0, 4, 3, 0, PARAM_LEN, _, DOMAIN, FUSE_DATA_TYPE, RSRVD, _, FUSE_ID, _, _, _]
    ip_com_manuf_send_get_fuse_value__bytes              = [0xff, 0xff, 0, 4, 3, 0, 8, 0, 0, 1, 0, 0, 2, 0, 0, 0]
    # ip_com_manuf_send_set_fuse_value__bytes            = [0xff, 0xff, 0, 4, 6, 0, PARAM_LEN, _, FUSE_ID, _, _, _, DATA_LEN, _, _, _, DATA, _, _, _]
    ip_com_manuf_send_set_fuse_value__bytes              = [0xff, 0xff, 0, 4, 6, 0, 12, 0, 2, 0, 0, 0, 4, 0, 0, 0, 7, 8, 9, 10]
    # ip_com_imr_send_enabled_features_notify__bytes     = [0xff, 0xff, 0, 9, 0, 0, PARAM_LEN, _, ENABLED_FEATURES, _, _, _, _, _, _, _]
    ip_com_imr_send_enabled_features_notify__bytes       = [0xff, 0xff, 0, 9, 0, 0, 8, 0, 8, 0, 0, 0, 0, 0, 0, 0]
    # ip_com_send_ppv_sync_point__bytes                  = [0xff, 0xff, 0, 0xD, 0, 0, PARAM_LEN, _, ID, _, _, _, RSRVD, _, _, _]
    ip_com_send_ppv_sync_point__bytes                    = [0xff, 0xff, 0, 0xD, 0, 0, 8, 0, 0x56, 0, 0, 0, 0, 0, 0, 0]
    # ip_com_imr_send_mem_stolen__bytes                  = [0xff, 0xff, 0, 9, 0, 0, PARAM_LEN, _, BASE_ADDR_LO, _, _, _, BASE_ADDR_HI, _, _, _, RS3_BUS_NUM]
    ip_com_imr_send_mem_stolen__bytes                    = [0xff, 0xff, 0, 9, 0, 0, 8, 0, 0x56, 0, 0, 0, 0, 0, 0, 0, 0]
    # ip_com_fwup_send_image_package_info_request__bytes = [0xff, 0xff, 0, 1, 1, 0, PARAM_LEN, _]
    ip_com_fwup_send_image_package_info_request__bytes   = [0xff, 0xff, 0, 1, 1, 0, 0, 0]
    # ip_com_oem_km_send_btg_used_kh_report__bytes       = [0xff, 0xff, 0, 0xE, 0, 0, PARAM_LEN, _, IDX]
    ip_com_oem_km_send_btg_used_kh_report__bytes         = [0xff, 0xff, 0, 0xE, 0, 0, 1, 0, 1]


    ip_com_short_messages_to_fuzz = {
        "ip_com_manuf_send_svn_update__bytes"                : ip_com_manuf_send_svn_update__bytes, 
        "ip_com_manuf_send_fuse_commit__bytes"               : ip_com_manuf_send_fuse_commit__bytes,
        "ip_com_manuf_send_get_fuse_value__bytes"            : ip_com_manuf_send_get_fuse_value__bytes,
        "ip_com_manuf_send_set_fuse_value__bytes"            : ip_com_manuf_send_set_fuse_value__bytes,
        "ip_com_imr_send_enabled_features_notify__bytes"     : ip_com_imr_send_enabled_features_notify__bytes,
        "ip_com_send_ppv_sync_point__bytes"                  : ip_com_send_ppv_sync_point__bytes,
        "ip_com_imr_send_mem_stolen__bytes"                  : ip_com_imr_send_mem_stolen__bytes,
        "ip_com_fwup_send_image_package_info_request__bytes" : ip_com_fwup_send_image_package_info_request__bytes,
        "ip_com_oem_km_send_btg_used_kh_report__bytes"       : ip_com_oem_km_send_btg_used_kh_report__bytes,
    }

    """
    TODO: Large messages (split/fragmented into few chunks)
    """
    ip_com_long_messages_to_fuzz = {
        "void"            : None, 
    }

    def __init__(self, data) -> None:
        super().__init__(data)
        self.black_box_utils = Black_box_utils()
        self.data_generator = Data_generator()
        self.monitor = Monitor(ese_env="standalone", non_expected_prints = self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log
        self.data = data

    def post_test(self):
        super().post_test()

    def pre_test(self):
        try:
            super().pre_test()
            if self.soc is not None and self.data_from_test.host_data.is_smart is True:
                bin_data = self.smart_fuzzer_setup.send_smart_fuzzer_crack_bin_file(self.smart_fuzzer_setup.bin_path)
                self.smart_fuzzer_setup.send_init_smart_fuzzer_crack(bin_data, self.soc)
                self.smart_fuzzer_setup.send_smart_fuzzer_strategy(self.data_from_test.host_data.strategy, self.soc)
        except Exception as err:
            print(err)

    def execute_test(self):
        try:
            print(f'run test of {__file__}')
            
            while(True): 
                # choose a random ip_com command from a set of commands and values
                i = self.data_generator.rng.randint(0, len(self.ip_com_short_messages_to_fuzz)-1)
                orig_msg_to_fuzz = list(self.ip_com_short_messages_to_fuzz.values())[i]

                # fuzz the buffer
                fuzzed_message = self.data_generator.get_next_test_data(bytes(orig_msg_to_fuzz), DataGenMethod.default, self.soc)
                # fuzzed_message = self.data_generator.bit_flipping(bytes(orig_msg_to_fuzz))

                # send the buffer
                self.black_box_utils.trigger_write_ipc_msg(fuzzed_message, delay=1)

                # check for crash...
                if(self.monitor.is_crashed()):
                    self.flow_in_crash(self.data_from_test)
                    self.simics_handler.quit_simics()
                    break

        except Exception as err:
            add_error_message(err)
        
        self.post_test()
        
    def run_test(self):
        self.pre_test()
        self.execute_test()
        self.post_test()
        

