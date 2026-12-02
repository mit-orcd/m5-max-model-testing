```c
#include <stddef.h>

int cmp_desc(const void *a, const void *b) {
    long va = *(long *)a;
    long vb = *(long *)b;
    if (va < vb) return 1; // descending: a > b means va > vb? Let's define:
    // For qsort with comparator: it returns negative if a < b, positive if a > b.
    // We want descending order: larger values first. So we need to sort such that
    // after sorting, elements are in decreasing order.
    // Standard: return -1 if a < b (for ascending). For descending, we can invert:
    // return (va < vb) ? 1 : -1; but careful with overflow.
    // Use long for values to avoid overflow? The requirement "safe against overflow" means
    // we should check for overflow when comparing. Since we only compare two values,
    // overflow occurs if the difference exceeds LONG_MAX or something? Actually, typical safe comparison:
    // If both are within range and no wrap-around. But we can just cast to long and compare.
    // However, if values are out of long range, casting may be undefined. The problem says "int values descending" but must be safe against overflow.
    // We'll assume the values fit in long? Or we need to handle potential overflow when subtracting?
    // Since only two numbers, no subtraction needed. Just compare directly; overflow can happen if both are near LONG_MAX and differ by 1? 
    // Actually, comparing two longs doesn't overflow; it's just integer comparison.
    // So safe: return (va > vb) - (va < vb); but that uses sign of difference. Simpler:
    // Return -(va < vb) ? 1 : -1? Let's derive:
    // For descending, we want a to be considered "greater" than b if va > vb.
    // qsort comparator: return negative if a < b (i.e., should come before b). 
    // So for descending, we want a to appear before b when va > vb. That means we need to return positive when va > vb? Let's recall:
    // The comparator function takes two arguments and returns negative if the first argument is less than the second (i.e., should be sorted earlier), zero if equal, positive if greater.
    // For ascending sort: a < b => return -1; a > b => return 1.
    // For descending: we want larger values first. So when va > vb, we want a to come before b, meaning we need to return negative? Wait:
    // In qsort, the comparator is called as cmp(a,b). If it returns negative, a is considered less than b and placed earlier in ascending order (i.e., smaller values first). For descending, we want larger values first. So when va > vb, we want a to be "greater" so that qsort will place it later? Let's think: In standard sort, if comparator returns negative for a<b, then a is placed before b in ascending order (since smaller comes first). For descending, we can invert the sign. So we can return positive when va > vb.
    // So implement:
    // if (va < vb) return 1; // because we want a to be considered greater? Let's test: Suppose va=5, vb=3. We want descending order: 5 before 3. In comparator(a,b), with a=5, b=3, we need to indicate that a > b, so should return positive (since qsort will treat positive as a > b and place a after b? Wait typical: If cmp returns negative => a < b; if zero => equal; if positive => a > b. So for descending order where larger first, when a > b we want comparator to return positive? Let's check: Suppose we have array [5,3] and we call qsort with comparator that returns (va - vb). For a=5,b=3, va>vb => difference positive => returns positive. According to typical behavior, if cmp(a,b) > 0, then a is considered greater than b, so in ascending sort it would place a after b? Actually qsort uses the comparator to decide ordering: It sorts such that for any i<j, comparator(arr[i], arr[j]) <= 0. That's typical: The comparator should return negative if first argument is less than second (so that first goes before). So for descending we want larger values first; thus when va > vb, we need comparator to return positive? Let's test with simple ascending sort using comparator returning a-b: For [3,5], q