.section .text.start,"ax"
.code16gcc
.globl _start
_start:
    cld
    movzwl %sp, %esp
    call game_main
    movb $0x4c, %ah
    int $0x21
