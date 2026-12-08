#include <ctype.h>

void trim(char *s) {
    if (s == NULL) return;

    // Strip leading whitespace
    while (*s && isspace((unsigned char)*s)) {
        s++;
    }

    // If string was all whitespace or empty
    if (*s == '\0') {
        return;
    }

    // Move original pointer to beginning of trimmed string
    char *start = s;
    char *end = s;

    // Find end of string
    while (*end) {
        end++;
    }

    // Strip trailing whitespace
    while (end > start && isspace((unsigned char)*(end - 1))) {
        end--;
    }

    *end = '\0';

    // Move trimmed string to beginning of original buffer
    if (start != s) {
        char *dst = s;
        const char *src = start;
        while (*src) {
            *dst++ = *src++;
        }
        *dst = '\0';
    }
}