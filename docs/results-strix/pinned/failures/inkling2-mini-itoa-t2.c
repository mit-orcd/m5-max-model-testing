#include <limits.h>

void itoa(int value, char *buf)
{
    char tmp[32];
    size_t n = 0;
    unsigned int mag;
    size_t pos = 0;

    if (value == INT_MIN) {
        mag = (unsigned int)INT_MAX + 1u;
    } else if (value < 0) {
        mag = (unsigned int)(-value);
    } else {
        mag = (unsigned int)value;
    }

    if (mag == 0u) {
        tmp[n++] = '0';
    } else {
        while (mag > 0u) {
            tmp[n++] = (char)('0' + (mag % 10u));
            mag /= 10u;
        }
    }

    if (value < 0) {
        buf[pos++] = '-';
    }
    while (n > 0u) {
        buf[pos++] = tmp[--n];
    }
    buf[pos] = '\0';
}