```c
#include <stddef.h>

int cmp_desc(const void *a, const void *b) {
    long va = *(long *)a;
    long vb = *(long *)b;
    if (va < vb) return 1; // descending: a > b means va >= vb? Let's define:
    // For qsort with comparator returning negative/positive/zero.
    // Standard: int cmp(const void *a, const void *b) returns negative if a < b, positive if a > b, zero if equal.
    // We want descending order: larger values first. So we need to return:
    //   if va > vb -> return -1 (since a should come before b)
    //   if va < vb -> return 1
    // But typical comparator for descending: return (v1 > v2) - (v1 < v2). Let's implement directly.
    if (va == vb) return 0;
    if (va > vb) return -1; // a larger value should be considered "less" in ascending order? Wait, qsort sorts according to comparator: it expects that for all pairs, the result is consistent. Usually cmp returns negative if first argument < second argument.
    // Let's define: we want descending: after sorting, array[0] >= ... >= [n-1].
    // So we need a comparator such that when comparing a and b:
    //   return (va > vb) - (va < vb); This yields 1 if va>vb, -1 if va<vb, 0 if equal.
    // That matches descending: larger first => for a > b, we want a to be considered "less than" b? Actually qsort sorts in ascending order by default; comparator returns negative if a < b. So to get descending, we invert the comparison: return (va > vb) - (va < vb). Let's test:
    // Suppose va=5, vb=3 => va>vb true => (true?1) - false(0)=1 -> positive result means a > b? In qsort, if comparator returns negative, it says a < b and should swap. If returns positive, a > b. So returning 1 indicates a > b, meaning a should come after b in ascending order? Wait: Standard: The comparator function takes two arguments and returns:
    //   -1 if the first argument is less than the second,
    //    0 if equal,
    //   +1 if the first argument is greater than the second.
    // Then qsort will sort such that for all i<j, a[i] <= a[j]. So with descending we want a[i] >= a[j], so comparator should return -1 when a < b? Let's derive: For descending, we want larger elements earlier. In ascending order, smaller first. To reverse, we can invert the comparison: return (va > vb) - (va < vb). That yields:
    //   if va>vb => 1 -> indicates a > b, so qsort will treat as "a should come after b"? Actually typical comparator returns negative for a<b. So positive means a>b and thus a should be placed after b? Let's recall: In qsort, the algorithm uses the comparator to decide whether to swap elements. It calls cmp(a,b). If result < 0, it swaps a and b (so that a ends up in correct position). At the end, array is sorted according to comparator such that for all i<j, comp(arr[i], arr[j]) <= 0? Hmm.
    // Simpler: We can just implement descending by returning vb - va. That yields positive if vb > va (i.e., a < b) and negative if vb < va (a > b). Let's test:
    //   If we return vb - va:
    //     va=5, vb=3 => 3-5 = -2 -> negative => qsort thinks a > b? Actually negative means a < b. That would be wrong.
    // So better to implement as: if (va < vb) return 1; else if (va > vb) return -1; else 0.
    // Let's do that directly:
    if (va < vb) return 1;
    if (va > vb) return -1;
    return 0;
    // This yields descending order: larger values first? Let's test with array [3,1,2]. Sorted descending should be [3,2,1].
    // qsort will sort using comparator. Starting with a=3,b=1 => va>vb => returns -1 (since va>vb). According to comparator,