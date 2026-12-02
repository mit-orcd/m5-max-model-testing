```c
int parse_csv_ints(const char *s, int *out, int max)
{
    int count = 0;
    const char *p = s;

    while (*p) {
        int sign = 1;
        int val = 0;

        if (*p == '-') {
            sign = -1;
            p++;
        }
        while (*p >= '0' && *p <= '9') {
            val = val * 10 + (*p - '0');
            p++;
        }
        val *= sign;

        if (count < max) {
            out[count] = val;
        }
        count++;

        if (*p