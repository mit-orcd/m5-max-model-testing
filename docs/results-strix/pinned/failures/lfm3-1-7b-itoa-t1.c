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
        // For negative numbers, write '-' then the absolute value.
        // But INT_MIN is -2147483648. Its absolute value overflows int.
        // So need to handle using long or careful steps.
        // Use a loop for digits of abs(value), but for INT_MIN we have 1 followed by 9 zeros? Actually -INT_MIN = 2147483648 which exceeds int range, so we must treat as negative and then digits of (value+1)?? 
        // Standard approach: handle sign separately, take absolute value using long.
    }
}