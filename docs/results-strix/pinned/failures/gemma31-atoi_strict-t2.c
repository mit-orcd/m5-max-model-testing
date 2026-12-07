int atoi_strict(const char *s, int *out) {
    if (s == NULL || *s == '\0') {
        return -1;
    }

    int sign = 1;
    const char *p = s;

    if (*p == '-') {
        sign = -1;
        p++;
    } else if (*p == '+') {
        p++;
    }

    if (*p == '\0') {
        return -1;
    }

    long val = 0;
    while (*p != '\0') {
        if (*p < '0' || *p > '9') {
            return -1;
        }
        val = val * 10 + (*p - '0');
        p++;
    }

    *out = (int)(val * sign);
    return 0;
}