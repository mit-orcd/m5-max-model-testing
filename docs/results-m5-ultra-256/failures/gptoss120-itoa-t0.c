#include <stddef.h>

void itoa(int value, char *buf)
{
    char rev[12];               /* enough for -2147483648 + '\0' */
    int  pos = 0;
    long long v = value;        /* promote to avoid overflow on INT_MIN */

    if (v == 0) {
        buf[0] = '0';
        buf[1] = '\0';
        return;
    }

    if (v < 0) {
        v = -v;
        rev[pos++] = '-';
    }

    while (v > 0) {
        rev[pos++] = (char)('0' + (v % 10));
        v /= 10;
    }

    /* reverse into output buffer */
    int i = 0;
    while (pos > 0) {
        buf[i++] = rev[--pos];
    }
    buf[i] = '\0';
}