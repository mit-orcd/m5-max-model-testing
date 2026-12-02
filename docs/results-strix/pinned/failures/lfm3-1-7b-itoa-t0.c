#include <stddef.h>

void itoa(int value, char *buf) {
    if (value == 0) {
        buf[0] = '0';
        return;
    }
    int n = stdint_int32_t(value); // works for signed int? but need to handle INT_MIN.
    // Better: use long long or manual handling.
    // Since C11, we can use int and handle sign manually.
    if (value < 0) {
        // Handle negative
        // First write '-' then digits of abs(value)
        // But buf may have leftover? We'll assume enough space.
        // Use a temporary char array or string.
        // Simpler: convert absolute value to string, then prepend '-'.
        int temp = -value;
        // Write minus sign first
        if (*buf != '\0') {
            *buf-- = '-';
        }
        // Now write digits of temp
        while (temp > 0) {
            buf[++index] = '0' + (temp % 10);
            temp /= 10;
        }
    } else {
        int index = 0;
        while (value > 0) {
            buf[index++] = '0' + (value % 10);
            value /= 10;
        }
    }
    // Handle case where value is 0 already handled.
}