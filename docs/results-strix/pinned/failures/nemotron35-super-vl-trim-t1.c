#include <ctype.h>

void trim(char *s) {
    if (s == NULL) return;

    char *start = s;
    while (*start && isspace((unsigned char)*start)) {
        start++;
    }

    if (*start == '\0') {
        *s = '\0';
        return;
    }

    char *end = start;
    while (*end) {
        end++;
    }
    end--;

    while (end > start && isspace((unsigned char)*end)) {
        end--;
    }

    *(end + 1) = '\0';

    if (start != s) {
        char *dst = s;
        while (*start) {
            *dst++ = *start++;
        }
        *dst = '\0';
    }
}