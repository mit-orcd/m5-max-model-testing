/* range_sums.c - C11 implementation */
#include <stddef.h>
#include <stdlib.h>

void range_sums(const int * restrict a,
                size_t n,
                const size_t * restrict lo,
                const size_t * restrict hi,
                size_t q,
                long long * restrict out)
{
    /* Prefix sums: pref[i] = sum_{k=0}^{i-1} a[k] */
    long long *pref = malloc((n + 1) * sizeof *pref);
    if (!pref) return;                     /* allocation failure: nothing to do */

    pref[0] = 0;
    for (size_t i = 0; i < n; ++i)
        pref[i + 1] = pref[i] + a[i];

    for (size_t i = 0; i < q; ++i) {
        size_t l = lo[i];
        size_t h = hi[i];
        out[i] = pref[h + 1] - pref[l];
    }

    free(pref);
}