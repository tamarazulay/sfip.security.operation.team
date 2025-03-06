#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2020, Intel Corporation. All rights reserved.
import sys
import logging
from runner import fuzzer_dir_path

# Log file configuration
log_file = fuzzer_dir_path / 'fuzzer.log'

# Create a custom logger
logger = logging.getLogger('fuzzer')
logger.setLevel(logging.DEBUG)  # Sets debug level

# Create handlers
file_handler = logging.FileHandler(log_file, mode='w')
stream_handler = logging.StreamHandler()

# Create formatters and add it to handlers
file_format = logging.Formatter('%(levelname)s - %(message)s')
stream_format = logging.Formatter('%(levelname)s - %(message)s')

file_handler.setFormatter(file_format)
stream_handler.setFormatter(stream_format)

# Add handlers to the logger
logger.addHandler(file_handler)
logger.addHandler(stream_handler)

def add_error_message(msg):
    logger.error(msg)
    global status
    status = False

def add_exception_message(msg):
    logger.exception(msg)
    global status
    status = False

def add_debug_message(msg):
    logger.debug(msg)

def add_info_message(msg):
    logger.info(msg)

def raise_exit_code():
    global status
    if not status:
        add_error_message(f'Test Failed, please take a look at the log file: {log_file}')
        sys.exit(1)
    else:
        add_info_message(f'Test Passed')
        sys.exit(0)
