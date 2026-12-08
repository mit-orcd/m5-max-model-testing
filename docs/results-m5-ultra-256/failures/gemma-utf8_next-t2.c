#include <stdint.h>
#include <stddef.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0) return -1;

    unsigned char b1 = s[0];
    size_t len;
    uint32_t val;

    if (b1 <= 0x7F) {
        len = 1;
        val = b1;
    } else if ((b1 & 0xFE) == 0xC0) {
        len = 2;
        if (n < 2) return -1;
        val = b1 & 0x1F;
    } else if ((b1 & 0xF8) == 0xE0) {
        len = 3;
        if (n < 3) return -1;
        val = b1 & 0x0F;
    } else if ((b1 & 0xF0) == 0xF0) {
        len = 4;
        if (n < 4) return -1;
        val = b1 & 0x07;
    } else {
        return -1;
    }

    if (len > n) return -1;

    for (size_t i = 1; i < len; i++) {
        unsigned char b = s[i];
        if ((b & 0xC0) != 0x80) return -1;
        val = (val << 7) | (b & 0x3F); // Temporary shift for logic
    }

    // Re-calculate correct bit-shifting for the specific lengths
    if (len == 1) {
        // val is already set
    } else if (len == 2) {
        val = b1 & 0x1F;
        val = (val << 6) | (s[1] & 0x3F);
    } else if (len == 3) {
        val = b1 & 0x0F;
        val = (val << 6) | (s[1] & 0x3F);
        val = (val << 6) | (s[2] & 0x3F);
    } else if (len == 4) {
        val = b1 & 0x07;
        val = (val << 6) | (s[1] & 0x3F);
        val = (val << 6) | (s[2] & 0x3F);
        val = (val << 6) | (s[3] & 0x3F);
    }

    // Overlong check
    if (len == 2 && val < 0x80) return -1;
    if (len == 3 && val < 0x800) return -1;
    if (len == 4 && val < 0x10000) return -1;

    // Surrogate check (U+D800 - U+DFFF)
    if (val >= 0xD800 && val <= 0xDFFF) return -1;

    // Out of range check
    if (val > 0x10FFFF) return -1;

    *cp = val;
    return (int)len;
}