from features_tests.osse_tests.osse_abstract_test import *

class OskmMfstFullFlowTest(OsseMfstFullFlowAbstractTest):
    def pre_test(self):
        self.data_to_corrupt = {"name":"mfst", "offset1": int(0xb910ec),"offset2": int(0xb910ec+0xcc000), "data_size":5196}
        return super().pre_test()
