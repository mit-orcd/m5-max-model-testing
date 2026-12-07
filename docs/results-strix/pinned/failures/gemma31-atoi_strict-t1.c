int atoi_strict(const char *s, int *out) {
    if (s == NULL || *s == '\0') {
        return -1;
    }

    int sign = 1;
    if (*s == '-') {
        sign = -1;
        s++;
        if (*s == '\0') {
            return -1;
        }
    } else if (*s == '+') {
        s++;
        if (*s == '\0') {
            return -1;
        }
    }

    long val = 0;
    while (*s != '\0') {
        if (*s < '0' || *s > '9') {
            return -1;
        }
        val = val * 10 + (*s - '0');
        s++;
    }

    *out = (int)(val * sign);
    return 0;
}