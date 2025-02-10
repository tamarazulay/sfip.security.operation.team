from .tdx_attest_test import *

class TdxCertifyKeyTest(TdxAttestTest):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.valid_data_path = fuzzer_dir_path / 'data' / 'tdx' / 'tdx_attest_certify_key.bin'
        self.extra_args = ['--test_module', f'{self.tdx_attest_path}', '--test', 'test_command_certify_key_info']
