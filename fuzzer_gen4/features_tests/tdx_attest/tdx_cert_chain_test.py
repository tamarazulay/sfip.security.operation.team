from .tdx_attest_test import *

class TdxCertChainTest(TdxAttestTest):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.valid_data_path = fuzzer_dir_path / 'data' / 'tdx' / 'valid_cert_chain.bin'
        self.extra_args = ['--test_module', f'{self.tdx_attest_path}', '--test', 'test_command_get_cert_chain']
