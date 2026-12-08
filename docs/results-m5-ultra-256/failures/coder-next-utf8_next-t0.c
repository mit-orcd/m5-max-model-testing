#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    unsigned char c = s[0];
    int len;
    uint32_t codepoint;

    if ((c & 0x80) == 0x00) {
        // 1-byte sequence (ASCII)
        len = 1;
        codepoint = c;
    } else if ((c & 0xE0) == 0xC0) {
        // 2-byte sequence
        if (n < 2) return -1;
        if ((c & 0xFE) == 0xC0) return -1; // overlong
        len = 2;
        codepoint = c & 0x1F;
    } else if ((c & 0xF0) == 0xE0) {
        // 3-byte sequence
        if (n < 3) return -1;
        if (c == 0xE0 && (s[1] & 0xE0) == 0x80) return -1; // overlong
        if (c == 0xED && (s[1] & 0xE0) == 0xA0) return -1; // surrogate
        len = 3;
        codepoint = c & 0x0F;
    } else if ((c & 0xF8) == 0xF0) {
        // 4-byte sequence
        if (n < 4) return -1;
        if (c == 0xF0 && (s[1] & 0xF0) == 0x80) return -1; // overlong
        if (c == 0xF4 && (s[1] & 0xF0) == 0x90) return -1; // > U+10FFFF
        if (c > 0xF4) return -1; // obsolete 5/6-byte forms
        len = 4;
        codepoint = c & 0x07;
    } else {
        // Invalid leading byte (continuation byte or obsolete form)
        return -1;
    }

    // Check continuation bytes
    for (int i = 1; i < len; i++) {
        if (i >= n) return -1;
        unsigned char cont = s[i];
        if ((cont & 0xC0) != 0x80) return -1;
        codepoint = (codepoint << 6) | (cont & 0x3F);
    }

    // Check for overlong encoding
    if (len == 2 && codepoint < 0x80) return -1;
    if (len == 3 && codepoint < 0x800) return -1;
    if (len == 4 && codepoint < 0x10000) return -1;

    // Check for surrogates and out-of-range
    if ((codepoint >= 0xD800 && codepoint <= 0xDFFF) || codepoint > 0x10FFFF) {
        return -1;
    }

    *cp = codepoint;
    return len;
}