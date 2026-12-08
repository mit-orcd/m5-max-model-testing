#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp) {
    if (n == 0 || cp == NULL) return -1;

    unsigned char c = s[0];
    
    // 1-byte sequence (ASCII)
    if (c < 0x80) {
        *cp = c;
        return 1;
    }
    
    // Check for invalid lead bytes: 0x80-0xBF (continuation bytes), 0xFE-0xFF
    if ((c & 0xC0) == 0x80 || c >= 0xFE) {
        return -1;
    }

    int bytes;
    uint32_t min_cp;
    
    if ((c & 0xE0) == 0xC0) {
        bytes = 2;
        min_cp = 0x80;
        *cp = c & 0x1F;
    } else if ((c & 0xF0) == 0xE0) {
        bytes = 3;
        min_cp = 0x800;
        *cp = c & 0x0F;
    } else if ((c & 0xF8) == 0xF0) {
        bytes = 4;
        min_cp = 0x10000;
        *cp = c & 0x07;
    } else {
        // 5- and 6-byte sequences are obsolete and invalid in UTF-8
        return -1;
    }

    if (n < (size_t)bytes) {
        return -1; // truncated
    }

    // Check continuation bytes
    for (int i = 1; i < bytes; i++) {
        unsigned char cont = s[i];
        if ((cont & 0xC0) != 0x80) {
            return -1; // invalid continuation byte
        }
        *cp = (*cp << 6) | (cont & 0x3F);
    }

    // Check for overlong encoding
    if ((bytes == 2 && *cp < 0x80) ||
        (bytes == 3 && *cp < 0x800) ||
        (bytes == 4 && *cp < 0x10000)) {
        return -1; // overlong encoding
    }

    // Check for surrogate pairs (U+D800..U+DFFF)
    if (*cp >= 0xD800 && *cp <= 0xDFFF) {
        return -1;
    }

    // Check for code points above U+10FFFF
    if (*cp > 0x10FFFF) {
        return -1;
    }

    return bytes;
}