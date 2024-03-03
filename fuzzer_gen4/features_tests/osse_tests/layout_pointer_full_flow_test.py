from features_tests.osse_tests.osse_abstract_test import *

class LayoutPointerFlowTest(OsseMfstFullFlowAbstractTest):
    def pre_test(self):
        layout_pointer_offset_1 = int(0xb09010)
        layout_pointer_offset_2 = layout_pointer_offset_1 + int(0x1000)
        self.data_to_corrupt = {"name": "image_layout", "offset1": layout_pointer_offset_1, "offset2": layout_pointer_offset_2, "data_size": 44}
        return super().pre_test()
