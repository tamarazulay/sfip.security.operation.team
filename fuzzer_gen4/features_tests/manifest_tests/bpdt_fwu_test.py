from .manifest_fwu_test import *

class BPDTFwuTest(ManifestFwuTest):
    def pre_test(self):
        #TODO: Dynimically get the ese_image from BBox
      
        super().pre_test()
        self.offset = self.dict_offset["BPDT_DM"].get('offset')
        self.length = self.dict_offset["BPDT_DM"].get('length')
        add_info_message(f'{self.dict_offset["BPDT_DM"].get("length")}')
        self.original_data = self.get_original_data(bin_file=self.ese_bin_path)
