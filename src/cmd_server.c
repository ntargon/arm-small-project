#include "uart_cmd.h"
#include "cmd_server.h"

#define MAX_CMD_LEN 128
#define MAX_VAR_NAME 32
#define MAX_VAR_VALUE 64
#define MAX_VARS 16

static char cmd_buffer[MAX_CMD_LEN];
static int cmd_len = 0;

typedef struct {
    char name[MAX_VAR_NAME];
    char value[MAX_VAR_VALUE];
    int used;
} Variable;

static Variable variables[MAX_VARS];
static int counter = 0;

static void my_memcpy(char *dst, const char *src, int n) {
    for (int i = 0; i < n; i++) {
        dst[i] = src[i];
    }
}

static int my_strlen(const char *s) {
    int len = 0;
    while (s[len]) len++;
    return len;
}

static int my_strcmp(const char *s1, const char *s2) {
    while (*s1 && *s2 && *s1 == *s2) {
        s1++;
        s2++;
    }
    return *s1 - *s2;
}

static int my_strncmp(const char *s1, const char *s2, int n) {
    for (int i = 0; i < n; i++) {
        if (s1[i] != s2[i]) return s1[i] - s2[i];
        if (s1[i] == '\0') return 0;
    }
    return 0;
}

static void handle_echo(const char *args) {
    uart_cmd_puts(args);
    uart_cmd_putc('\n');
}

static void handle_count(void) {
    counter++;
    if (counter > 10) {
        counter = 0;
    }
    if (counter >= 10) {
        uart_cmd_putc('0' + (counter / 10));
        uart_cmd_putc('0' + (counter % 10));
    } else {
        uart_cmd_putc('0' + counter);
    }
    uart_cmd_putc('\n');
}

static Variable* find_variable(const char *name) {
    for (int i = 0; i < MAX_VARS; i++) {
        if (variables[i].used && my_strcmp(variables[i].name, name) == 0) {
            return &variables[i];
        }
    }
    return 0;
}

static Variable* find_free_variable(void) {
    for (int i = 0; i < MAX_VARS; i++) {
        if (!variables[i].used) {
            return &variables[i];
        }
    }
    return 0;
}

static void handle_set(const char *args) {
    const char *eq = args;
    while (*eq && *eq != '=') eq++;
    
    if (*eq != '=') {
        uart_cmd_puts("ERROR: SET requires KEY=VALUE\n");
        return;
    }
    
    int name_len = eq - args;
    if (name_len == 0 || name_len >= MAX_VAR_NAME) {
        uart_cmd_puts("ERROR: Invalid variable name\n");
        return;
    }
    
    const char *value = eq + 1;
    int value_len = my_strlen(value);
    if (value_len >= MAX_VAR_VALUE) {
        uart_cmd_puts("ERROR: Value too long\n");
        return;
    }
    
    char name[MAX_VAR_NAME];
    my_memcpy(name, args, name_len);
    name[name_len] = '\0';
    
    Variable *var = find_variable(name);
    if (var) {
        my_memcpy(var->value, value, value_len + 1);
    } else {
        var = find_free_variable();
        if (!var) {
            uart_cmd_puts("ERROR: No variable slots\n");
            return;
        }
        my_memcpy(var->name, name, name_len + 1);
        my_memcpy(var->value, value, value_len + 1);
        var->used = 1;
    }
    
    uart_cmd_puts("OK\n");
}

static void handle_get(const char *args) {
    Variable *var = find_variable(args);
    if (var) {
        uart_cmd_puts(var->name);
        uart_cmd_putc('=');
        uart_cmd_puts(var->value);
        uart_cmd_putc('\n');
    } else {
        uart_cmd_puts("ERROR: Variable not found\n");
    }
}

static void handle_help(void) {
    uart_cmd_puts("Commands: ECHO SET GET COUNT HELP\n");
}

static void process_command(const char *cmd) {
    while (*cmd == ' ') cmd++;
    
    if (my_strncmp(cmd, "ECHO", 4) == 0 && (cmd[4] == ' ' || cmd[4] == '\0')) {
        const char *args = cmd + 4;
        while (*args == ' ') args++;
        handle_echo(args);
    }
    else if (my_strncmp(cmd, "SET", 3) == 0 && cmd[3] == ' ') {
        const char *args = cmd + 4;
        while (*args == ' ') args++;
        handle_set(args);
    }
    else if (my_strncmp(cmd, "GET", 3) == 0 && (cmd[3] == ' ' || cmd[3] == '\0')) {
        const char *args = cmd + 3;
        while (*args == ' ') args++;
        if (*args == '\0') {
            uart_cmd_puts("ERROR: GET requires variable name\n");
        } else {
            handle_get(args);
        }
    }
    else if (my_strcmp(cmd, "HELP") == 0) {
        handle_help();
    }
    else if (my_strcmp(cmd, "COUNT") == 0) {
        handle_count();
    }
    else {
        uart_cmd_puts("ERROR: Unknown command\n");
    }
}

void cmd_server_init(void) {
    for (int i = 0; i < MAX_VARS; i++) {
        variables[i].used = 0;
    }
}

void cmd_server_run(void) {
    while (1) {
        char c = uart_cmd_getc();
        
        if (c == '\r') {
            if (cmd_len > 0) {
                cmd_buffer[cmd_len] = '\0';
                process_command(cmd_buffer);
                cmd_len = 0;
            }
        }
        else if (c == '\b' || c == 127) {
            if (cmd_len > 0) {
                cmd_len--;
            }
        }
        else if (cmd_len < MAX_CMD_LEN - 1) {
            cmd_buffer[cmd_len++] = c;
        }
    }
}
