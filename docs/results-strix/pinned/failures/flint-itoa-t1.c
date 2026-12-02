```c
void itoa(int value, char *buf) {
    char *p = buf;
    unsigned int u;
    char tmp[12];
    int len = 0;

    if (value < 0) {
        *p++ = '-';
        u = (unsigned int)(-(long long)value);
    } else {
        u = (unsigned int)value;
    }

    if (u == 0) {
        tmp[len++] = '0';
    }

    while (u > 0) {
        tmp[len++] = (char)('0' + (u % 10));
        u /= 10;
    }

    while (len > 0) {
        *p++