#include <stdlib.h>
#include <string.h>

double rpn_eval(const char *expr) {
    int tokens[1024];
    int token_count = 0;
    char *token = NULL;
    size_t token_len = 0;
    
    // Skip leading spaces
    while (*expr && isspace((unsigned char)*expr)) {
        expr++;
    }
    
    for (char *p = expr; *p; p++) {
        if (*p == ' ') {
            if (token != NULL) {
                tokens[token_count++] = strtok(token, " \t\n\r");
                token = NULL;
            }
        } else {
            // Read number or operator
            char c = *p;
            if (isdigit(c)) {
                // parse integer
                int num = 0;
                while (*p >= '0' && *p <= '9') {
                    num = num * 10 + (c - '0');
                    p++;
                }
                token_len = p - expr_start; // not needed, just store number as string? Actually we can parse directly.
                // Let's redo: simpler to use strtok
            }
        }
    }
}