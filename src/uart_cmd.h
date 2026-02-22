#ifndef UART_CMD_H
#define UART_CMD_H

void uart_cmd_init(void);
char uart_cmd_getc(void);
void uart_cmd_putc(char c);
void uart_cmd_puts(const char *s);

#endif
