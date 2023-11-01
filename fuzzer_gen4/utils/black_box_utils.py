import time
from .simics_handler import *
from .log_wrapper import *
from .data_generator import *
from .utility import *
from utils.peach_setup import *

#this file will trigger bbox flows

IMR_FWU_ADDRESS_LO = 16777216
MANIFEST_OFFSET = 4428
MANIFEST_SIZE = 2060

class BlackBoxUtils:
    def __init__(self, data_generator) -> None:
        self.simics_handler = SimicsHandler()
        self.data_manager = data_generator
        self.ese_bin_path= os.path.join(self.simics_handler.build_path,"..","fuzzer_gen4", "ese_image.bin")

    def trigger_set_svn(self, sender, fuse_id,fuse_new_value, delay = 3):
        add_info_message("[BlackBoxUtils] Going to trigger set svn flow using black box...")
        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.manuf_send_set_fuse_value({fuse_id},bytes(({fuse_new_value},)))'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        cmd = f'@resp=conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.manuf_read_resp()'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
        
        add_info_message("[BlackBoxUtils] Set svn flow completed")
        time.sleep(6)

    ## Get Fuse Value
    def trigger_get_svn(self,data_type,fuse_id, delay = 3):
        add_info_message('[BlackBoxUtils] Going to trigger get svn fuse...')

        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.manuf_send_get_fuse_value({data_type}, {fuse_id})" #ESE ROM SVN fuse
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.manuf_read_resp()"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        add_info_message("[BlackBoxUtils] Get fuse flow completed")
        time.sleep(5)

    def get_ese_image(self, socket= None , is_master = True , smart_fuzzer=None):
        ese_image_size = self.get_ese_image_from_spi_image(os.path.join(self.simics_handler.build_path, "SPI_image.bin")) # bin file
        if(socket is not None and is_master is True):
            smart_fuzzer_setup = PeachSmartFuzzer(instance_id = self.simics_handler.root_dir)
            data_crack = smart_fuzzer_setup.prepare_send_crack_bin_file_message(bin_path=self.ese_bin_path) 
            smart_fuzzer_setup.send_to_server(socket, data_crack)
        time.sleep(2)
        
        return ese_image_size
    
    def trigger_corrupted_fw_update_flow(self, ese_size, delay=2, socket=None, smart_fuzzer=None):
        try:
            self.corrupt_manifest(bin_file=self.ese_bin_path,
                                  offset=MANIFEST_OFFSET,
                                  data_size=MANIFEST_SIZE,
                                  full_size=ese_size,
                                  soc=socket,
                                  smart_fuzzer=smart_fuzzer)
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

        except Exception as err:
            add_exception_message(f'[BlackBoxUtils] There has been exception in trigger_corrupted_fw_update_flow function\n{err}')

    def corrupt_manifest(self, bin_file, offset, data_size, full_size=1024, soc=None, smart_fuzzer=None):
        try:
            
            with open(bin_file, 'rb+') as f_img:
                f_img.seek(offset)
                metadata = f_img.read(data_size)
            corrupted_bin_file = "corrupted.bin"
            if soc is None:
                new_coruupted_data = self.data_manager.bit_flipping(metadata)
                shutil.copy(bin_file, corrupted_bin_file)
                with open(corrupted_bin_file, "wb+") as f:    
                    f.seek(offset)
                    f.write(new_coruupted_data)
            else:
                new_coruupted_data = self.data_manager.send_receive_smart_data(soc, smart_fuzzer=smart_fuzzer)
                with open(corrupted_bin_file, "wb+") as f:
                    f.write(new_coruupted_data)

                
                time.sleep(2)
            return new_coruupted_data
        except Exception as err:
            add_exception_message(f'[BlackBoxUtils] There has been an error in function corrupt_manifest\n{err}')

    #  Parse SPI_image file to get the ese region
    #  and save this as region as ese_image.bin file
    #
    def get_ese_image_from_spi_image(self,image_path):
        print (image_path)
        with open(image_path, 'rb') as spi_img:
            spi_img.seek(0x48)
            cse_start = spi_img.read(2)
            cse_start = int.from_bytes(cse_start, byteorder='little')
            print(f'cse start {cse_start}')
            spi_img.seek((cse_start * 0x1000) + 0x20)
            print(f'(cse_start * 0x1000) + 0x20 {(cse_start * 0x1000) + 0x20}')
            
            bpdt1_offset = spi_img.read(4)
            bpdt1_size = spi_img.read(4)
            bpdt1_offset = int.from_bytes(bpdt1_offset, byteorder='little')
            bpdt1_size = int.from_bytes(bpdt1_size, byteorder='little')
            
            print(f'bpdt1_offset start {bpdt1_offset}')
            print(f'bpdt1_size start {bpdt1_size}')
            ese_bpdt_address_in_file = (cse_start * 0x1000) + bpdt1_offset
            print(f'ese_bpdt_address_in_file {ese_bpdt_address_in_file}')

            spi_img.seek(ese_bpdt_address_in_file)
            with open('ese_image.bin', 'wb') as ese_img:
                ese_img.write(spi_img.read(bpdt1_size))

            return bpdt1_size
    
    def trigger_write_ipc_msg(self, raw_msg, sender = 'me', delay = 3): 
        """
        Triggers a call to write_ipc_message_raw in simics
        """
        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.write_ipc_message_raw(bytes({raw_msg}))'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

    def trigger_write_ipc_msg_db(self, raw_msg, db = None, sender = 'me', delay = 3): 
        """
        Triggers a call to write_ipc_message_raw_with_db in simics
        """
        if db is None: 
            db = len(raw_msg)
        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.write_ipc_message_raw_with_db(bytes({raw_msg}), {db})'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
