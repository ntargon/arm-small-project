#include "uart.h"
#include "uart_cmd.h"
#include "cmd_server.h"

int main(void) {
    uart_init();
    uart_puts("Hello World\n");
    uart_puts("Command server starting on UART1...\n");

    uart_cmd_init();
    cmd_server_init();
    cmd_server_run();

    return 0;
}
