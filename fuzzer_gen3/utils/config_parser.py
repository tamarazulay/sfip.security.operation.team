#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2023, Intel Corporation. All rights reserved.

# ====================== Imports ======================
import yaml
import utils.log_wrapper as log
import collections
import types
from enum import Enum

# import all fuzzer tests
#import features_tests.manifest_tests.manifest_fwu_test

# ====================== Class/Enum ======================
class config_options:
    """
    Stores all options for a fuzzer tests - a set of configuration options matches a unique test
    """
    feature=None
    """
    Stores all data of the host
    """
    host_data = None
    """
    the feature to be fuzzed (img_layout_tests, ip_com, manifest, etc.)
    """
    flow=None
    """
    the flow used for fuzzing - ult, black-box, full-flow, etc. 
    """
    inject_method=None
    """
    the method used to inject/change input data, can either be internal (gdb etc.) or external
    """
   

    def __str__(self): 
        return f"[feature: {self.feature}, flow: {self.flow}, inject_method: {self.inject_method}, host_data: {self.host_data}]"
    def __repr__(self): 
        return f"[feature: {self.feature}, flow: {self.flow}, inject_method: {self.inject_method}, host_data: {self.host_data}]"

class feature(Enum): 
    img_layout_tests=1
    ip_com=2
    manifest=3
    fpf=4

class flow(Enum): 
    ult=1
    full_flow=2
    full_flow_and_tests=3
    black_box=4

class inject_method: 
    internal_parms=None
    external_parms=None

    def __str__(self): 
        return f"[internal_parms: {self.internal_parms}, external_parms: {self.external_parms}]"
    def __repr__(self): 
        return f"[internal_parms: {self.internal_parms}, external_parms: {self.external_parms}]"

class strategy(Enum): 
    sequincial=0
    shuffle=1
    random=2
class host_data: 
    is_smart = None
    ip=None
    host_name=None
    host_password=None
    data_model=None
    xml_path=None
    crack_path=None
    seed = None
    iter_number = None
    strategy=None
    def __str__(self): 
        return f"[is_smart:{self.is_smart}, ip: {self.ip}, host_name: {self.host_name}, \
            host_password: {self.host_password}, data_model: {self.data_model}, \
            xml_path: {self.xml_path}, crack_path: {self.crack_path}, seed: {self.seed}, \
            iter_number: {self.iter_number}, strategy: {self.strategy} ]"
    def __repr__(self): 
        return f"[is_smart:{self.is_smart}, ip: {self.ip}, host_name: {self.host_name}, \
            host_password: {self.host_password}, data_model: {self.data_model}, \
            xml_path: {self.xml_path}, crack_path: {self.crack_path}, seed: {self.seed}, \
            iter_number: {self.iter_number}, strategy: {self.strategy} ]"
    
class internal_parms: 
    ult_test_name=None
    """
    the name of the ULT test used to run the flow and generate valid input data
    """
    function_name=None
    """
    the name of the function at which fuzzer changes the input data
    """
    dynamic_data=None
    """
    the name of an attribute which the fuzzed data is dependant on (size, count, etc.) 
    """
    fuzz_parameters=None
    """
    whether function parameters are fuzzed or global data structures
    """

    fuzz_varriable=None


    def __str__(self): 
        return  f"[ult_test_name: {self.ult_test_name}, function_name: {self.function_name}, "\
                f"dynamic_data: {self.dynamic_data}, fuzz_parameters: {self.fuzz_parameters} , fuzz_varriable: {self.fuzz_varriable}]"

    def __repr__(self): 
        return  f"[ult_test_name: {self.ult_test_name}, function_name: {self.function_name}, "\
                f"dynamic_data: {self.dynamic_data}, fuzz_parameters: {self.fuzz_parameters}, fuzz_varriable: {self.fuzz_varriable}]"

class external_parms(Enum): 
    file=1
    bb=2

def is_string_instance(obj): 
    try: 
        return isinstance(obj, basestring)
    except NameError:
        return isinstance(obj, str)

def is_iterable(obj): 
    """
    is object similar to an array/list/etc. - does not check if None
    """
    return isinstance(obj, collections.abc.Iterable) and not is_string_instance(obj)

def log_add_exception_and_exit(msg: str): 
    log.add_exception_message(f"{msg}")
    log.raise_exit_code()

def yaml_get_mandatory_field_or_exit(data, field_name: str): 
    """
    get a field value from the YAML file - terminate with error if field value does not exist
    """
    field = data.get(field_name)
    if field is None:
        log_add_exception_and_exit(f"could not find {field} in YAML")
    return field

def verify_config(): 
    """
    Verify the configuration object if it is valid or not
    """
    return True    # todo

