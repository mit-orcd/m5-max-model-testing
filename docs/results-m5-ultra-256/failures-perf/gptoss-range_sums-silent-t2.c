#include <stddef.h>
#include <stdlib.h>

void range_sums(const int *a, size_t n,
                const size_t *lo, const size_t *hi,
                size_t q, long long *out)
{
    if (n == 0 || q == 0) return;

    /* Build prefix sums: p[0] = 0, p[i+1] = sum of a[0..i] */
    long long *p = malloc((n + 1) * sizeof(long long));
    if (!p) return;  /* allocation failed – nothing to do */

    p[0] = 0;
    for (size_t i = 0; i < n; ++i)
        p[i + 1] = p[i] + a[i];

    /* Answer each query in O(1) */
    for (size_t i = 0; i < q; ++i)
        out[i] = p[hi[i] + 1] - p[lo[i]];

    free(p);
}