"""
Fuzzer Utils
"""

import random
import socket
import smtplib
import sys
import zlib
from enum import Enum
from ctypes import c_uint8, c_uint32, c_uint16,c_uint64, Structure, memmove, sizeof, addressof

from runner import fuzzer_dir_path
from .log_wrapper import *


class TestStatus(Enum):
    """The returned status of the test"""
    TEST_PASSED = 0
    TEST_FAILED = 1
    TEST_ERROR = 2
    NO_MORE_TESTS = 3

class ProjectConfig:
    project_to_simics_script = {
        'standalone':   'run_ideal_standalone.simics',
        'mtl_s':        'run_mtl_s.simics',
        'mtl_m':        'run_mtl_m.simics',
        'lnl_m':        'run_lnl_m.simics',
        'lnl_osse':     'run_lnl_m.simics',
        'ptl_p':        'run_ptl_p.simics',
        'ptl_osse':     'run_ptl_p.simics',
    }

    ese_env_to_log_file = {
        "standalone": "esesbx.ese.qemu.log",
        "mtl"       : "mtl.ese.qemu.log",
        "lnl_m"     : "lnl.ese.qemu.log",
        "lnl_osse"  : "lnl.osse.qemu.log",
        "ptl_p"     : "ptl.ese.qemu.log",
        "ptl_osse"  : "ptl.osse.qemu.log"
    }

    feedback_env_to_cpu = {
        "standalone": "esesbx.ese.processor0.core[0][0]",
        "mtl"       : "esesbx.ese.processor0.core[0][0]",
        "lnl_m"     : "lnl.mb.south.ese.processor0.core[0][0]",
        "lnl_osse"  : "lnl.mb.south.osse.processor0.core[0][0]",
        "ptl_p"     : "ptl.mb.south.ese.processor0.core[0][0]",
        "ptl_osse"  : "ptl.mb.south.osse.processor0.core[0][0]"
    }

class MyRandom:
    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(MyRandom, cls).__new__(cls)
            cls.instance.seed = random.randrange(sys.maxsize)
            cls.instance.rng = random.Random(cls.instance.seed)
        return cls.instance

class Argument:
    def __init__(self, arg_name, arg_type, arg_value):
        self.name = arg_name
        self.type = arg_type
        self.value_data_list = arg_value    # type, size, address, value
        self.old_value = 0
        self.is_fuzzed = False

class FlowToFuzz:
    def __init__(self, flow_name, dynamic_data="", ult_name="",
                 is_fuzz_parameters=True, fuzz_variable="", feature=""):
        self.flow_name = str(flow_name)
        self.ult_name = str(ult_name)
        self.is_fuzz_parameters = is_fuzz_parameters
        self.fuzz_variable = str(fuzz_variable)
        self.dynamic_data = str(dynamic_data)
        self.args = []
        self.feature = feature

    def store_args(self, args):
        for arg in args:
            add_info_message(f'[store_args] {arg.name},{arg.type}, {arg.value_data_list}')
            self.args.append(Argument(arg.name,arg.type, arg.value_data_list))

class BpdtHeader(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('signature', c_uint32),
        ('descriptor_count', c_uint16),
        ('version', c_uint8),
        ('bpdt_config', c_uint8),
        ('crc32', c_uint32),
        ('ifwi_version', c_uint32),
        ('reserved', c_uint32 * 2)
    ]

class BpdtEntry(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('type', c_uint32),
        ('sub_partition_offset', c_uint32),
        ('sub_partition_length', c_uint32)
    ]

class CpdHeader(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('header_marker', c_uint32),
        ('num_of_entries', c_uint32),
        ('header_version', c_uint8),
        ('entry_version', c_uint8),
        ('header_length', c_uint8),
        ('rsvd', c_uint8),
        ('partition_name', c_uint32),
        ('crc32', c_uint32)
    ]

class CpdEntry(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('name', c_uint8 * 12),
        ('offset', c_uint32),
        ('length', c_uint32),
        ('reserved', c_uint32)
    ]

class CpdExtHeader(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('version', c_uint32),
        ('size', c_uint32),
        ('num_of_extensions', c_uint32),
        ('reserved', c_uint32),
        ('reserved', c_uint8*8),
        ('crc32', c_uint32)
    ]

class CpdExtInfo(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('ext_type', c_uint32),
        ('ext_size', c_uint32),
        ('ip_version', c_uint64),
        ('ip_svn', c_uint32),
        ('device_id', c_uint64 * 16),
        ('reserved', c_uint8 * 16)
    ]

