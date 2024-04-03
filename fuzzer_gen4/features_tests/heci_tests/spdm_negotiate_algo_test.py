
from .spdm_tests_full import *

class SpdmNegotiateAlgoTest(SpdmFullFlowTests):
    
    def __init__(self, data) -> None:
        super().__init__(data)
        self.ese_log_path = self.monitor.ese_log
        self.SpdmFlow = None

    def pre_test(self):
        super().pre_test()
        self.message_to_fuzz = Spdm_messages.negotiate_algotithms
    
    
    
