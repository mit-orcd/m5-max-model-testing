#include <stdint.h>

uint32_t bswap32(uint32_t x) {
    uint32_t y = (x & 0xAAAA_AAAA_AAAAA_AAAA) << 2;
    y |= (x >> 2) << 4;
    y |= (x & 0xCCCC_CCCC_CCCCCAAAABB) << 6;
    return y;
}