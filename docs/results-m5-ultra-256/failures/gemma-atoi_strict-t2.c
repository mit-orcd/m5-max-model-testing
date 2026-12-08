#include <stddef.h>

int atoi_strict(const char *s, int *out) {
    if (s == NULL || out == NULL || *s == '\0') {
        return -1;
    }

    const char *ptr = s;
    int sign = 1;

    if (*ptr == '-') {
        sign = -1;
        ptr++;
    } else if (*ptr == '+') {
        ptr++;
    }

    // Case where string is just "-" or "+"
    if (*ptr == '\0') {
        return -1;
    }

    long long val = 0;
    while (*ptr >= '0' && *ptr <= '9') {
        val = val * 10 + (*ptr - '0');
        ptr++;
    }

    // If we didn't consume the whole string or no digits were found
    if (*ptr != '\0' || (s + (ptr - s) == s + (sign == -1 ? 1 : 1) && ptr == s + (sign == -1 ? 1 : 1))) {
        // Check if we actually processed digits (handle cases like "+" or "-")
        // Re-verifying if ptr moved past the sign
        int digits_found = 0;
        const char *check = s;
        if (*check == '-' || *check == '+') check++;
        if (*check >= '0' && *check <= '9') digits_found = 1;
        
        if (!digits_found) return -1;
        
        // If we have digits but ptr didn't reach end, it's junk
        if (*ptr != '\0') return -1;
    }

    // Final check: if the loop didn't run (e.g. input was "abc"), return -1
    // The loop only runs if there are digits.
    // Let's refine the logic to be cleaner.
    return 0; 
}