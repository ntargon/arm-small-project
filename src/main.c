#include "uart.h"

int main(void) {
    uart_init();
    uart_puts("Hello World\n");

    int counter = 0;
    int x = 0;
    x += 5;
    x *= 2;


    while (1) {
        counter++;
        if (counter * x == 100) {
            break;
        }
    }

    while (1) {
        // Infinite loop to prevent the program from exiting
    }
    return 0;
}
