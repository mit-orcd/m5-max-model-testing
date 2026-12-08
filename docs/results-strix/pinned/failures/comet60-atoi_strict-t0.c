#include <ctype.h>

int atoi_strict(const char *s, int *out) {
    if (s == NULL || out == NULL) {
        return -1;
    }

    const char *p = s;
    int sign = 1;
    int value = 0;
    int started = 0;

    if (*p == '-') {
        sign = -1;
        p++;
    } else if (*p == '+') {
        p++;
    }

    while (*p != '\0') {
        if (isdigit((unsigned char)*p)) {
            started = 1;
            value = value * 10 + (*p - '0');
            p++;
        } else {
            break;
        }
    }

    if (!started || *p != '\0') {
        return -1;
    }

    *out = sign * value;
    return 0;
}