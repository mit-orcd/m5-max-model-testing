```c
#include <ctype.h>
#include <stdlib.h>

double rpn_eval(const char *expr)
{
    size_t cap = 16;
    size_t n = 0;
    double *st = malloc(cap * sizeof(double));
    if (!st) return 0.0;

    const char *p = expr;
    while (*p) {