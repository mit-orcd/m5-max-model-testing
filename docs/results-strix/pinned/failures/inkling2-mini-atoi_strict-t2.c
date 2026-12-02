int atoi_strict(const char *s, int *out)
{
    if (s == NULL || out == NULL)
        return -1;

    const char *p = s;
    int neg = 0;

    if (*p == '-') {
        neg = 1;
        p++;
    }

    if (*p < '0' || *p > '9')
        return -1;

    long value = 0;
    while (*p >= '0' && *p <= '9') {
        value = value * 10 + (*p - '0');
        p++;
    }

    if (*p != '\0')
        return -1;

    if (neg)
        value = -value;

    *out = (int)value;
    return 0;
}