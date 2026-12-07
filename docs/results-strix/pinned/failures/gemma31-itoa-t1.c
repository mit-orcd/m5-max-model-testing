#include <limits.h>

void itoa(int value, char *buf) {
    unsigned int uval;
    int i = 0;
    int is_negative = 0;

    if (value == INT_MIN) {
        is_negative = 1;
        uval = (unsigned int)INT_MAX + 1;
    } else {
        if (value < 0) {
            is_negative = 1;
            uval = (unsigned int)(-value);
        } else {
            uval = (unsigned int)value;
        }
    }

    if (uval == 0) {
        buf[i++] = '0';
    } else {
        char temp[12];
        int t_idx = 0;
        while (uval > 0) {
            temp[t_idx++] = (char)((uval % 10) + '0');
            uval /= 10;
        }
        while (t_idx > 0) {
            buf[i++] = temp[--t_idx];
        }
    }

    if (is_negative) {
        // Shift string to make room for sign
        int len = i;
        while (i > 0) {
            buf[i] = buf[i - 1];
            i--;
        }
        buf[0] = '-';
        i = len + 1;
    } else {
        // If not negative, the sign logic didn't shift, 
        // but we need to account for the starting index if we shifted.
        // Since we didn't shift, i is already correct.
        if (is_negative == 0) {
            // i is already the length
        }
    }
    
    // Correcting the index for the null terminator if is_negative was handled
    if (is_negative) {
        buf[len + 1] = '\0';
    } else {
        buf[i] = '\0';
    }
}