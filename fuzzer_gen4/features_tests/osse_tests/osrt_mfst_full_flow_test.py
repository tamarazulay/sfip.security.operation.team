from features_tests.osse_tests.osse_abstract_test import *

class OsrtMfstFullFlowTest(OsseMfstFullFlowAbstractTest):
    def pre_test(self):
        self.data_to_corrupt = {"name":"mfst", "offset1": int(0xb9711c),"offset2": int(0xb9711c+0xcc000), "data_size":1112}
        return super().pre_test()
