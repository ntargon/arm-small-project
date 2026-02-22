#!/bin/bash

set -a
source .env
set +a

ELF_FILE=build/app.elf

echo "Starting QEMU"

$QEMU \
    -M xilinx-zynq-a9 \
    -kernel $ELF_FILE \
    -S \
    -s \
    -serial stdio \
    -monitor null \
    -nographic 

