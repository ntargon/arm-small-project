#!/bin/bash

set -a
source .env
set +a

ELF_FILE=build/app.elf

$QEMU \
    -M xilinx-zynq-a9 \
    -kernel $ELF_FILE \
    -S \
    -s \
    -serial null \
    -monitor null \
    -nographic \
    </dev/null >/dev/null 2>&1

