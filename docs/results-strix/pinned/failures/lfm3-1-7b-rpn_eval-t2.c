#include <stdlib.h>
#include <string.h>

double rpn_eval(const char *expr) {
    int stack[100];
    int top = 0;
    char *token = expr;
    size_t len = strlen(expr);
    
    while (top < 100 && token != NULL) {
        // skip spaces
        while (*token == ' ' || *token == '\t') {
            token++;
        }
        
        if (*token == ' ' || *token == '\t' || *token == '\n') break;
        
        char buf[64];
        // read number (non-negative integer)
        int num = 0;
        int sign = 1;
        // handle optional leading minus? but input non-negative integers, so no sign.
        for (char ch = *buf; *ch != ' ' && *ch != '\t' && *ch != '\n'; ) {
            buf++;
            if (*buf >= '0' && *buf <= '9') {
                num = num * 10 + ( *buf - '0');
            } else {
                // break after reading number
                break;
            }
        }
        // Actually simpler: read whole token as integer.
        // Let's redo: we need to parse tokens separated by spaces.
    }
}