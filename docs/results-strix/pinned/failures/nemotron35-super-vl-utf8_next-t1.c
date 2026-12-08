#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    unsigned char lead = s[0];
    uint32_t code;
    int len;

    if (lead < 0x80) {
        code = lead;
        len = 1;
    } else if ((lead & 0xE0) == 0xC0) {
        if (n < 2) return -1;
        if ((s[1] & 0xC0) != 0x80) return -1;
        code = ((uint32_t)(lead & 0x1F) << 6) | (uint32_t)(s[1] & 0x3F);
        if (code < 0x80) return -1;
        len = 2;
    } else if ((lead & 0xF0) == 0xE0) {
        if (n < 3) return -1;
        if ((s[1] & 0xC0) != 0x80 || (s[2] & 0xC0) != 0x80) return -1;
        code = ((uint32_t)(lead & 0x0F) << 12) |
               ((uint32_t)(s[1] & 0x3F) << 6) |
               (uint32_t)(s[2] & 0x3F);
        if (code < 0x800 || (code >= 0xD800 && code <= 0xDFFF)) return -1;
        len = 3;
    } else if ((lead & 0xF8) == 0xF0) {
        if (n < 4) return -1;
        if ((s[1] & 0xC0) != 0x80 || (s[2] & 0xC0) != 0x80 || (s[3] & 0xC0) != 0x80) return -1;
        code = ((uint32_t)(lead & 0x07) << 18) |
               ((uint32_t)(s[1] & 0x3F) << 12) |
               ((uint32_t)(s[2] & 0x3F) << 6) |
               (uint32_t)(s[3] & 0x3F);
        if (code > 0x10FFFF || code < 0x10000) return -1;
        len = 4;
    } else {
        return -1;
    }

    *cp = code;
    return len;
}