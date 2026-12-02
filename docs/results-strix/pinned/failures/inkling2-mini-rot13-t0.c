void rot13(char *s)
{
    if (s == NULL) return;
    for (size_t i = 0; s[i] != '\0'; ++i) {
        char c = s[i];
        if (c >= 'A' && c <= 'Z') {
            s[i] = (char)('A' + (c - 'A' + 13) % 26);
        } else if (c >= 'a' && c <= 'z') {
            s[i] = (char)('a' + (c - 'a' + 13) % 26);
        }
    }
}