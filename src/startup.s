.global _start
.global _stack_top

.section .vectors, "ax"
_start:
    b _reset
    b _undefined_instruction
    b _software_interrupt
    b _prefetch_abort
    b _data_abort
    b _reserved
    b _irq
    b _fiq

.section .text
_reset:
    ldr sp, =_stack_top
    bl _bss_init
    bl main
_stop:
    b _stop

_undefined_instruction:
    b _undefined_instruction

_software_interrupt:
    b _software_interrupt

_prefetch_abort:
    b _prefetch_abort

_data_abort:
    b _data_abort

_reserved:
    b _reserved

_irq:
    b _irq

_fiq:
    b _fiq

_bss_init:
    ldr r0, =_bss_start
    ldr r1, =_bss_end
    mov r2, #0
_bss_loop:
    cmp r0, r1
    bge _bss_done
    str r2, [r0]
    add r0, r0, #4
    b _bss_loop
_bss_done:
    bx lr