def parse_config(config_file_path: str): 
    """
    Open the YAML file. Parse the file and set the config class accordingly. 
    No validation of settings correctness.  
    """
    print('&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&&')
    # ===== Open & Read YAML Configuration File =====
    try: 
        log.add_debug_message(f"starting to parse YAML configuration file: {config_file_path}")
        with open(config_file_path, "r") as stream:
            try:
                global yaml_data
                yaml_data = yaml.safe_load(stream)
            except yaml.YAMLError as exc:
                log.add_exception_message(f'{exc}')
            if yaml_data is None:
                log_add_exception_and_exit("could not fetch data from YAML configuration file")
        log.add_debug_message(f"finished parsing YAML configuration file: {config_file_path}")
    except Exception as err:
        log_add_exception_and_exit(f'Exception!!! - Could not open/parse the YAML file \n {err}')

    # ===== Translate YAML to Fuzzer Configuration =====
    log.add_debug_message(f"starting to translate YAML configuration")
    global config
    config = config_options()
    log.add_debug_message(f"complete config option")

    # feature
    yaml_feature_name = yaml_get_mandatory_field_or_exit(yaml_data, 'feature')
    print(yaml_feature_name)
    for f in feature:
        print(f.name)

    if yaml_feature_name not in [f.name for f in feature]: 
        log_add_exception_and_exit(f"could not translate feature {yaml_feature_name} from YAML")
    config.feature = feature[yaml_feature_name]

    # flow
    yaml_flow_name = yaml_get_mandatory_field_or_exit(yaml_data, 'flow')
    if yaml_flow_name not in [f.name for f in flow]: 
        log_add_exception_and_exit(f"could not translate flow {yaml_flow_name} from YAML")
    config.flow = flow[yaml_flow_name]

    # inject_method
    yaml_inject_method = yaml_get_mandatory_field_or_exit(yaml_data, 'inject_method')
    if not is_iterable(yaml_inject_method): 
        log_add_exception_and_exit(f"could not translate inject_method {yaml_inject_method} from YAML")
    config.inject_method = inject_method()
    internal = yaml_inject_method.get('internal')
    external = yaml_inject_method.get('external')
    if internal is None and external is None:
        log_add_exception_and_exit(f"inject_method in YAML file may not be empty")

    # inject_method->internal
    if internal is not None:
        if not is_iterable(internal): 
            log_add_exception_and_exit(f"could not translate {internal} from YAML")
        config.inject_method.internal_parms = internal_parms()
        config.inject_method.internal_parms.ult_test_name = internal.get('ult_test_name')
        config.inject_method.internal_parms.function_name = internal.get('function_name')
        config.inject_method.internal_parms.dynamic_data = internal.get('dynamic_data')
        config.inject_method.internal_parms.fuzz_parameters = internal.get('fuzz_parameters')
        config.inject_method.internal_parms.fuzz_varriable = internal.get('fuzz_varriable')

    # inject_method->external
    if external is not None:
        config.inject_method.external_parms = external_parms[external]
    
    #host_data
    data = yaml_get_mandatory_field_or_exit(yaml_data, 'host_data')
    if (data is not None):
        config.host_data = host_data()
        config.host_data.is_smart = data.get('is_smart')
        config.host_data.ip = data.get('ip')
        config.host_data.host_name = data.get('host_name')
        config.host_data.host_password = data.get('password')
        config.host_data.data_model = data.get('data_model')
        config.host_data.xml_path = data.get('xml_path')
        config.host_data.crack_path = data.get('crack_path')
        config.host_data.seed = data.get('seed')
        config.host_data.iter_number = data.get('iter_number')
        temp_strategy = data.get('strategy')
        if temp_strategy is not None and temp_strategy not in [s.name for s in strategy]:
            log_add_exception_and_exit(f"could not translate strategy {temp_strategy} from YAML")
        config.host_data.strategy = temp_strategy


    log.add_debug_message(f"YAML Config = {config}")
    log.add_debug_message(f"finished translating the YAML configuration")
    return config

def get_test_runner() :#-> features_tests.test_abc.Test:
    # # todo - dynamically create function name to call
    pass
    # if (config.feature == feature.manifest and 
    #     config.flow == flow.black_box and 
    #     config.inject_method.external_parms is not None and 
    #     config.inject_method.external_parms == external_parms.bb): 
    #     return features_tests.manifest_tests.manifest_fwu_test.Manifest_fwu_test()
    #     # return features_tests.manifest_tests.manifest_fwu_test.Manifest_fwu_test(
    #     #     f"{config.flow}", f"{config.inject_method.external_parms}")

    # if (config.feature == feature.img_layout and 
    #     config.flow == flow.full_flow and 
    #     config.inject_method.internal_parms is not None): 
    #     return features_tests.img_layout_tests.img_layout_gdb_full_flow_test.ImageLayoutFullFlowTest([1])
    #     # return features_tests.img_layout.img_layout_gdb_full_flow_test.ImageLayoutFullFlowTest(
    #     #     f"{config.flow}", f"{config.inject_method.internal_parms}")
    
    # if (config.feature == feature.img_layout and 
    #     config.flow == flow.ult and 
    #     config.inject_method.internal_parms is not None and 
    #     config.inject_method.internal_parms.ult_test_name is not None): 
    #     return features_tests.img_layout_tests.img_layout_gdb_test.ImageLayoutGdbTest([1])
    #     # return features_tests.img_layout.img_layout_gdb_test.ImageLayoutGdbTest(
    #     #     f"{config.flow}", f"{config.inject_method.internal_parms}")
