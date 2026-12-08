int glob_match(const char *pat, const char *str) {
    const char *p, *s;
    const char *star_p, *star_s;

    while (1) {
        if (*pat && *pat != '?') {
            for (p = s = pat; *p && *p != '?'; p++)
                s++;
            if (s - pat > 0) {
                while (*str) {
                    if (memcmp(pat, str, s - pat) == 0)
                        break;
                    str++;
                }
                if (!*str)
                    return 0;
                pat += s - pat;
                str += s - pat;
                continue;
            }
        }
        if (!*pat && !*str)
            return 1;
        if (!*pat)
            return 0;
        if (*pat == '?') {
            if (!*str)
                return 0;
            pat++;
            str++;
        } else {
            star_p = pat++;
            star_s = str;
        }
    }
    while (*star_s) {
        if (glob_match(pat, star_s))
            return 1;
        star_s++;
    }
    return 0;
}