#include <stdio.h>

int parse_csv_ints(const char *s, int *out, int max) {
    int count = 0;
    const char *p = s;

    while (*p != '\0' && count < max) {
        // Skip potential leading commas if they exist between numbers
        if (*p == ',') {
            p++;
            continue;
        }

        // Parse integer
        char *endptr;
        int val = (int)strtol(p, &endptr, 10);

        // If no digits were found, strtol returns the original pointer
        if (endptr == p) {
            // If we encounter a comma or end of string without a number, 
            // we check if it's just trailing commas
            if (*p == ',') {
                p++;
            } else {
                break;
            }
            continue;
        }

        out[count++] = val;
        p = endptr;

        // Skip trailing commas after a number
        while (*p == ',') {
            p++;
        }
    }

    return count;
}