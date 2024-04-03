from pathlib import Path
import os
import inspect
import sys
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.append(curr_dir)
import argparse
import utils.log_wrapper as log
import features_tests

# ====================== functions ======================

def parse_args(): 
    """
    parse command line arguments 
    """
    parser = argparse.ArgumentParser(description="the intel ese® fuzzer runner script")
    parser.add_argument("--config_path", default="fuzz_config.yaml", type=str, 
                        help="path to yaml configuration file")
    parser.add_argument('--slave', action='store_true', help='Trigger slave mode. Default: master')
    
    args = None
    args = parser.parse_args(sys.argv[1:])
       
    if len(sys.argv) > 1: 
        args = parser.parse_args(sys.argv[1:])
    try:    # if reloaded with gdb scope, original argv is passed via saved_args variable
        if len(saved_args) >= 1:
            args = parser.parse_args(saved_args) 
    except NameError:
        pass

    global config_path
    # if not hasattr(args, 'config_path'):
    #     raise Exception('Missing config path')

    return args.config_path, args.slave


def main(config_path, slave):
    config_to_test_case = {
    "feature.manifest_flow.full_flow":              features_tests.manifest_tests.manifest_fwu_full_flow_test.ManifestFwuFullFlowTest,
    "feature.manifest_flow.black_box":              features_tests.manifest_tests.manifest_fwu_test.ManifestFwuTest,
    "feature.bpdt_flow.black_box":                  features_tests.manifest_tests.bpdt_fwu_test.BPDTFwuTest,
    "feature.cpd_flow.black_box":                   features_tests.manifest_tests.cpd_fwu_test.CPDFwuTest,
    "feature.img_layout_tests_flow.ult":            features_tests.img_layout.img_layout_gdb_test.ImageLayoutGdbTest,
    "feature.img_layout_tests_flow.full_flow":      features_tests.img_layout.img_layout_gdb_full_flow_test.ImageLayoutFullFlowTest,
    "feature.fpf_flow.black_box":                   features_tests.fpf_tests.fpf_bbox_test.FpfBboxTest,
    "feature.ip_com_flow.black_box":                features_tests.ip_com.ip_com_bbox_test.IpComBboxTest,
    "feature.heci_flow.black_box":                  features_tests.heci_tests.heci_test.HeciTest,
    "feature.spdm_get_capabilities_flow.full_flow": features_tests.heci_tests.spdm_get_capabilities_test.SpdmGetCapabilitiesTest,
    "feature.spdm_negotiate_algo_flow.full_flow":   features_tests.heci_tests.spdm_negotiate_algo_test.SpdmNegotiateAlgoTest,
    "feature.spdm_get_measurements_flow.full_flow": features_tests.heci_tests.spdm_get_measurements_test.SpdmGetMeasurementsTest,
    "feature.spdm_get_measurements_signed_flow.full_flow":  features_tests.heci_tests.spdm_get_measurements_signed_test.SpdmGetMeasurementsSignedTest,
    "feature.storage_flow.full_flow":               features_tests.storage.storage_full_flow_test.StorageFullFlowTest,
    "feature.oem_manifest_flow.full_flow":          features_tests.data_files.oem_km_test.OemKmTest,
    "feature.osse_bpdt_flow.full_flow":             features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.osrt_cpd_flow.full_flow":              features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.ossr_cpd_flow.full_flow":              features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.ossr_mfst_flow.full_flow":             features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.osrt_mfst_flow.full_flow":             features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.oskm_cpd_flow.full_flow":              features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.oskm_mfst_flow.full_flow":             features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.layout_pointer_flow.full_flow":        features_tests.osse_tests.osse_abstract_test.OsseMfstFullFlowAbstractTest,
    "feature.oem_debug_unlock_flow.full_flow":      features_tests.data_files.debug_unlock_test.DebugUnlockTest,
    "feature.uep_flow.full_flow":                   features_tests.data_files.uep_test.UepTest,

    }

    import utils.config_parser as pars
    config = pars.parse_config(config_path, slave)
    test_case = f"{config.feature}_{config.flow}"
    if(test_case == "heci"):
       pass#
    log.add_info_message(f"[runner] Test to run: {test_case}")
    config_to_test_case[f'{test_case}'](config).run_test()


def import_all_test():
    """
    import all test cases 
    """
    import features_tests.manifest_tests.manifest_fwu_test as   manifest_fwu_test   
    import features_tests.manifest_tests.manifest_fwu_full_flow_test 
    import features_tests.img_layout.img_layout_gdb_test
    import features_tests.img_layout.img_layout_gdb_full_flow_test
    import features_tests.fpf_tests.fpf_bbox_test
    import features_tests.ip_com.ip_com_bbox_test
    import features_tests.storage.storage_full_flow_test
    import features_tests.heci_tests.heci_test
    import features_tests.heci_tests.spdm_get_capabilities_test
    import features_tests.heci_tests.spdm_get_measurements_test
    import features_tests.heci_tests.spdm_negotiate_algo_test
    import features_tests.heci_tests.spdm_get_measurements_signed_test
    import features_tests.data_files.oem_km_test
    import features_tests.manifest_tests.cpd_fwu_test
    import features_tests.manifest_tests.bpdt_fwu_test
    import features_tests.osse_tests.osse_abstract_test
    import features_tests.data_files.debug_unlock_test
    import features_tests.data_files.uep_test


def load_self_in_gdb():
    """
    reload script with gdb in scope
    """
    log.add_debug_message("[runner:load_self_in_gdb]")
    cmd_list = ["gdb", "-batch", "-ex", f"python saved_args = {sys.argv[1:]!r}", "-ex", f'source {__file__}', "../build/efw.elf"]
    log.add_debug_message(f"[runner:load_self_in_gdb] cmd_list = {cmd_list}")
    os.execvp("gdb", cmd_list)


if __name__ == '__main__':
    config_path, slave = parse_args()
    # reconsider: load gdb scope already here? or wait for main and load only if needed for test?
    try:
        import gdb
        import_all_test()
        
        main(config_path, slave)
    except ImportError:
        load_self_in_gdb()
