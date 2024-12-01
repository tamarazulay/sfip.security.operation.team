from .log_wrapper import add_info_message

class MicroCheckpointsInterface:
    def __init__(self, simics_handler) -> None:
        self.simics_handler = simics_handler

    def save_checkpoint(self):
        self.simics_handler.write_message_to_simics('run-python-file filename = /workspace/core/fuzzer_gen4/utils/simics_scripts/corrupt_data_files_in_simics.py', delay=1)
        self.simics_handler.write_message_to_simics('@VT_save_micro_checkpoint("origin", 0)', delay=1)
        add_info_message('[MicroCheckpointsInterface] Checkpoint saved')

    def restore_checkpoint(self):
        self.simics_handler.write_message_to_simics('stop', delay=1)
        self.simics_handler.write_message_to_simics('@VT_restore_micro_checkpoint(0)', delay=1)
        add_info_message('[MicroCheckpointsInterface] Checkpoint restored')
