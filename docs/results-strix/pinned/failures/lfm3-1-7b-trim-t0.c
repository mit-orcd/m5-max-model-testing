#include <ctype.h>

void trim(char *s) {
    int len = strlen(s);
    while (len > 0 && isspace((char*)&(unsigned char)s[0])) {
        s[0] = '\0';
        len--;
    }
    if (len > 0) {
        char c = s[len];
        while (len >= 0 && isspace((char*)&(unsigned char)s[len])) {
            s[--len] = '\0';
        }
    }
}