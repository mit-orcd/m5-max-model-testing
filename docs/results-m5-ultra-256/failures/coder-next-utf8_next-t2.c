#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;
    
    unsigned char c = s[0];
    int len;
    uint32_t codepoint;
    
    if ((c & 0x80) == 0) {
        // 1-byte sequence
        len = 1;
        codepoint = c;
    } else if ((c & 0xE0) == 0xC0) {
        // 2-byte sequence
        if (n < 2) return -1;
        if ((c & 0xFE) == 0xC0) return -1; // overlong (0xC0, 0xC1)
        len = 2;
        codepoint = c & 0x1F;
    } else if ((c & 0xF0) == 0xE0) {
        // 3-byte sequence
        if (n < 3) return -1;
        len = 3;
        codepoint = c & 0x0F;
    } else if ((c & 0xF8) == 0xF0) {
        // 4-byte sequence
        if (n < 4) return -1;
        if ((c & 0xFC) == 0xF0) return -1; // overlong (0xF0 with value <= 0x7F)
        if ((c & 0xFC) == 0xF8) return -1; // obsolete 5-byte
        if ((c & 0xFE) == 0xFC) return -1; // obsolete 6-byte
        len = 4;
        codepoint = c & 0x07;
    } else {
        // Invalid leading byte (0x80-0xBF, 0xFE, 0xFF)
        return -1;
    }
    
    // Check continuation bytes
    for (int i = 1; i < len; i++) {
        if ((s[i] & 0xC0) != 0x80) {
            return -1;
        }
        codepoint = (codepoint << 6) | (s[i] & 0x3F);
    }
    
    // Check for overlong encodings
    if (len == 2 && codepoint < 0x80) return -1;
    if (len == 3 && codepoint < 0x800) return -1;
    if (len == 4 && codepoint < 0x10000) return -1;
    
    // Check for surrogate pairs (U+D800..U+DFFF)
    if (codepoint >= 0xD800 && codepoint <= 0xDFFF) return -1;
    
    // Check for code points above U+10FFFF
    if (codepoint > 0x10FFFF) return -1;
    
    *cp = codepoint;
    return len;
}