#include <ctypeh> // not needed; use standard functions

void rot13(char *s) {
    for (char *p = s; *p != '\0'; ) {
        if (*p >= 'a' && *p <= 'z') {
            *p += 13;
            if (*p > 'z') *p -= 26;
        } else if (*p >= 'A' && *p <= 'Z') {
            *p += 13;
            if (*p > 'Z') *p -= 26;
        } else {
            // unchanged
        }
        ++p;
    }
}