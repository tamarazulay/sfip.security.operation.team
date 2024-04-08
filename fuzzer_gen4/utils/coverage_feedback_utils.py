from .simics_handler import *
from .log_wrapper import *
import os

class Coverage_feedback_utils:
    def __init__(self, cpu_name) -> None:
        self.simics_handler = SimicsHandler()
        self.cpu_name = cpu_name
        self.is_coverage_initialized = False
        self.dump_bitmap_path = "../../simics_logs/dump_bitmap"

    def __feedback_initiation(self):
        """ dump all memory and extract the phyisical address of the bitmap by searching the magic """

        add_info_message("[Feedback initiation]")
        self.simics_handler.write_message_to_simics("run-python-file filename = /workspace/core/fuzzer_gen4/utils/simics_scripts/extract_bitmap.py")
        self.simics_handler.write_message_to_simics(f"@compute_afl_bitmap_address(conf.{self.cpu_name},'/workspace/core/build/efw.elf')")
        self.is_coverage_initialized = True

    def get_feedback(self):
        """ dump the bitmap memory """
        add_info_message("[coverage_feedback_utils] Trying to get feedback")
        self.simics_handler.stop_simics()

        if not self.is_coverage_initialized:
            self.__feedback_initiation()

        if os.path.exists(self.dump_bitmap_path):
            os.remove(self.dump_bitmap_path)

        self.simics_handler.write_message_to_simics("@get_covergae(conf.esesbx.ese.processor0.mem[0][0], 'dump_bitmap')", delay=2)
        with open(self.dump_bitmap_path, "rb") as f:
            bitmap= f.read()

        self.simics_handler.continue_simics()
        add_info_message("[coverage_feedback_utils] Get bitmap feedback completed")
        return bitmap
