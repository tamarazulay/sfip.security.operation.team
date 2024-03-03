from features_tests.osse_tests.osse_abstract_test import *

class OssrCpdFullFlowTest(OsseMfstFullFlowAbstractTest):
    def pre_test(self):
        self.data_to_corrupt = {"name":"cpd", "offset1": int(0xb66000),"offset2": int(0xb66000+0xcc000), "data_size":140}
        return super().pre_test()
