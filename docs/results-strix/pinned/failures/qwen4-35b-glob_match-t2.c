int glob_match(const char *pat, const char *str) {
    const char *p, *s;
    const char *star_p, *star_s;

    while (1) {
        if (*pat && *pat != '?') {
            p = pat;
            s = str;
            while (*p && *p != '?' && *p != '*') {
                if (*p++ != *s++)
                    goto backtrack;
            }
            str = s;
            pat = p;
            if (!*pat)
                return !*str;
        } else if (*pat == '?') {
            if (!*str)
                return 0;
            pat++;
            str++;
        } else {
            star_p = pat++;
            star_s = str;
            continue;
        backtrack:
            if (star_p && star_s <= str) {
                str = ++star_s;
                pat = star_p;
            } else {
                return 0;
            }
        }
    }
}