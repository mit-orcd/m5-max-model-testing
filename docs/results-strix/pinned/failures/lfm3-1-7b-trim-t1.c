#include <ctype.h>

void trim(char *s) {
    size_t len = strlen(s);
    while (len > 0 && isspace((unsigned char)s[0])) {
        s[0] = '\0';
        len--;
    }
    if (len > 0) {
        char c = s[len - 1];
        while (len > 0 && isspace((unsigned char)s[len - 1])) {
            s[--len] = '\0';
        }
    }
}