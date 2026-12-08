int glob_match(const char *pat, const char *str) {
    const char *s = str, *p = pat;
    const char *s_save, *p_save;

    while (1) {
        if (*p == '*') {
            p_save = ++p;
            s_save = s;
        } else if (*p && (*p == *s || (*p == '?' && *s))) {
            p++, s++;
        } else if (s_save) {
            p = p_save;
            s = ++s_save;
        } else {
            return 0;
        }

        if (!*p) {
            while (*s == '*') s++;
            return !*s;
        }
    }
}