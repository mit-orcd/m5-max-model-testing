#include <limits.h>

void itoa(int value, char *buf) {
    char *p = buf;
    char *start = p;
    int is_negative = 0;

    if (value == 0) {
        *p++ = '0';
    } else {
        if (value < 0) {
            is_negative = 1;
            *p++ = '-';
        }
        
        // Handle INT_MIN separately to avoid overflow when negating
        if (value == INT_MIN) {
            *p++ = '2';
            *p++ = '1';
            *p++ = '4';
            *p++ = '7';
            *p++ = '4';
            *p++ = '8';
            *p++ = '3';
            *p++ = '6';
            *p++ = '4';
            *p++ = '8';
            *p++ = '0';
            *p = '\0';
            return;
        }

        // Convert positive number (or negated value)
        // Since we handled INT_MIN, value is in range [INT_MIN+1, INT_MAX]
        // If negative, we work with -value which is positive
        unsigned int uvalue = (unsigned int)(is_negative ? -value : value);
        
        char temp[12];
        int len = 0;
        while (uvalue > 0) {
            temp[len++] = '0' + (uvalue % 10);
            uvalue /= 10;
        }
        
        // Reverse into buffer
        for (int i = 0; i < len; i++) {
            *p++ = temp[len - 1 - i];
        }
    }
    *p = '\0';
}