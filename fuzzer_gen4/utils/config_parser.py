# Copyright (c) 2023, Intel Corporation. All rights reserved.

# ====================== Imports ======================
import yaml
import collections
import random
from enum import Enum
from pprint import pformat

from runner import root_dir_path, fuzzer_dir_path
import utils.log_wrapper as log

# ====================== Class/Enum ======================
class config_options:
    """
    Stores all options for a fuzzer tests - a set of configuration options matches a unique test
    """
    feature = None
    host_data = None
    flow = None
    inject_method = None
    fuzzer_type = None
    project = None
    is_simics_coverage = None

    def __str__(self): 
        return pformat(vars(self), indent=4)
    def __repr__(self): 
        return pformat(vars(self), indent=4)

class feature(Enum):
    """feature"""
    img_layout_tests=1
    ip_com=2
    manifest=3
    fpf=4
    heci=5
    storage = 6
    osse_bpdt = 7
    osrt_cpd = 8
    osrt_mfst= 9
    ossr_cpd = 10
    ossr_mfst = 11
    oskm_cpd = 12
    oskm_mfst = 13
    layout_pointer = 14
    bpdt = 15
    cpd = 16
    oem_manifest = 17
    oem_debug_unlock = 18
    uep = 19
    spdm_get_capabilities = 20
    spdm_negotiate_algo = 21
    spdm_get_measurements_unsigned = 22
    spdm_get_measurements_signed = 23
    heci_client_full_message = 24
    tdx_cert_chain = 25
    tdx_template = 26
    tdx_certify_key = 27
    empty_test = 28

class fuzzer_type(Enum):
    """fuzzer_type"""
    peach_afl = 0
    peach_smart = 1
    peach_semi_smart = 2
    local_bit_flipping = 3

class flow(Enum):
    """flow"""
    ult=1
    full_flow=2
    full_flow_and_tests=3
    black_box=4
    standalone=5

class inject_method:
    """inject_method"""
    internal_parms = None
    external_parms = None

    def __str__(self):
        return pformat(vars(self), indent=4)
    def __repr__(self):
        return pformat(vars(self), indent=4)

class strategy(Enum):
    """strategy"""
    sequential = 0
    shuffle = 1
    random = 2

class PeachConfiguration:
    """Peach Configuration"""
    is_smart = None
    is_simics_feedback = None
    is_feedback = None
    is_simics_cpp_feedback = None
    is_semi_smart = None

class HostData:
    """Host Data"""
    is_peach = None
    peach_configuration = None
    ip = None
    host_name = None
    host_password = None
    data_model = None
    xml_path = None
    crack_path = None
    seed = None
    iter_number = None
    strategy = None
    instrument = None
    log_server_ip: None
    log_server_host_name: None
    log_server_password: None
    is_coverage_cpp_device = None
    ngram_size = None

    def __str__(self):
        return pformat(vars(self), indent=4)

    def __repr__(self):
        return pformat(vars(self), indent=4)

class internal_parms:
    ult_test_name = None    # the name of the ULT test used to run the flow
    function_name = None    # the name of the function at which fuzzer changes the input data
    dynamic_data = None
    fuzz_parameters = None  # whether function parameters are fuzzed or global data structures
    fuzz_varriable = None   # fuzzed data dependent on this attribute (size, count, etc.)

    def __str__(self):
        return pformat(vars(self), indent=4)

    def __repr__(self):
        return pformat(vars(self), indent=4)

class external_parms(Enum):
    """external_parms"""
    file = 1
    bb = 2

def is_iterable(obj):
    """
    is object similar to an array/list/etc. - does not check if None
    """
    return isinstance(obj, collections.abc.Iterable) and not isinstance(obj, str)

def log_add_exception_and_exit(msg: str):
    """log_add_exception_and_exit"""
    log.add_exception_message(msg)
    log.raise_exit_code()

def yaml_get_mandatory_field_or_exit(data, field_name: str):
    """
    get a field value from the YAML file - terminate with error if field value does not exist
    """
    field = data.get(field_name, None)
    if field is None:
        log_add_exception_and_exit(f"[ConfigParser] Could not find {field} in YAML")
    return field

def verify_config():
    """
    Verify the configuration object if it is valid or not
    """
    return True

