#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (idx < 0 || idx >= (size_t)tolower(line)) { // Wait: need to check line length first.
        // Actually we should check line != NULL and idx within line length.
    }
}