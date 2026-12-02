#include <stddef.h>

void reverse_string(char *s) {
    if (s == NULL) return;
    size_t len = strlen(s);
    char *start = s;
    char *end = s + len - 1;
    while (start < end) {
        char tmp = *start++;
        *end = tmp;
        end--;
    }
    start++; // adjust for odd length
}