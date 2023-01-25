#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2020, Intel Corporation. All rights reserved.
import sys
import os
import logging

log_file = os.path.join('..', 'output')
if not os.path.exists(log_file):
    os.makedirs(log_file)
log_file = os.path.join(log_file, 'compilation_flag_tool_log.log')
logging.basicConfig(filename=log_file, filemode='w',
                    format='%(levelname)s - %(message)s',
                    level=logging.WARNING)
status = True


def add_error_message(msg):
    logging.error(msg)
    print(msg)
    global status
    status = False
    raise_exit_code()

def add_exception_message(msg):
    logging.exception(msg, exc_info=False)
    print(msg)
    global status
    status = False


def add_debug_message(msg):
    logging.debug(msg)


def add_info_message(msg):
    logging.info(msg)
    print(msg)


def raise_exit_code():
    global status
    if not status:
        add_info_message('=======================================')
        add_exception_message(f'| [!] Test Failed, please take a look at the log file: {log_file}')
        add_info_message('=======================================')
        sys.exit(1)
    else:
        add_info_message('=======================================')
        add_info_message(f'| [*] Test Passed')
        add_info_message('=======================================')
        sys.exit(0)
