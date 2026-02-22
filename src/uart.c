#define UART0_BASE 0xE0000000
#define UART_CR    (*(volatile unsigned int *)(UART0_BASE + 0x00))
#define UART_MR    (*(volatile unsigned int *)(UART0_BASE + 0x04))
#define UART_SR    (*(volatile unsigned int *)(UART0_BASE + 0x2C))
#define UART_FIFO  (*(volatile unsigned int *)(UART0_BASE + 0x30))
#define UART_BDIV  (*(volatile unsigned int *)(UART0_BASE + 0x34))

#define UART_CR_TXEN  (1 << 4)
#define UART_CR_TXRES (1 << 1)
#define UART_CR_RXRES (1 << 0)
#define UART_SR_TXFULL (1 << 11)
#define UART_MR_8N1   (0 << 0)

void uart_init(void) {
    UART_CR = UART_CR_TXRES;
    UART_CR = 0;
    UART_MR = UART_MR_8N1;
    UART_BDIV = 138;
    UART_CR = UART_CR_TXEN;
}

void uart_putc(char c) {
    while (UART_SR & UART_SR_TXFULL);
    UART_FIFO = c;
}

void uart_puts(const char *s) {
    while (*s) {
        uart_putc(*s++);
    }
}
