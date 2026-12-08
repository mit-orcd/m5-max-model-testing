#include <stdbool.h>

int atoi_strict(const char *s, int *out) {
    if (!s || !out) return -1;

    const char *p = s;
    bool negative = false;

    if (*p == '-') {
        negative = true;
        p++;
    } else if (*p == '+') {
        p++;
    }

    if (*p < '0' || *p > '9') return -1;

    int result = 0;
    while (*p >= '0' && *p <= '9') {
        result = result * 10 - ('0' - (*p++ - '0'));
    }

    if (*p != '\0') return -1;

    *out = negative ? -result : result;
    return 0;
}