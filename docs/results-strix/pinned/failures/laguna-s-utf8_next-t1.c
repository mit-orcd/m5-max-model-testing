#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    unsigned char b0 = s[0];
    uint32_t codepoint;
    size_t len;

    if (b0 <= 0x7F) {
        codepoint = b0;
        len = 1;
    } else if ((b0 & 0xE0) == 0xC0) {
        if (n < 2) return -1;
        unsigned char b1 = s[1];
        if ((b1 & 0xC0) != 0x80) return -1;
        codepoint = ((uint32_t)(b0 & 0x1F) << 6) | (b1 & 0x3F);
        if (codepoint < 0x80) return -1; // overlong
        len = 2;
    } else if ((b0 & 0xF0) == 0xE0) {
        if (n < 3) return -1;
        unsigned char b1 = s[1];
        unsigned char b2 = s[2];
        if ((b1 & 0xC0) != 0x80 || (b2 & 0xC0) != 0x80) return -1;
        codepoint = ((uint32_t)(b0 & 0x0F) << 12) |
                    ((uint32_t)(b1 & 0x3F) << 6) |
                    (b2 & 0x3F);
        if (codepoint < 0x800) return -1; // overlong
        if (codepoint >= 0xD800 && codepoint <= 0xDFFF) return -1; // surrogate
        len = 3;
    } else if ((b0 & 0xF8) == 0xF0) {
        if (n < 4) return -1;
        unsigned char b1 = s[1];
        unsigned char b2 = s[2];
        unsigned char b3 = s[3];
        if ((b1 & 0xC0) != 0x80 || (b2 & 0xC0) != 0x80 || (b3 & 0xC0) != 0x80) return -1;
        codepoint = ((uint32_t)(b0 & 0x07) << 18) |
                    ((uint32_t)(b1 & 0x3F) << 12) |
                    ((uint32_t)(b2 & 0x3F) << 6) |
                    (b3 & 0x3F);
        if (codepoint < 0x10000) return -1; // overlong
        if (codepoint > 0x10FFFF) return -1; // out of range
        len = 4;
    } else {
        return -1; // invalid leading byte (0xF8+ or continuation byte)
    }

    *cp = codepoint;
    return (int)len;
}