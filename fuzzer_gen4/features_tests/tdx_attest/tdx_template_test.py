from .tdx_attest_test import *

class TdxTemplateTest(TdxAttestTest):
    def __init__(self, data) -> None:
        super().__init__(data)
        self.valid_data_path = root_dir_path / 'apps' / 'tdx' / 'tests' / 'utils' / 'tdx_attest_cert_template' / 'tdx_cert_template_rsa_signed.bin'
        self.extra_args = ['--test_module', f'{self.tdx_attest_path}', '--test', 'test_command_install_tbs_template']
