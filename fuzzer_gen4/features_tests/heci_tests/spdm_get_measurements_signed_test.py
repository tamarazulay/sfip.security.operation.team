from .spdm_tests_full import *

class SpdmGetMeasurementsSignedTest(SpdmFullFlowTests):
    
    def __init__(self, data) -> None:
        super().__init__(data)
        self.ese_log_path = self.monitor.ese_log
        self.SpdmFlow = None

    def pre_test(self):
        super().pre_test()
        self.messages_to_fuzz = [Spdm_messages.get_digest,Spdm_messages.get_certificate,Spdm_messages.get_measurements_signed]
        self.flow_to_fuzz = self.spdm_messages_to_fuzz_signed

    
    
