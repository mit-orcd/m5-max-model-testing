#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    uint32_t codepoint = s[0];
    int bytes_consumed = 0;

    if ((codepoint & 0x80) == 0) {
        // 1-byte sequence: 0xxxxxxx
        *cp = codepoint;
        return 1;
    }

    if ((codepoint & 0xE0) == 0xC0) {
        // 2-byte sequence: 110xxxxx 10xxxxxx
        if (n < 2) return -1;
        if ((s[1] & 0xC0) != 0x80) return -1;
        codepoint = ((codepoint & 0x1F) << 6) | (s[1] & 0x3F);
        // Check for overlong (must be >= 0x80)
        if (codepoint < 0x80) return -1;
        // Check for surrogate or out of range (max 0x7FF for 2-byte)
        if (codepoint > 0x7FF) return -1;
        *cp = codepoint;
        return 2;
    }

    if ((codepoint & 0xF0) == 0xE0) {
        // 3-byte sequence: 1110xxxx 10xxxxxx 10xxxxxx
        if (n < 3) return -1;
        if ((s[1] & 0xC0) != 0x80) return -1;
        if ((s[2] & 0xC0) != 0x80) return -1;
        codepoint = ((codepoint & 0x0F) << 12) | ((s[1] & 0x3F) << 6) | (s[2] & 0x3F);
        // Check for overlong (must be >= 0x800)
        if (codepoint < 0x800) return -1;
        // Check for surrogate (U+D800 to U+DFFF)
        if (codepoint >= 0xD800 && codepoint <= 0xDFFF) return -1;
        // Check for out of range (max 0xFFFF for 3-byte)
        if (codepoint > 0xFFFF) return -1;
        *cp = codepoint;
        return 3;
    }

    if ((codepoint & 0xF8) == 0xF0) {
        // 4-byte sequence: 11110xxx 10xxxxxx 10xxxxxx 10xxxxxx
        if (n < 4) return -1;
        if ((s[1] & 0xC0) != 0x80) return -1;
        if ((s[2] & 0xC0) != 0x80) return -1;
        if ((s[3] & 0xC0) != 0x80) return -1;
        codepoint = ((codepoint & 0x07) << 18) | ((s[1] & 0x3F) << 12) | ((s[2] & 0x3F) << 6) | (s[3] & 0x3F);
        // Check for overlong (must be >= 0x10000)
        if (codepoint < 0x10000) return -1;
        // Check for out of range (max 0x10FFFF)
        if (codepoint > 0x10FFFF) return -1;
        *cp = codepoint;
        return 4;
    }

    // Invalid leading byte (continuation byte, 5/6 byte forms, or other)
    return -1;
}