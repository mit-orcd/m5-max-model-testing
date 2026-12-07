#include <stdlib.h>
#include <string.h>
#include <stddef.h>

double rpn_eval(const char *expr)
{
    if (!expr) return 0.0;

    size_t len = strlen(expr);
    double *stack = malloc((len + 1) * sizeof(double));
    if (!stack) return 0.0;          /* allocation failure – undefined, but safe */

    int top = 0;

    char *copy = strdup(expr);
    if (!copy) {
        free(stack);
        return 0.0;
    }

    const char *saveptr = NULL;
    char *token = strtok_r(copy, " ", &saveptr);

    while (token) {
        if (strlen(token) == 1 && (token[0] == '+' || token[0] == '-' ||
                                   token[0] == '*' || token[0] == '/')) {
            /* operator */
            double b = stack[--top];
            double a = stack[--top];
            double r = 0.0;
            switch (token[0]) {
                case '+': r = a + b; break;
                case '-': r = a - b; break;
                case '*': r = a * b; break;
                case '/': r = a / b; break;
            }
            stack[top++] = r;
        } else {
            /* number */
            double val = strtod(token, NULL);
            stack[top++] = val;
        }

        token = strtok_r(NULL, " ", &saveptr);
    }

    double result = stack[0];
    free(stack);
    free(copy);
    return result;
}