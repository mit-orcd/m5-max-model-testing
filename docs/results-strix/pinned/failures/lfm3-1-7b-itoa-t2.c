#include <stddef.h>

void itoa(int value, char *buf) {
    if (value == 0) {
        buf[0] = '0';
        return;
    }
    int n = stdint_int32_t(value); // works for signed int? but need to handle INT_MIN.
    // Better: use long long or manual handling.
    // Since C11, we can use long long for intermediate.
    char temp[20]; // enough space
    if (value < 0) {
        // negative number: write '-' then digits of abs(value)
        buf[0] = '-';
        int neg = -value;
        int i = 0;
        while (neg > 0) {
            temp[i++] = '0' + (neg % 10);
            neg /= 10;
        }
        for (int j = 0; j < i; ++j) {
            buf[1 + j] = temp[j];
        }
        // handle remaining digits? Actually above loop writes least significant first, need reverse.
        // Let's rewrite properly:
    } else {
        // positive or zero
    }
}