class ManifestHdr(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('hdr_part1', c_uint8 * 24),
        ('manifest_size', c_uint32),
        ('hdr_part2', c_uint8 * 100),
        ('rsa_pub_key', c_uint8 * 384),
        ('exp', c_uint32),
        ('sign', c_uint8 * 384)
    ]

class ManifestExt(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('extension_type', c_uint32),
        ('extension_length', c_uint32),
        ('package_name', c_uint32),
        ('vcn', c_uint32),
        ('svn', c_uint32),
        ('partition_usage', c_uint8 ),
        ('rsvd', c_uint8 ),
        ('fw_type', c_uint8),
        ('fw_sub_type', c_uint8),
        ('num_of_modules', c_uint8),
        ('reserved', c_uint8*15)
    ]

class ManifestExtModule(Structure):
    '''structure'''
    _pack_ = 1
    _fields_ = [
        ('name', c_uint8 * 12),
        ('type', c_uint8),
        ('hash_algo', c_uint8),
        ('reserved', c_uint16),
        ('metadata_size', c_uint32),
        ('metadata_hash', c_uint8*48)
    ]

def get_ese_image_from_spi_image(image_path):
    # Parse SPI_image file to get the ese region and save this as region as ese_image.bin file
    with open(image_path, 'rb') as spi_img:
        spi_img.seek(0x48)
        cse_start = int.from_bytes(spi_img.read(2), byteorder='little')

        spi_img.seek((cse_start * 0x1000) + 0x20)
        bpdt1_offset = spi_img.read(4)
        bpdt1_size = spi_img.read(4)
        bpdt1_offset = int.from_bytes(bpdt1_offset, byteorder='little')
        bpdt1_size = int.from_bytes(bpdt1_size, byteorder='little')

        ese_bpdt_address_in_file = (cse_start * 0x1000) + bpdt1_offset
        spi_img.seek(ese_bpdt_address_in_file)
        with open('ese_image.bin', 'wb') as ese_img:
            ese_img.write(spi_img.read(bpdt1_size))

    split_features_into_bin_files()

def split_features_into_bin_files():
    add_info_message("[split_features_into_bin_files] Creating bin files from the ese_image")
    offset_and_length = {}

    with open(fuzzer_dir_path / 'ese_image.bin', 'rb+') as ese_img:
        bpdt_header = BpdtHeader()
        bpdt_entries = []
        ese_img.readinto(bpdt_header)
        bpdt_bin_path = fuzzer_dir_path / 'data' / 'bpdt' / 'bpdt.bin'
        with open(bpdt_bin_path, 'wb+') as f_img:
            f_img.write(bpdt_header)
            for x in range(bpdt_header.descriptor_count):
                bpdt_entry = BpdtEntry()
                ese_img.readinto(bpdt_entry)
                bpdt_entries.append(bpdt_entry)
                f_img.write(bpdt_entry)

        ese_img.seek(bpdt_entries[0].sub_partition_offset)

        bpdt_dm_length = sizeof(BpdtHeader) + bpdt_header.descriptor_count * sizeof(BpdtEntry)
        offset_and_length["BPDT_DM"] = {"length": bpdt_dm_length, "offset": 0}
        cpd_header = CpdHeader()
        cpd_entries = []
        ese_img.readinto(cpd_header)
        cpd_bin_path = fuzzer_dir_path / 'data' / 'cpd' / 'cpd.bin'
        with open(cpd_bin_path, 'wb+') as f_img:
            f_img.write(cpd_header)
            for x in range(cpd_header.num_of_entries):
                cpd_entry = CpdEntry()
                ese_img.readinto(cpd_entry)
                cpd_entries.append(cpd_entry)
                f_img.write(cpd_entry)
            cpd_ext_header = CpdExtHeader()
            ese_img.readinto(cpd_ext_header)
            f_img.write(cpd_ext_header)
            cpd_header_info = CpdExtInfo()
            ese_img.readinto(cpd_header_info)
            f_img.write(cpd_header_info)
        cpd_file_size = sizeof(CpdHeader) + cpd_header.num_of_entries * sizeof(CpdEntry)\
                        + sizeof(CpdExtHeader) + sizeof(CpdExtInfo)
        offset_and_length["CPD_DM"] = {"length": cpd_file_size,
                                       "offset": bpdt_entries[0].sub_partition_offset}
        manifest_offset = ese_img.tell()

        manifest_header = ManifestHdr()
        manifest_ext = ManifestExt()
        ese_img.readinto(manifest_header)
        ese_img.readinto(manifest_ext)
        mfst_bin_path = fuzzer_dir_path / 'data' / 'mfst' / 'manifest.bin'
        with open(mfst_bin_path, 'wb+') as f_img:
            f_img.write(manifest_header)
            f_img.write(manifest_ext)
            for x in range(manifest_ext.num_of_modules):
                manifest_ext_module = ManifestExtModule()
                ese_img.readinto(manifest_ext_module)
                f_img.write(manifest_ext_module)
        offset_and_length["MANIFEST_DM"] = {"length": sizeof(ManifestHdr) + sizeof(ManifestExt) +\
                                            sizeof(ManifestExtModule)*manifest_ext.num_of_modules,
                                            "offset": manifest_offset}
        add_info_message(f'[split_features_into_bin_files] Features in ese file: \
                            {offset_and_length}')
        return offset_and_length

