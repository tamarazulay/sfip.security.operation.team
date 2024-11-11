# INTEL CONFIDENTIAL
#
# Copyright (C) 2023 Intel Corporation
#
# This software and the related documents are Intel copyrighted materials,
# and your use of them is governed by the express license under which
# they were provided to you ("License").
# Unless the License provides otherwise, you may not use, modify, copy,
# publish, distribute, disclose or transmit this software or the related
# documents without Intel's prior written permission.
#
# This software and the related documents are provided as is,
# with no express or implied warranties,
# other than those that are expressly stated in the License.

import sys
import os
import ctypes
from enum import IntEnum

from base_test import TestRes, EFW_BASE

sys.path.append(str(EFW_BASE.joinpath('cicd', 'e2e_tests')))
sys.path.append(str(EFW_BASE.joinpath('core', 'fw', 'tests', 'heci_e2e')))
tdx_utils_path = EFW_BASE.joinpath('apps', 'tdx', 'tests', 'utils')
sys.path.append(str(tdx_utils_path))

from ci_utils.ci_utils_simics import CiUtilsSimics as ci_utils, SimLogObj

from log import test_assert

from ese_heci_exerciser.heci_exerciser import AbstractClient
from ese_heci_exerciser.heci_aux import HeciAux

try:
    from cli import *
    from simics import *
    import cli
except:
    pass

current_directory = os.path.dirname(os.path.abspath(__file__))
folder_to_include = os.path.join(current_directory, 'ese_heci_exerciser')
sys.path.append(folder_to_include)

cert_template_bin_path = tdx_utils_path/'tdx_attest_cert_template'/'tdx_cert_template_rsa_signed.bin'
certify_key_bin_path = tdx_utils_path/'tdx_attest_certify_key'/'tdx_attest_certify_key.bin'

class CmdId(IntEnum):
   GET_PROTOCOL_VERSION = 0x800000C0
   CERTIFY_KEY          = 0x800000C1
   GET_CERT_CHAIN       = 0x800000C2
   LD_CERT_TEMPLATE     = 0x800000C3

TDX_HECI_CLIENT_ID  = 0x1
TDX_ATTEST_STATUS_SUCCESS = 0x0
TDX_ATTEST_RESP_MAX_SIZE = 0x2000
TDX_ATTEST_CERT_CHAIN_REQ_MAX_LENGTH = 0xFFFF

class TdxCmdReqHdr(ctypes.LittleEndianStructure):
    _pack_ = 1
    _fields_ = [
        ('cmd_id', ctypes.c_uint32),
        ('rsrvd' , ctypes.c_uint32),
        ('size'  , ctypes.c_uint32),
    ]

class TdxCmdRespHdr(ctypes.LittleEndianStructure):
    _pack_ = 1
    _fields_ = [
        ('cmd_id', ctypes.c_uint32),
        ('status', ctypes.c_uint32),
        ('size'  , ctypes.c_uint32),
    ]

class GetCertChainPayloadReq(ctypes.LittleEndianStructure):
    _pack_ = 1
    _fields_ = [
        ('offset', ctypes.c_uint16),
        ('length', ctypes.c_uint16),
        ('reserved', ctypes.c_uint32),
    ]

class GetCertChainPayloadResp(ctypes.LittleEndianStructure):
        _pack_ = 1
        _fields_ = [
            ('portion_len', ctypes.c_uint16),
            ('remainder_len', ctypes.c_uint16),
            ('cert_chain', ctypes.c_uint8 * TDX_ATTEST_RESP_MAX_SIZE)
        ]

def construct_tdx_heci_message(header_type, payload_size=0):
    '''
    Constructs a TDX command to Req or Resp
    Args:
        header_type: The cmd header type (req or resp)
        payload_size: The payload size.
    Returns:
        The constructed TDX message
    '''
    class TdxHeciCmd(ctypes.Union):
        class BITS(ctypes.LittleEndianStructure):
            _pack_ = 1
            _fields_ = [
                ('header', header_type),
                ('payload', payload_size * ctypes.c_uint8),
            ]
        _anonymous_ = ('s',)
        _fields_ = [('s', BITS), ('val', ctypes.c_uint8 * ctypes.sizeof(BITS))]

        def __str__(self):
            return bytes(self).hex()

    return TdxHeciCmd()

def build_req_msg_hdr(size, cmd_id):
    tdx_heci_msg = construct_tdx_heci_message(TdxCmdReqHdr, size)
    tdx_heci_msg.header.cmd_id = cmd_id
    tdx_heci_msg.header.size = ctypes.sizeof(tdx_heci_msg.s)
    return tdx_heci_msg

class HeciMsgExchange(AbstractClient):
    def send(self, tdx_msg_req):
        self.ex.send_msg(tdx_msg_req, TDX_HECI_CLIENT_ID, host_id=7)

    def receive(self, resp_size):
        tdx_msg_resp = construct_tdx_heci_message(TdxCmdRespHdr, resp_size)
        heci_msg = HeciAux.construct_heci_message(type(tdx_msg_resp))
        return self.ex.receive_msg(heci_msg).payload

