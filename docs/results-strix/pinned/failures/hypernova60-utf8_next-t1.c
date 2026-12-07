#include <stddef.h>
#include <stdint.h>

int utf8_next(const unsigned char *s, size_t n, uint32_t *cp)
{
    if (!s || !cp) return -1;
    if (n == 0) return -1;

    unsigned char b0 = s[0];

    /* 1‑byte (ASCII) */
    if ((b0 & 0x80) == 0x00) {
        *cp = b0;
        return 1;
    }

    /* 2‑byte */
    if ((b0 & 0xE0) == 0xC0) {
        if (n < 2) return -1;
        unsigned char b1 = s[1];
        if ((b1 & 0xC0) != 0x80) return -1;

        uint32_t cp = ((b0 & 0x1F) << 6) | (b1 & 0x3F);
        if (cp < 0x80) return -1;               /* overlong */
        if (cp > 0x10FFFF) return -1;            /* out of range */
        if (cp >= 0xD800 && cp <= 0xDFFF) return -1; /* surrogate */
        *cp = cp;
        return 2;
    }

    /* 3‑byte */
    if ((b0 & 0xF0) == 0xE0) {
        if (n < 3) return -1;
        unsigned char b1 = s[1];
        unsigned char b2 = s[2];
        if ((b1 & 0xC0) != 0x80) return -1;
        if ((b2 & 0xC0) != 0x80) return -1;

        uint32_t cp = ((b0 & 0x0F) << 12) |
                       ((b1 & 0x3F) << 6) |
                        (b2 & 0x3F);
        if (cp < 0x800) return -1;               /* overlong */
        if (cp > 0x10FFFF) return -1;
        if (cp >= 0xD800 && cp <= 0xDFFF) return -1;
        *cp = cp;
        return 3;
    }

    /* 4‑byte */
    if ((b0 & 0xF8) == 0xF0) {
        if (n < 4) return -1;
        unsigned char b1 = s[1];
        unsigned char b2 = s[2];
        unsigned char b3 = s[3];
        if ((b1 & 0xC0) != 0x80) return -1;
        if ((b2 & 0xC0) != 0x80) return -1;
        if ((b3 & 0xC0) != 0x80) return -1;

        uint32_t cp = ((b0 & 0x07) << 18) |
                       ((b1 & 0x3F) << 12) |
                       ((b2 & 0x3F) << 6) |
                        (b3 & 0x3F);
        if (cp < 0x10000) return -1;             /* overlong */
        if (cp > 0x10FFFF) return -1;
        if (cp >= 0xD800 && cp <= 0xDFFF) return -1;
        *cp = cp;
        return 4;
    }

    /* Anything else (including leading continuation byte or 5/6‑byte forms) */
    return -1;
}