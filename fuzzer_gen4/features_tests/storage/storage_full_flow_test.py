#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2023, Intel Corporation. All rights reserved.

import sys
import os
import ctypes
import struct
import inspect
from pathlib import Path
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.insert(0, curr_dir)

from utils.data_generator import *

from utils.utility import find_file_in_dir, _manuf_cfg_header_t_no_data, _manuf_cfg_header_t_with_data, crc32_for_bytes_list

from utils.simics_handler import *
from utils.black_box_utils import *
from ..test_abc import *

class StorageFullFlowTest(AbstractTestClass):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.spi_image_path  = "../build/SPI_image.bin"
        self.spi_image_corrupted_path = "../build/SPI_image_corrupted.bin"
        self.decompose_folder_location = "../build/SPI_image"
        self.sphy_file_location = find_file_in_dir(self.decompose_folder_location, 'sphy_cfg', 'bin')
        self.monitor = Monitor(ese_env="mtl",
                               non_expected_prints=self.non_excpeted_prints)
        self.ese_log_path = self.monitor.ese_log
        self.data = data

    def corrupt_storage_in_spi_image(self):
        try:
            shutil.copy(self.spi_image_path, self.spi_image_corrupted_path)

            add_info_message(f"file = {self.sphy_file_location}")
            if not os.path.exists(self.sphy_file_location):
                add_exception_message(f"file - {self.sphy_file_location} is not exist")
                exit(1)

            sphy_offset, sphy_size = self.get_offset_and_size_of_targeted_data_in_spi_image(self.sphy_file_location)
            target_sequence =  b'\xFF' * 16
            fitc_offset = len(target_sequence) + self.search_target_bytes_in_spi_image(target_sequence,                                                                                    
                                                                                        direction_forward = False,
                                                                                            end_index = sphy_offset)
            
            with open(self.spi_image_corrupted_path, 'rb+') as file:
                # Move the file pointer to the fitc table offset
                # and get the data of the fitc table
                
                                
                # Move the file pointer to the sphy offset
                # and read the data
                file.seek(sphy_offset)
                sphy_content = file.read(sphy_size)
                new_sphy_content = self.data_generator.get_next_test_data(sphy_content,test_gen_method=DataGenMethod.bit_flipping)                
                file.seek(sphy_offset)
                file.write(new_sphy_content)

                file.seek(fitc_offset)
                fitc_content = file.read()
                fitc_struct = _manuf_cfg_header_t_no_data().bytes_to_struct(fitc_content)
                fitc_data_struct = _manuf_cfg_header_t_with_data(size = fitc_struct.size,
                                                                data_offset = sizeof(_manuf_cfg_header_t_no_data)
                                                                    ).bytes_to_struct(fitc_content)   
                
                crc32_on_data = crc32_for_bytes_list(fitc_data_struct.data)

                

                add_info_message(f'the crc = {hex(crc32_on_data)}')
                add_info_message(f'the crc in bytes =  = {(crc32_on_data.to_bytes(4,"big"))}')
                
                data_crc_offset_in_struct = getattr(_manuf_cfg_header_t_no_data, "data_crc").offset
                add_info_message(f'the data_crc offset = {hex(data_crc_offset_in_struct)}')
                data_crc_offset_from_fitc = fitc_offset + int(data_crc_offset_in_struct)
                add_info_message(f"the fitc_offset= {hex(fitc_offset)} data_crc_offset_from_fitc = {hex(data_crc_offset_from_fitc)} \n{fitc_offset - data_crc_offset_from_fitc}")
                file.seek(data_crc_offset_from_fitc)

                crc_bytes = struct.pack('<I', crc32_on_data)
                add_info_message(f'the crc bytes are = {crc_bytes}')
                file.write(crc_bytes)

                #todo: extract the above the small functions

            
        except Exception as e:
            add_exception_message(f'Exception in [corrupt_storage_in_spi_iamge] : {e}')
                


    def get_offset_and_size_of_targeted_data_in_spi_image(self, file):
        with open(file, 'rb') as f:
            # Read all bytes from the file into a variable
            target_bytes = f.read()
            size = len(target_bytes) -1 
            offset = self.search_target_bytes_in_spi_image(target_bytes)
        return offset, size

    def search_target_bytes_in_spi_image(self, target_bytes, direction_forward = True, end_index = -1):
        add_info_message(f'searching the target bytes {target_bytes[0:4]}...')
        with open(self.spi_image_corrupted_path, 'rb') as spi_image_file:
            buffer = spi_image_file.read()
        if buffer:
            if direction_forward:
            # Search for the target bytes in the current buffer
                index = buffer.find(target_bytes)
            elif not direction_forward:
                index = buffer.rfind(target_bytes, 0, end_index)
            if index != -1:
                # Match found, calculate the absolute offset
                return index
        add_info_message(f"couldnt find the targeted data\nexit the test")
        exit(1)

    def pre_test(self):
        add_info_message("in pre test")

    def execute_test(self):
        add_info_message('[storage_full_flow_test] Starting execute test...')
        try:
            while True:
                add_info_message(f"{'='*30}New Test Case{'='*30}")

                self.corrupt_storage_in_spi_image()
                time.sleep(2)

                self.simics_handler.open_simics(script = self.project, spi_image = "spi_image_corrupted")
                time.sleep(60)
                self.simics_handler.write_message_to_simics("c", delay=120)

                if self.monitor.is_crashed():
                    data = {"feature":"Storage", "data":"ARL-BUG"}
                    self.flow_in_crash(data)

                    add_info_message('[storage_full_flow_test] Exiting execute test')
                    return

                # if self.data.host_data.is_feedback:
                #     bitmap = self.coverage.get_feedback()
                #     self.smart_fuzzer_setup.send_bitmap(self.soc, bitmap)

        except Exception as err:
            add_exception_message(f'[storage_full_flow_test] Exception in execute_test\n{err}')