def send_receive(tdx_msg_req, resp_size):
    heci_msg = HeciMsgExchange()
    heci_msg.send(tdx_msg_req)

    res = ci_utils.wait_for_log(SimLogObj.ese_con,'tdx_attest_ev_hdlr_heci_msg_avail: heci response was sent successfully', 500)
    if not test_assert(res, failure_msg='timeout reached'):
        return TestRes.FAILED

    tdx_msg_resp = heci_msg.receive(resp_size)
    if not test_assert(ctypes.sizeof(tdx_msg_resp) >= ctypes.sizeof(TdxCmdRespHdr), failure_msg='invalid resp min size'):
        return TestRes.FAILED
    if not test_assert(tdx_msg_req.header.cmd_id == tdx_msg_resp.header.cmd_id, failure_msg='req and resp cmd id mismatch') or \
       not test_assert(tdx_msg_resp.header.status == TDX_ATTEST_STATUS_SUCCESS, failure_msg='resp status failure'):
        return TestRes.FAILED
    return tdx_msg_resp

def tdx_command(file_path, cmd_id, fuzz=True):
    if fuzz:
        file_path = 'testcase.bin'
    print('\n\n')
    print(file_path)
    print('\n\n')
    with open(file_path, 'rb') as f:
        bin_data = f.read()
    
    tdx_heci_msg = build_req_msg_hdr(len(bin_data), cmd_id)
    tdx_heci_msg.payload = (ctypes.c_uint8 * len(bin_data))(*bin_data)
    resp = send_receive(tdx_heci_msg, TDX_ATTEST_RESP_MAX_SIZE)
    return resp

# Simics WA for ptl and standalone, key should be not zero
def set_report_mac_key(value = 1):
        if (simenv.system.name != 'esesbx'):
            ese_path = f'{simenv.system.name}.mb.south'
        else:
            ese_path = simenv.system.name
        for i in range(0, 8):
            cli.run_command(f"{ese_path}.ese.gsk_ucode_ese.bank.host_regs->H_UCODE2ESE_STATUSx_REG0[{i}] = {value}")

def get_cert_chain_payload():
    # instead of constructing tdx_heci_msg, read it from cert_chain.bin
    testcase_path = EFW_BASE / 'simics_logs' / 'testcase.bin'
    with open(testcase_path, 'rb') as f:
        bin_data = f.read()

    tdx_heci_msg = build_req_msg_hdr(len(bin_data), CmdId.GET_CERT_CHAIN)
    tdx_heci_msg.payload = (ctypes.c_uint8 * len(bin_data))(*bin_data)

    resp = send_receive(tdx_heci_msg, TDX_ATTEST_RESP_MAX_SIZE)
    if not test_assert(resp != TestRes.FAILED, failure_msg='send receive failure'):
        return TestRes.FAILED, bytes()

    # Resp validations
    if not test_assert(resp.header.size > ctypes.sizeof(resp.header) + 2 * ctypes.sizeof(ctypes.c_uint16),
                        failure_msg='invalid resp: header size should contain at least header, portion and remainder fields'):
        return TestRes.FAILED, bytes()

    # Convert resp payload
    chain_resp = GetCertChainPayloadResp()
    ctypes.memmove(ctypes.addressof(chain_resp), resp.payload, len(resp.payload))

    if(chain_resp.remainder_len != 0):
        print(f'invalid remainder length: {chain_resp.remainder_len}. should be 0 for the gotten offset and length')
        return TestRes.FAILED, bytes()

    portion_expected_len = resp.header.size - ctypes.sizeof(resp.header) - 2 * ctypes.sizeof(ctypes.c_uint16)
    if(chain_resp.portion_len != portion_expected_len):
        print(f'invalid portion length: {chain_resp.portion_len} expected len: {portion_expected_len}')
        return TestRes.FAILED, bytes()

    return TestRes.PASSED, bytes(chain_resp.cert_chain[:chain_resp.portion_len])

def certify_key_info_cmd():
    set_report_mac_key()
    resp = tdx_command(cert_template_bin_path, CmdId.LD_CERT_TEMPLATE, fuzz=False)
    if not test_assert(resp != TestRes.FAILED, failure_msg='send receive failure'):
        return TestRes.FAILED, bytes()

    if not test_assert(resp.header.size == ctypes.sizeof(TdxCmdRespHdr), failure_msg='invalid resp msg size'):
        return TestRes.FAILED, bytes()

    resp = tdx_command(certify_key_bin_path, CmdId.CERTIFY_KEY)
    if not test_assert(resp != TestRes.FAILED, failure_msg='send receive failure'):
        return TestRes.FAILED, bytes()

    if not test_assert(resp.header.size > ctypes.sizeof(TdxCmdRespHdr), failure_msg='invalid resp msg size'):
        return TestRes.FAILED, bytes()

    return TestRes.PASSED, bytes(resp.payload[:resp.header.size - 12])

def set_lock_bit(value = 1):
        cli.run_command(f"$system.mb.south.ese.gsk_ucode_ese.bank.host_regs->H_UCODE2ESE_STATUSx_REG0[10] = {value}")
