#include <stdlib.h>

int parse_csv_ints(const char *s, int *out, int max) {
    int count = 0;
    char *endptr;

    while (s && count < max) {
        long val = strtol(s, &endptr, 10);
        out[count++] = (int)val;
        
        if (*endptr == '\0') {
            break;
        }
        if (*endptr == ',') {
            s = endptr + 1;
        } else {
            break;
        }
    }

    return count;
}