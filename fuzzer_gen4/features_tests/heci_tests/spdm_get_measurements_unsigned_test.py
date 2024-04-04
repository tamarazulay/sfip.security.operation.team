from .spdm_tests_full import *

class SpdmGetMeasurementsUnsignedTest(SpdmFullFlowTests):
    
    def __init__(self, data) -> None:
        super().__init__(data)
        self.ese_log_path = self.monitor.ese_log
        self.SpdmFlow = None

    def pre_test(self):
        super().pre_test()
        self.messages_to_fuzz = [Spdm_messages.get_version, Spdm_messages.get_capabilities, Spdm_messages.negotiate_algotithms,Spdm_messages.get_measurements]
        self.flow_to_fuzz = self.spdm_messages_to_fuzz_unsigned

    
    
