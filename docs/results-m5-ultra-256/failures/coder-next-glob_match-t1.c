#include <string.h>

int glob_match(const char *pat, const char *str) {
    const char *str_ptr = str;
    const char *pat_ptr = pat;
    const char *str_star_pos = NULL;
    const char *pat_star_pos = NULL;

    while (*str_ptr != '\0') {
        if (*pat_ptr == '*') {
            pat_star_pos = pat_ptr + 1;
            str_star_pos = str_ptr;
            pat_ptr++;
        } else if (*pat_ptr == '\0' || *pat_ptr == '?' || *pat_ptr == *str_ptr) {
            if (*pat_ptr == '?') {
                if (*str_ptr == '\0') {
                    return 0;
                }
            }
            pat_ptr++;
            str_ptr++;
        } else {
            if (pat_star_pos != NULL) {
                pat_ptr = pat_star_pos;
                str_star_pos++;
                str_ptr = str_star_pos;
            } else {
                return 0;
            }
        }
    }

    while (*pat_ptr == '*') {
        pat_ptr++;
    }

    return *pat_ptr == '\0';
}