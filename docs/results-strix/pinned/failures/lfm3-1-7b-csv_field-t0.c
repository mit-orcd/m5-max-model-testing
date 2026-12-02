#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (idx < 0 || idx >= (size_t)tolower(line ? strlen(line) : 0)) { // need proper length check
        // Actually we should just check line[idx] is valid? The function signature: line points to a CSV line string.
        // We'll assume line is at least idx+1 chars, but better handle out-of-range by returning -1.
    }
}