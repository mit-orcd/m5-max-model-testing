/* range_sums.c
 *
 * Compute sum of a[lo[i]..hi[i]] for each query i.
 * Uses a prefix sum array for O(1) query time.
 *
 * Parameters:
 *   a   : input array of ints (length n)
 *   n   : number of elements in a
 *   lo  : lower bounds of queries (length q)
 *   hi  : upper bounds of queries (length q)
 *   q   : number of queries
 *   out : output array (length q) to receive the sums
 *
 * All indices satisfy 0 <= lo[i] <= hi[i] < n.
 */

#include <stddef.h>
#include <stdlib.h>

void range_sums(const int *a, size_t n,
                const size_t *lo, const size_t *hi,
                size_t q, long long *out)
{
    /* Allocate prefix sum array: pref[0] = 0, pref[i+1] = sum_{k=0}^{i} a[k] */
    long long *pref = (long long *)malloc((n + 1) * sizeof(long long));
    if (!pref) return;                     /* allocation failure – silently ignore */
    pref[0] = 0;

    for (size_t i = 0; i < n; ++i) {
        pref[i + 1] = pref[i] + a[i];
    }

    for (size_t i = 0; i < q; ++i) {
        /* Safe because lo[i] and hi[i] are guaranteed within bounds */
        out[i] = pref[hi[i] + 1] - pref[lo[i]];
    }

    free(pref);
}