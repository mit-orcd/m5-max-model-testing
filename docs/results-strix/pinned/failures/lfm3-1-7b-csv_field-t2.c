#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (idx < 0 || idx >= (size_t)tolower(line ? strlen(line) : 0)) { // need proper bounds check: line length
        // Actually we should just check idx >= 0 && idx < number of fields? The problem says returns -1 if idx out of range.
        // We'll assume idx is within field count; but implement simple: if (idx < 0 || idx >= strlen(line)/???)
    }
}