import time
from .simics_handler import *
from .log_wrapper import *
from .data_generator import *
from .utility import *
from utils.peach_setup import *

# this file will trigger bbox flows

IMR_FWU_ADDRESS_LO = 16777216
MANIFEST_OFFSET = 4428
MANIFEST_SIZE = 2060

class BlackBoxUtils:
    def __init__(self, data_generator) -> None:
        self.simics_handler = SimicsHandler()
        self.data_manager = data_generator
        self.ese_bin_path= os.path.join(self.simics_handler.build_path,"..","fuzzer_gen3", "ese_image.bin")

    def trigger_set_svn(self, sender, fuse_id, fuse_new_value, delay=3):
        add_info_message("[BlackBoxUtils] Going to trigger set svn flow using black box...")

        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.manuf_send_set_fuse_value({fuse_id},bytes(({fuse_new_value},)))'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        cmd = f'@resp=conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.manuf_read_resp()'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
        
        add_info_message("[BlackBoxUtils] Set svn flow completed")
        time.sleep(6)

    def trigger_get_svn(self, data_type, fuse_id, delay=3):
        # Get Fuse Value
        add_info_message('[BlackBoxUtils] Going to trigger get svn fuse...')

        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.manuf_send_get_fuse_value({data_type}, {fuse_id})"  # ESE ROM SVN fuse
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.manuf_read_resp()"
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

        add_info_message("[BlackBoxUtils] Get fuse flow completed")
        time.sleep(5)

    def get_ese_image(self, socket=None, smart_fuzzer=None):
        if not smart_fuzzer:
            smart_fuzzer = PeachSmartFuzzer()

        ese_image_size = get_ese_image_from_spi_image(os.path.join(self.simics_handler.build_path, "SPI_image.bin")) # bin file
        if socket:
            data_crack = smart_fuzzer.create_msg_fuzzer_crack_bin_file(self.ese_bin_path) 
            smart_fuzzer.send_to_server(socket, data_crack)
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

            cmd = f"esesbx.ese.uma_dram_image.load-file filename = ../core/fuzzer_gen3/corrupted.bin offset = {IMR_FWU_ADDRESS_LO}"
            self.simics_handler.write_message_to_simics(cmd, delay=delay)

            cmd = f"@conf.esesbx.me.gsk_ipc.iface.ipc_bboxi.send_fw_update_verification(0, {ese_size})"
            self.simics_handler.write_message_to_simics(cmd, delay=delay)

            add_info_message("[BlackBoxUtils] FW update flow completed")

        except Exception as err:
            add_exception_message(f'There has been exception in trigger_corrupted_fw_update_flow function\n{err}')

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

        except Exception as err:
            add_exception_message(f'[BlackBoxUtils] There has been an error in function corrupt_manifest\n{err}')

    def trigger_write_ipc_msg(self, raw_msg, sender='me', delay=3):
        """
        Triggers a call to write_ipc_message_raw in simics
        """
        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.write_ipc_message_raw(bytes({raw_msg}))'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)

    def trigger_write_ipc_msg_db(self, raw_msg, db=None, sender='me', delay=3):
        """
        Triggers a call to write_ipc_message_raw_with_db in simics
        """
        if db is None:
            db = len(raw_msg)

        cmd = f'@conf.esesbx.{sender}.gsk_ipc.iface.ipc_bboxi.write_ipc_message_raw_with_db(bytes({raw_msg}), {db})'
        self.simics_handler.write_message_to_simics(cmd, delay=delay)
