import sys
import os
import logging


status = True
log_file = ''


def init_logger(filename):
    global log_file

    log_file = filename
    
    logging.basicConfig(filename=log_file, filemode='a',
                        format='[Signing-Automation] %(asctime)s %(levelname)-7.7s %(message)s',
                        datefmt='%d-%m-%Y %H:%M:%S',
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


def raise_exit_code(force_status=status):
    sys.exit(force_status)
