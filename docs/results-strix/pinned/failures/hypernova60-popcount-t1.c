#include <stddef.h>

static unsigned popcount(unsigned x)
{
    /* 8-bit parallel count */
    x = x - ((x >> 1) & 0x55555555U);
    x = (x & 0x33333333U) + ((x >> 2) & 0x33333333U);
    x = (x + (x >> 4)) & 0x0F0F0F0FU;

    /* accumulate to 32 bits */
    x = x + (x >> 8);
    x = x + (x >> 16);

    return x & 0xFFU;
}