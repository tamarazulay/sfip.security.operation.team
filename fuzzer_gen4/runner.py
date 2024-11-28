import sys
import argparse
import importlib


import utils.log_wrapper as log
import utils.config_parser as pars
# ====================== functions ======================

def parse_args():
    """
    parse command line arguments 
    """
    parser = argparse.ArgumentParser(description="the intel ese® fuzzer runner script")
    parser.add_argument("--config_path", default="fuzz_config.yaml", type=str,
                        help="path to yaml configuration file")
    parser.add_argument('--slave', action='store_true', help='Trigger slave mode. Default: master')
    parser.add_argument('--asan', action='store_true', help='Trigger ASAN mode. Default: False')
    parser.add_argument('--seed', type=int, help='An optional number argument.', required=False)
    parser.add_argument('--iter_number', type=int, help='An optional number argument.', required=False)
    parser.add_argument('--instrument', type=str, help='An optional number argument.', required=False)

    args = None
    args = parser.parse_args(sys.argv[1:])

    return args


def main():
    config_to_test_case = {
    "feature.manifest_flow.full_flow":              "features_tests.manifest_tests.manifest_fwu_full_flow_test.ManifestFwuFullFlowTest",
    "feature.manifest_flow.black_box":              "features_tests.manifest_tests.manifest_fwu_test.ManifestFwuTest",
    "feature.bpdt_flow.black_box":                  "features_tests.manifest_tests.bpdt_fwu_test.BPDTFwuTest",
    "feature.cpd_flow.black_box":                   "features_tests.manifest_tests.cpd_fwu_test.CPDFwuTest",
    "feature.fpf_flow.black_box":                   "features_tests.fpf_tests.fpf_bbox_test.FpfBboxTest",
    "feature.ip_com_flow.black_box":                "features_tests.ip_com.ip_com_bbox_test.IpComBboxTest",
    "feature.heci_flow.black_box":                  "features_tests.heci_tests.heci_test.HeciTest",
    "feature.heci_client_full_message_flow.full_flow":   "features_tests.heci_tests.heci_full_flow_test.HeciFullFlowTest",
    "feature.spdm_get_measurements_unsigned_flow.full_flow": "features_tests.heci_tests.spdm_get_measurements_unsigned_test.SpdmGetMeasurementsUnsignedTest",
    "feature.spdm_get_measurements_signed_flow.full_flow":  "features_tests.heci_tests.spdm_get_measurements_signed_test.SpdmGetMeasurementsSignedTest",
    "feature.storage_flow.full_flow":               "features_tests.storage.storage_full_flow_test.StorageFullFlowTest",
    "feature.oem_manifest_flow.full_flow":          "features_tests.data_files.oem_km_test.OemKmTest",
    "feature.osse_bpdt_flow.full_flow":             "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.osrt_cpd_flow.full_flow":              "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.ossr_cpd_flow.full_flow":              "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.ossr_mfst_flow.full_flow":             "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.osrt_mfst_flow.full_flow":             "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.oskm_cpd_flow.full_flow":              "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.oskm_mfst_flow.full_flow":             "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.layout_pointer_flow.full_flow":        "features_tests.osse_tests.osse_abstract_test.OsseTest",
    "feature.oem_debug_unlock_flow.full_flow":      "features_tests.data_files.debug_unlock_test.DebugUnlockTest",
    "feature.uep_flow.full_flow":                   "features_tests.data_files.uep_test.UepTest",
    "feature.tdx_cert_chain_flow.full_flow":        "features_tests.tdx_attest.tdx_cert_chain_test.TdxCertChainTest",
    "feature.tdx_template_flow.full_flow":          "features_tests.tdx_attest.tdx_template_test.TdxTemplateTest",
    "feature.tdx_certify_key_flow.full_flow":       "features_tests.tdx_attest.tdx_certify_key_test.TdxCertifyKeyTest",
    }

    args = parse_args()

    # Parse the configuration file
    config = pars.parse_config(args)
    test_case_key = f"{config.feature}_{config.flow}"

    # Log the test case to run
    print(f"[runner] Test to run: {test_case_key}")

    # Get the test case class from the configuration mapping
    test_case_class_path = config_to_test_case.get(test_case_key)
    if not test_case_class_path:
        print(f"[runner] Test case not found for key: {test_case_key}")
        return

    # Dynamically import the test case class
    module_name, class_name = test_case_class_path.rsplit('.', 1)
    print(f'[runner] module_name: {module_name}')
    print(f'[runner] class_name: {class_name}')

    try:
        test_module = importlib.import_module(module_name)
        test_class = getattr(test_module, class_name)
    except (ImportError, AttributeError) as e:
        print(f"[runner] Error importing test case: {e}")
        return

    # Instantiate and run the test case
    test_instance = test_class(config)
    test_instance.run_test()


if __name__ == '__main__':
    main()
