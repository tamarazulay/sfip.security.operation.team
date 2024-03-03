from features_tests.osse_tests.osse_abstract_test import *

class OssrMfstFullFlowTest(OsseMfstFullFlowAbstractTest):
    def pre_test(self):
        self.data_to_corrupt = {"name":"mfst", "offset1": int(0xb6614c),"offset2": int(0xb6614c+0xcc000), "data_size":2476}
        return super().pre_test()
