#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2020, Intel Corporation. All rights reserved.
import sys
import logging

log_file = 'fuzzer.log'
logging.basicConfig(filename=log_file, filemode='w',
                    format='%(levelname)s - %(message)s',
                    level=logging.DEBUG)
status = True


def add_error_message(msg):
    logging.error(msg)
    print(msg)
    global status
    status = False


def add_exception_message(msg):
    logging.exception(msg)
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
        add_error_message(f'Test Failed, please take a look at the log file: {log_file}')
        sys.exit(1)
    else:
        add_info_message(f'Test Passed')
        sys.exit(0)
