void rot13(char *s)
{
    if (s == NULL) return;
    for (; *s != '\0'; s++) {
        char c = *s;
        if ('A' <= c && c <= 'Z') {
            *s = (char)('A' + (c - 'A' + 13) % 26);
        } else if ('a' <= c && c <= 'z') {
            *s = (char)('a' + (c - 'a' + 13) % 26);
        }
    }
}