def parse_config(args):
    """
    Open the YAML file. Parse the file and set the config class accordingly. 
    No validation of settings correctness.  
    """
    log.add_info_message('[ConfigParser] Starting to parse Yaml Configuration file')
    # ===== Open & Read YAML Configuration File =====
    try:
        with open(args.get("config_path"), "r") as stream:
            global yaml_data
            yaml_data = yaml.safe_load(stream)
            if yaml_data is None:
                log_add_exception_and_exit('[ConfigParser] Could not open/parse the YAML file')

        credentials_file_path = fuzzer_dir_path / 'credentials.yaml'
        with open(credentials_file_path, "r") as stream:
            global credentials_data
            credentials_data = yaml.safe_load(stream)
            if credentials_data is None:
                log_add_exception_and_exit('[ConfigParser] Could not open/parse the YAML file')

    except Exception as err:
        log_add_exception_and_exit(f'[ConfigParser] Could not open/parse the YAML file\n{err}\n\nPlease Verify {credentials_file_path} Exists!')

    # ===== Translate YAML to Fuzzer Configuration =====
    global config
    config = config_options()

    # feature
    yaml_feature_name = yaml_get_mandatory_field_or_exit(yaml_data, 'feature')

    if yaml_feature_name not in [f.name for f in feature]: 
        log_add_exception_and_exit(f"[ConfigParser] Could not translate feature {yaml_feature_name} from YAML")
    config.feature = feature[yaml_feature_name]

    # flow
    yaml_flow_name = yaml_get_mandatory_field_or_exit(yaml_data, 'flow')
    if yaml_flow_name not in [f.name for f in flow]:
        log_add_exception_and_exit(f"[ConfigParser] Could not translate flow {yaml_flow_name} from YAML")
    config.flow = flow[yaml_flow_name]

    # inject_method
    yaml_inject_method = yaml_get_mandatory_field_or_exit(yaml_data, 'inject_method')
    if not is_iterable(yaml_inject_method): 
        log_add_exception_and_exit(f"[ConfigParser] Could not translate inject_method {yaml_inject_method} from YAML")
    config.inject_method = inject_method()
    internal = yaml_inject_method.get('internal', None)
    external = yaml_inject_method.get('external', None)
    if internal is None and external is None:
        log_add_exception_and_exit("[ConfigParser] inject_method in YAML file may not be empty")

    # inject_method->internal
    if internal is not None:
        if not is_iterable(internal): 
            log_add_exception_and_exit(f"[ConfigParser] Could not translate internal inject_method {internal} from YAML")
        config.inject_method.internal_parms = internal_parms()
        config.inject_method.internal_parms.ult_test_name = internal.get('ult_test_name')
        config.inject_method.internal_parms.function_name = internal.get('function_name')
        config.inject_method.internal_parms.dynamic_data = internal.get('dynamic_data')
        config.inject_method.internal_parms.fuzz_parameters = internal.get('fuzz_parameters')
        config.inject_method.internal_parms.fuzz_varriable = internal.get('fuzz_varriable')

    # inject_method->external
    if external is not None:
        config.inject_method.external_parms = external_parms[external]

    # get project field, set standalone as default
    config.project = yaml_data.get('project', 'standalone')
    config.is_simics_coverage = yaml_data.get('is_simics_coverage', False)

    # host_data
    data = yaml_get_mandatory_field_or_exit(yaml_data, 'host_data')
    if data:
        host_data = HostData()
        host_data.is_master = not args.get("slave", False)
        host_data.peach_configuration = data.get('peach_configuration')
        host_data.is_peach = data.get('is_peach')
        host_data.data_model = data.get('data_model')

        host_data.xml_path = data.get('xml_path')
        host_data.xml_path = fuzzer_dir_path / host_data.xml_path

        host_data.crack_path = data.get('crack_path')
        if host_data.crack_path:
            host_data.crack_path = [fuzzer_dir_path / path for path in host_data.crack_path]

        host_data.is_coverage_cpp_device = data.get('is_coverage_cpp_device')
        host_data.ngram_size = data.get('ngram_size', 0)
        host_data.is_asan = args.get("asan")

        host_data.instrument = data.get('instrument', 'None')

        if args.get("instrument", None):
            host_data.instrument = args["instrument"]

        host_data.seed = data.get('seed')
        if host_data.seed is None:
            log.add_info_message('[ConfigParser] Seed not provided, Seed will be randomly selected')
            host_data.seed = str(random.randint(0, (2**31)-1))
        else:
            host_data.seed = str(host_data.seed)

        if args.get("seed", None):
            host_data.seed = str(args["seed"])

        host_data.iter_number = str(data.get('iter_number', 0))

        if args.get("iter_number", None):
            host_data.iter_number = str(args["iter_number"])

        temp_strategy = data.get('strategy')
        if temp_strategy and temp_strategy not in [s.name for s in strategy]:
            log_add_exception_and_exit(f"[ConfigParser] Could not translate strategy {temp_strategy} from YAML")
        host_data.strategy = temp_strategy

        host_data.ip =                  yaml_get_mandatory_field_or_exit(credentials_data,
                                                                         'ip')
        host_data.host_name =           yaml_get_mandatory_field_or_exit(credentials_data,
                                                                         'host_name')
        host_data.host_password =       yaml_get_mandatory_field_or_exit(credentials_data,
                                                                         'password')
        host_data.log_server_ip =       yaml_get_mandatory_field_or_exit(credentials_data,
                                                                         'log_server_ip')
        host_data.log_server_password = yaml_get_mandatory_field_or_exit(credentials_data,
                                                                         'log_server_password')
        host_data.log_server_host_name = yaml_get_mandatory_field_or_exit(credentials_data,
                                                                          'log_server_host_name')

        config.host_data = host_data
        if host_data.is_peach:
            if sum(value for value in host_data.peach_configuration.values() if value) != 1:
                log.add_exception_message('in Config *peach_configuration* - More than one value is True')
                exit(1)

            if host_data.peach_configuration['is_feedback'] or\
                host_data.peach_configuration['is_simics_feedback'] or\
                host_data.peach_configuration['is_simics_cpp_feedback']:
                log.add_info_message('***Peach AFL***')
                config.fuzzer_type = fuzzer_type.peach_afl
            elif host_data.peach_configuration['is_smart']:
                log.add_info_message('***Peach Smart***')
                config.fuzzer_type = fuzzer_type.peach_smart
            elif host_data.peach_configuration['is_semi_smart']:
                log.add_info_message('***Peach Semi Smart***')
                config.fuzzer_type = fuzzer_type.peach_semi_smart
        else:
            log.add_info_message('***Local Bit Fliping***')
            config.fuzzer_type = fuzzer_type.local_bit_flipping

    log.add_info_message(f"[ConfigParser] YAML Config =\n{config}")
    log.add_info_message("[ConfigParser] Finished parsing YAML configuration file")
    return config
