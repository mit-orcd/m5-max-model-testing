```c
#include <stddef.h>
#include <string.h>

int csv_field(const char *line, int idx, char *out, size_t cap) {
    if (line == NULL || out == NULL || cap == 0) {
        return -1;
    }

    const char *p = line;
    int field_num = 0;
    int in_quotes = 0;
    size_t out_len = 0;
    const char *field_start = NULL;
    size_t field_len = 0;

    while (*p != '\0' && field_num <= idx) {
        if (!in_quotes && *p == '"') {
            in_quotes = 1;
            field_start = p + 1;
            field_len = 0;
            p++;
        } else if (in_quotes) {
            if (*p == '"') {
                if (p[1] == '"') {
                    // Escaped quote: ""
                    if (out != NULL && out_len < cap - 1) {
                        out[out_len++] = '"';
                    }
                    field_len++;
                    p += 2;
                } else {
                    // End of quoted field
                    in_quotes = 0;
                    p++;
                }
            } else {
                // Regular character in quoted field
                if (out != NULL && out_len < cap - 1) {
                    out[out_len++] = *p;
                }
                field_len++;
                p++;
            }
        } else {
            // Unquoted field
            if (*p == ',') {
                if (field_num == idx) {
                    // Found the field
                    break;
                }
                field_num++;
                field_start = NULL;
                field_len = 0;
                p++;
            } else {
                if (field_start == NULL) {
                    field_start = p;
                    field_len = 0;
                }
                field_len++;
                p++;
            }
        }
    }

    if (field_num == idx) {
        // Copy the field content if output buffer provided
        if (out != NULL && cap > 0) {
            // Determine actual field length (handle trailing comma or end-of-string)
            const char *end = p;
            if (*p == ',') {
                end = p;
            } else if (*p == '\0') {
                end = p;
            } else {
                // Continue scanning to find end of field
                while (*end != '\0' && *end != ',') {
                    if (!in_quotes && *end == '"') {
                        in_quotes = 1;
                        end++;
                    } else if (in_quotes && *end == '"') {
                        if (end[1] == '"') {
                            end += 2;
                        } else {
                            in_quotes = 0;
                            end++;
                        }
                    } else {
                        end++;
                    }
                }
            }

            // Copy field content (respects quoting rules)
            int in_quotes_copy = 0;
            const char *copy_start = field_start;
            const char *copy_end = end;
            size_t real_len = 0;

            // Skip leading quote if present
            if (copy_start != NULL && copy_start > line && *(copy_start - 1) == '"') {
                copy_start--;
            }

            // Scan from copy_start to copy_end to extract unescaped content
            const char *src = copy_start;
            while (src < copy_end && real_len < (size_t)(cap - 1)) {
                if (*src == '"') {
                    if (src + 1 < copy_end && src[1] == '"') {
                        out[real_len++] = '"';
                        src += 2;
                    } else {
                        src++;
                    }
                } else {
                    out[real_len++] = *src++;
                }
            }
            out[real_len] = '\0';
        }

        // Calculate the unescaped length
        int in_quotes_len = 0;
        const char *scan = field_start;
        const char *scan_end = p;

        if (field_start == NULL) {
            // Handle unquoted field
            scan = p - field_len;
            scan_end = p;
        } else {
            if (scan > line && *(scan - 1) == '"') {
                scan--;
            }
            // Adjust scan_end to end of field (skip trailing quote if any)
            while (scan_end > scan && *(scan_end - 1) == '"') {
                scan_end--;
            }
        }

        for (const char *q = scan; q < scan_end; ) {
            if (*q == '"') {
                if (q + 1 < scan_end && q[1] == '"') {
                    out_len++;
                    q += 2;
                } else {
                    q++;
                }
            } else {
                out_len++;
                q++;
            }
        }

        return (int