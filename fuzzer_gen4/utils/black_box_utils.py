"""
This module provides a set of utilities for interacting with a simulated environment,
specifically targeting black box testing flows.
It includes functionalities to trigger various operations.
"""

import time
from .simics_handler import *
from .log_wrapper import *
from .data_generator import *
from .utility import *
from utils.peach_setup import *

IMR_FWU_ADDRESS_LO = 16777216
MANIFEST_OFFSET = 4428
MANIFEST_SIZE = 2060

class BlackBoxUtils:
    """
    Utility class for interacting with the black box system.
    """

    def __init__(self, data_generator) -> None:
        self.simics_handler = SimicsHandler()
        self.data_generator = data_generator

    def trigger_set_svn(self, sender, fuse_id, fuse_new_value, delay=3):
        """trigger_set_svn"""
        add_info_message("[BlackBoxUtils] Going to trigger set svn flow using black box...")

        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.manuf_send_set_fuse_value({fuse_id},bytes(({fuse_new_value},)))'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        cmd = f'@resp=conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.manuf_read_resp()'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        add_info_message("[BlackBoxUtils] Set svn flow completed")
        time.sleep(6)

    def trigger_get_svn(self, data_type, fuse_id, delay=3):
        """trigger_get_svn"""
        # Get Fuse Value
        add_info_message('[BlackBoxUtils] Going to trigger get svn fuse...')

        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.manuf_send_get_fuse_value({data_type}, {fuse_id})" # ESE ROM SVN fuse
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.manuf_read_resp()"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        add_info_message("[BlackBoxUtils] Get fuse flow completed")
        time.sleep(5)

    def trigger_corrupted_fw_update_flow(self, ese_size, delay=2, ese_bin_path = ""):
        """trigger_corrupted_fw_update_flow"""
        ese_size = os.path.getsize(ese_bin_path)

        add_info_message("[BlackBoxUtils] Going to trigger fw update flow using black box...")

        cmd = "@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.imr_send_enabled_features_notify(0)"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
        cmd = "@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.imr_send_mem_stolen(0,0)"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
        cmd = f"esesbx.ese.uma_dram_image.load-file filename = ../core/fuzzer_gen4/corrupted.bin offset = {IMR_FWU_ADDRESS_LO}"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.send_fw_update_verification(0, {ese_size})"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        add_info_message("[BlackBoxUtils] FW update flow completed")

    def trigger_write_ipc_msg(self, raw_msg, sender='me', delay=3):
        """
        Triggers a call to write_ipc_message_raw in simics
        """
        try:
            cmd = f"@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.write_ipc_message_raw(b'".encode() + raw_msg + "')\n".encode()
            self.simics_handler.write_message_to_simics(cmd, delay=delay, encoded=True)
        except Exception as err:
            add_exception_message(f'[black_box_utils][trigger_write_ipc_msg] Exception = {err} ')

    def trigger_write_ipc_msg_db(self, raw_msg, db=None, sender='me', delay=3):
        """
        Triggers a call to write_ipc_message_raw_with_db in simics
        """
        if db is None:
            db = len(raw_msg)
        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.write_ipc_message_raw_with_db(bytes({raw_msg}), {db})'
        self.simics_handler.write_message_to_simics(cmd, delay=delay, encoded=True)

    def corrupt_data_fullflow(self, bin_file, dict_from_map):
        """Corrupts the data in the binary file using the data generator in 2 offsets"""
        metadata = extract_data_from_bin_file(bin_file=bin_file, dict_from_map=dict_from_map)

        offset1 =   dict_from_map.get("offset1", None)
        offset2 =   dict_from_map.get("offset2", None)
        data_size = dict_from_map.get("data_size", None)

        new_corrupted_data = self.data_generator.get_next_test_data(metadata)

        # If new_corrupted_data is smaller than data_size, pad it with zeros
        if len(new_corrupted_data) < data_size:
            padding = b'\x00' * (data_size - len(new_corrupted_data))
            new_corrupted_data += padding

        # Save testcase for debug use
        with open('last_test_case.bin', 'wb') as f:
            f.write(new_corrupted_data)

        # Read the content of the original binary file
        with open(bin_file, 'rb') as f:
            original_data = bytearray(f.read())

        # Check if the test case data and size are the same as the original section
        is_same_buffer = len(new_corrupted_data) == data_size and\
                        original_data[offset1:offset1 + data_size] == new_corrupted_data
        is_same_until_data_size = original_data[offset1:offset1 + data_size] ==\
                                    new_corrupted_data[:data_size]

        if is_same_buffer or is_same_until_data_size:
            add_info_message("[corrupt_data_fullflow] Test case is identical to the original section. Skipping.")
            return -1

        # Write the new_corrupted_data to the file at the specified offsets
        with open(bin_file, "rb+") as f:
            f.seek(offset1)
            f.write(new_corrupted_data)

            f.seek(offset2)
            f.write(new_corrupted_data)

        return 0

    def trigger_secure_debug_get_token_data(self):
        """trigger_secure_debug_get_token_data"""
        cmd = '@conf.esesbx.ese_bb.gsk_ipc.iface.ipc_bboxi.secure_debug_remote_get_token_data()'
        self.simics_handler.write_message_to_simics(cmd, delay=3)
