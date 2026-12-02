void reverse_string(char *s) {
    if (s == NULL) return;

    char *end = s;
    while (*end) ++end;
    --end;

    char *start = s;
    while (start < end) {
        char tmp = *start;
        *start = *end;
        *end = tmp;
        ++start;
        --end;
    }
}