def send_mail(msg):
    smtp_server='smtp.intel.com'
    from_addr='secop@intel.com'
    to_addr=['idan.mashriki@intel.com']
    msg = msg + f'\n\nHost name: {socket.gethostname()}'

    server = smtplib.SMTP(smtp_server,25)
    for to in to_addr:
        server.sendmail(from_addr, to, msg)
    server.quit()

def send_mail_in_exception(folder_name, data):
    msg = f'''
ESE Fuzzer found an issue!!! :)

Hello!
Please take a look, the log exists under {folder_name} folder.\n\nHost Name: {data.host_data.ip}\n\n\n\nData: {data}.
'''
    send_mail(msg)

def find_file_in_dir(directory_path, file_name, extension=None):
    # Create a Path object for the directory
    
    # Prepare the search pattern
    search_pattern = "**/*"
    if extension:
        search_pattern += f".{extension}"

    # Search for the file using rglob, which recursively searches for the pattern
    for file_path in directory_path.rglob(search_pattern):
        # Check if the file name contains the specified file_name
        if file_name in file_path.name:
            # Return the first match as a Path object
            return file_path
    
    # Return None if no file is found
    return None

def crc32_for_bytes_list(byte_list):
    '''Calculate CRC32 checksum'''
    return zlib.crc32(byte_list)

class _manuf_cfg_header_t_no_data(Structure):
    _fields_ = [
        ('version', c_uint8),
        ('reserved', c_uint8 * 3),
        ('header_crc', c_uint32),
        ('size', c_uint32),
        ('data_crc', c_uint32),
    ]

    def bytes_to_struct(self,buffer_bytes):
        try:
            struct_instance = _manuf_cfg_header_t_no_data()
            offset = 0

            struct_instance.version = c_uint8.from_buffer_copy(buffer_bytes, offset).value
            offset += sizeof(c_uint8)

            memmove(addressof(struct_instance.reserved),
                    buffer_bytes[offset:],
                    sizeof(struct_instance.reserved))
            offset += sizeof(struct_instance.reserved)

            struct_instance.header_crc = c_uint32.from_buffer_copy(buffer_bytes, offset).value
            offset += sizeof(c_uint32)

            struct_instance.size = c_uint32.from_buffer_copy(buffer_bytes, offset).value
            offset += sizeof(c_uint32)

            struct_instance.data_crc = c_uint32.from_buffer_copy(buffer_bytes, offset).value

            return struct_instance

        except Exception as e:
            add_exception_message(f'[_manuf_cfg_header_t_no_data][bytes_to_struct] {e}')

class _manuf_cfg_header_t_with_data(Structure):
    _fields_ = []

    def __init__(self, size, data_offset):
        self.data = (c_uint8 * size)()
        self.size = size
        self.data_offset = data_offset
        # Update _fields_ to include the dynamic field
        self._fields_ = [
            ('data', c_uint8 * size),
        ]

    def bytes_to_struct(self, buffer_bytes):
        try:
            struct_with_data = _manuf_cfg_header_t_with_data(self.size, self.data_offset)
            memmove(addressof(struct_with_data.data),
                    buffer_bytes[self.data_offset: self.data_offset + struct_with_data.size],
                    struct_with_data.size)

            return struct_with_data
        except Exception as e:
            add_exception_message(f'[_manuf_cfg_header_t_with_data][bytes_to_struct] {e}')

def extract_data_from_bin_file(bin_file, dict_from_map):
    offset1 = dict_from_map.get("offset1", None)
    data_size = dict_from_map.get("data_size")

    with open(bin_file, 'rb+') as f_img:
        f_img.seek(offset1)
        metadata = f_img.read(data_size)

    return metadata

def save_ese_log_copy(ese_log):
    try:
        with open(ese_log, 'r') as f:
            log = f.read()
            with open('ese_log_with_exception.log', 'w') as f_copy:
                f_copy.write(log)

        add_info_message("[save_ese_log_copy] ESE log copy saved successfully!")
    except Exception as e:
        add_exception_message(f'[save_ese_log_copy] {e}')
