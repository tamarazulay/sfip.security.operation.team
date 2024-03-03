from features_tests.osse_tests.osse_abstract_test import *

class OsseBpdtFullFlowTest(OsseMfstFullFlowAbstractTest):
    def pre_test(self):
        self.data_to_corrupt = {"name":"bpdt", "offset1": int(0xb65000),"offset2": int(0xb65000+0xcc000), "data_size":60}
        return super().pre_test()
