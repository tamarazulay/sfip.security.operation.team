#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (C) 2020-2023 Intel Corporation
# Run a command
rm -fr build
rm -fr build_no_instru

./build.sh -o build -c release  -u aslr -d sancov -comp clang
if [ $? -eq 0 ]; then
    echo OK
else
    echo FAIL
    exit
fi

#FIXME: temporal w/a
${CC} --version > /dev/null 2>&1 || export CC=gcc-10
./build.sh -o build_no_instru -c release -u aslr -comp ${CC}
if [ $? -eq 0 ]; then
    echo OK
else
    echo FAIL
    exit
fi
