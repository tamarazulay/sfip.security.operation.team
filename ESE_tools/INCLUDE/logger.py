#!/usr/bin/env python3
# SPDX-License-Identifier: @license-place-holder@
# Copyright (c) 2020, Intel Corporation. All rights reserved.
import sys
import os
import logging
import time


status = True
log_file = ''
start = None

def init_logger(filename):
    global start
    global log_file

    start = time.time()
    log_file = filename
    
    dir_path = os.path.dirname(filename)
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)
    
    logging.basicConfig(filename=log_file, filemode='w',
                        format='%(levelname)s - %(message)s',
                        level=logging.DEBUG
    )


def error(msg):
    logging.error(msg)
    print(f'| [!] {msg}')
    global status
    status = False
    raise_exit_code()


def exception(msg):
    logging.exception(msg, exc_info=False)
    print(f'| [*] {msg}')
    global status
    status = False


def debug(msg):
    logging.debug(msg)
    print(f'| [+] {msg}')


def info(msg):
    logging.info(msg)
    print(f'| [-] {msg}')


def raise_exit_code(force_status = None):
    global status

    if force_status != None:
        status = force_status

    end = time.time()
    test_time = f'{(end - start):.2f}'
    
    print()
    if not status:
        print("=======================================")
        exception(f"Test Failed, please take a look at the log file: {log_file} or run with '--debug'")
        info(f"Elapsed time: {test_time} seconds")
        print("=======================================")
        sys.exit(1)
    else:
        print('=======================================')
        info(f'Test Passed')
        info(f"Elapsed time: {test_time} seconds")
        print('=======================================')
        sys.exit(0)
