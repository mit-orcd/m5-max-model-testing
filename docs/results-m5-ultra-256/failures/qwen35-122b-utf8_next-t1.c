#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    unsigned char b0 = s[0];
    int len;
    uint32_t code;

    // Determine expected length and validate leading byte
    if ((b0 & 0x80) == 0) {
        // 1-byte: 0xxxxxxx
        len = 1;
        code = b0;
    } else if ((b0 & 0xE0) == 0xC0) {
        // 2-byte: 110xxxxx
        len = 2;
        code = b0 & 0x1F;
    } else if ((b0 & 0xF0) == 0xE0) {
        // 3-byte: 1110xxxx
        len = 3;
        code = b0 & 0x0F;
    } else if ((b0 & 0xF8) == 0xF0) {
        // 4-byte: 11110xxx
        len = 4;
        code = b0 & 0x07;
    } else {
        // Invalid leading byte (10xxxxxx or 11111xxx)
        return -1;
    }

    if (n < (size_t)len) return -1; // Truncated

    // Check continuation bytes and accumulate code point
    int i;
    for (i = 1; i < len; ++i) {
        unsigned char b = s[i];
        if ((b & 0xC0) != 0x80) {
            return -1; // Bad continuation byte
        }
        code = (code << 6) | (b & 0x3F);
    }

    // Check for overlong encodings
    // 2-byte min: 0x80 (11000010 10000000)
    if (len == 2 && code < 0x80) return -1;
    // 3-byte min: 0x800 (11100000 10000000 10000000)
    if (len == 3 && code < 0x800) return -1;
    // 4-byte min: 0x10000 (11110000 10010000 10000000 10000000)
    if (len == 4 && code < 0x10000) return -1;

    // Check surrogate range (U+D800 to U+DFFF)
    if (code >= 0xD800 && code <= 0xDFFF) return -1;

    // Check max Unicode code point (U+10FFFF)
    if (code > 0x10FFFF) return -1;

    *cp = code;
    return len;
}