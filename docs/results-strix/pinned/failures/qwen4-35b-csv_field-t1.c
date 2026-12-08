#include <stddef.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    int field = 0;
    size_t i = 0;
    size_t len = 0;

    if (!line || !out || cap == 0)
        return -1;

    for (;;) {
        if (line[i] == '"') {
            /* Quoted field */
            i++;
            while (line[i]) {
                if (line[i] == '"') {
                    if (line[i + 1] == '"') {
                        /* Escaped quote */
                        if (len < cap - 1)
                            out[len++] = '"';
                        i += 2;
                    } else {
                        /* End of quoted field */
                        i++;
                        break;
                    }
                } else {
                    if (len < cap - 1)
                        out[len++] = line[i++];
                    else
                        i++;
                }
            }
        } else {
            /* Unquoted field */
            while (line[i] && line[i] != ',') {
                if (len < cap - 1)
                    out[len++] = line[i];
                i++;
            }
        }

        if (field == idx) {
            out[len] = '\0';
            return (int)len;
        }

        if (line[i] == ',') {
            field++;
            i++;
        } else {
            break;
        }
    }

    return -1;
}