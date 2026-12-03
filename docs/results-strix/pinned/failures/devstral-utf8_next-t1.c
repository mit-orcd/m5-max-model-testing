#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    unsigned char c = s[0];
    int len;

    if (c < 0x80) {
        len = 1;
        *cp = c;
    } else if ((c & 0xE0) == 0xC0) {
        if (n < 2 || (s[1] & 0xC0) != 0x80) return -1;
        len = 2;
        *cp = ((c & 0x1F) << 6) | (s[1] & 0x3F);
        if (*cp < 0x80) return -1; // Overlong
    } else if ((c & 0xF0) == 0xE0) {
        if (n < 3 || (s[1] & 0xC0) != 0x80 || (s[2] & 0xC0) != 0x80) return -1;
        len = 3;
        *cp = ((c & 0x0F) << 12) | ((s[1] & 0x3F) << 6) | (s[2] & 0x3F);
        if (*cp < 0x800) return -1; // Overlong
    } else if ((c & 0xF8) == 0xF0) {
        if (n < 4 || (s[1] & 0xC0) != 0x80 || (s[2] & 0xC0) != 0x80 || (s[3] & 0xC0) != 0x80) return -1;
        len = 4;
        *cp = ((c & 0x07) << 18) | ((s[1] & 0x3F) << 12) | ((s[2] & 0x3F) << 6) | (s[3] & 0x3F);
        if (*cp < 0x10000 || *cp > 0x10FFFF) return -1; // Overlong or too large
    } else {
        return -1;
    }

    if (*cp >= 0xD800 && *cp <= 0xDFFF) return -1; // Surrogate

    return len;
}