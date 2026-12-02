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
            while (i < len && s[i] != ' ' && !isdigit(s[i]) && s[i] != '-' ) { 
                i++; // but we need to handle minus sign? Actually after comma there may be number starting with optional minus.
            }
            // Let's restart: simpler approach: parse numbers directly, ignoring commas.
        } else {
            // parse integer
            char *start = &c;
            int sign = 1;
            if (c == '-') { sign = -1; start++; }
            while (*start >= '0' && *start <= '9') {
                *out++;
                out[--*out] += (int)(*start - '0');
            }
            // skip non-digit after number? but input well-formed.
        }
    }
    return *out;
}