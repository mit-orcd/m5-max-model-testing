#include <stdlib.h>
#include <string.h>

double rpn_eval(const char *expr) {
    int tokens[100];
    int n = 0;
    char *token = expr;
    while (*token != '\0' && n < sizeof(tokens) - 1) {
        token = strtok(token, " \t\r\n");
        if (token == NULL) break;
        snprintf(tokens[n], sizeof(tokens[0]), "%s", token);
        n++;
        token = strtok(NULL, " \t\r\n");
    }
    
    double stack[100];
    int top = 0;
    for (int i = 0; i < n; ++i) {
        switch (tokens[i]) {
            case '+': 
                double b = stack[top--];
                double a = stack[top--];
                stack[top++] = a + b;
                break;
            case '-':
                double b = stack[top--];
                double a = stack[top--];
                stack[top++] = a - b;
                break;
            case '*':
                double b = stack[top--];
                double a = stack[top--];
                stack[top++] = a * b;
                break;
            case '/':
                double b = stack[top--];
                double a = stack[top--];
                stack[top++] = a / b;
                break;
            default:
                stack[top++] = strtod(token, NULL);
        }
    }
    
    return stack[top-1];
}