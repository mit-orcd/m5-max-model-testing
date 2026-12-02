#include <stdlib.h>
#include <string.h>

int parse_csv_ints(const char *s, int *out, int max) {
    if (s == NULL || *out == 0) return 0;
    *out = 0;
    size_t len = strlen(s);
    for (size_t i = 0; i < len && *out < max; ++i) {
        char c = s[i];
        if (c == ',') {
            // skip comma, move to next
            while (i+1 < len && s[i+1] != ',') { /* not needed */ }
            ++i;
        } else if (c == '-') {
            // expect digit after minus
            if (i+1 >= len || !isdigit(s[i+1])) break; // but input well-formed, assume ok
            i++; // consume minus
        } else if (isdigit(c)) {
            // accumulate digits
            while (i < len && isdigit(s[i])) {
                out++;
                s[i] = 0; // optional clear? not needed for parsing
                i++;
            }
        } else {
            break;
        }
    }
    return *out;
}