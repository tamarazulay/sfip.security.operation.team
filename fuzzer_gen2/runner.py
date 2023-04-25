from pathlib import Path
import os
import inspect
import sys
curr_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
sys.path.append(curr_dir)
import argparse
import logging
import utils.log_wrapper as log
import features_tests

# ====================== globals ======================
global config_path
config_path = "fuzz_config.yaml"
# ====================== functions ======================

def parse_args(): 
    """
    parse command line arguments 
    """
    parser = argparse.ArgumentParser(description="the intel ese® fuzzer runner script")
    parser.add_argument("--config_path", default="fuzz_config.yaml", type=str, 
                        help="path to yaml configuration file")
    args = None
    if len(sys.argv) > 1: 
        args = parser.parse_args(sys.argv[1:])
    try:    # if reloaded with gdb scope, original argv is passed via saved_args variable
        if len(saved_args) >= 1:
            args = parser.parse_args(saved_args)
    except NameError: 
        pass
    
    global config_path
    if hasattr(args, 'config_path'):
        config_path = args.config_path

def main():
    print(f'*****************Idan Tamar************')
    print('ssssssssssssssssssssss')
    config_to_test_case = {
    "feature.manifest_flow.full_flow":features_tests.manifest_tests.manifest_fwu_full_flow_test.ManifestFwuFullFlowTest,
    "feature.manifest_flow.black_box":  features_tests.manifest_tests.manifest_fwu_test.ManifestFwuTest,
    "feature.img_layout_tests_flow.ult": features_tests.img_layout.img_layout_gdb_test.ImageLayoutGdbTest,
    "feature.img_layout_tests_flow.full_flow": features_tests.img_layout.img_layout_gdb_full_flow_test.ImageLayoutFullFlowTest,
    "feature.fpf_flow.black_box":  features_tests.fpf_tests.fpf_bbox_test.FpfBboxTest, 

    "feature.ip_com_flow.black_box":  features_tests.ip_com.ip_com_bbox_test.IpComBboxTest
    } 

    import utils.config_parser as pars
    print(config_path)
    config = pars.parse_config(config_path)
    print (config)
    # if not verify_config(): 
    #     log.add_error_message(f"configuration could not be verified valid...")
    #     log.raise_exit_code()
    
    test_case = "{}_{}".format(config.feature , config.flow)
    print(test_case)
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

def load_self_in_gdb():
    """
    reload script with gdb in scope 
    """
    log.add_debug_message("in load_self_in_gdb")
    cmd_list = ["gdb", "-batch", "-ex", f"python saved_args = {sys.argv[1:]!r}", "-ex", f'source {__file__}', "../build/efw.elf"]
    log.add_debug_message(f"load_self_in_gdb: cmd_list = {cmd_list}")
    os.execvp("gdb", cmd_list)

if __name__ == '__main__':
    parse_args()
    # reconsider: load gdb scope already here? or wait for main and load only if needed for test? 
    try:
        import gdb
        print('***************** main! *******************')
        import_all_test()
        main()
    except ImportError:
        load_self_in_gdb()
