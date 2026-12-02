```c
#include <stddef.h>

int cmp_desc(const void *a, const void *b) {
    long va = *(long *)a;
    long vb = *(long *)b;
    if (va < vb) return 1; // descending: a > b means va > vb? Let's define:
    // For qsort with comparator returning negative/positive/zero.
    // Standard: int cmp(const void *a, const void *b) returns negative if a < b, positive if a > b, zero if equal.
    // We want descending order: larger values first. So we need to return:
    //   if va > vb -> return -1 (since a should come before b)
    //   if va < vb -> return 1
    // But typical comparator for descending: return (v1 > v2) ? -1 : ... 
    // Let's implement straightforwardly:
    // We want sort such that after qsort, array is in descending order.
    // So we need to define cmp(a,b) so that if a > b then it returns negative? Actually qsort expects: 
    //   If the first argument is less than the second, return negative; greater, positive; equal zero.
    // For descending, we want larger elements earlier. So when va > vb, we want to indicate a should come before b => return negative (since a < b? Wait typical comparator: 
    //   qsort uses compare(a,b): if compare returns negative, a is considered less than b and placed first in ascending order.
    // For descending, we can invert the comparison: return -1 when va > vb. So:
    //   if (va > vb) return -1;
    //   else if (va < vb) return 1;
    //   else return 0;
    // Let's implement that.
    
    if (va > vb) return -1; // a larger value should come before b -> treat as less? Actually we want descending: a > b => a should be placed earlier. In qsort, when comparator returns negative for a<b? Wait typical: 
    //   The comparator function takes two arguments and returns:
    //       < 0 if first argument is less than second,
    //        > 0 if first argument is greater than second,
    //        = 0 if equal.
    // For ascending sort, we want a < b => return negative. So for descending, we want a > b to be considered "less" (i.e., placed earlier). So we can swap the condition: 
    //   If va > vb -> return -1 (meaning a is "less than" b in comparator's view? Actually qsort will treat that as a < b? Let's recall algorithm:
    //   It uses compare(a,b) to decide order. In the loop, it swaps if needed. The final array is sorted according to the comparator: after sorting, for all i<j, cmp(arr[i], arr[j]) <= 0 (i.e., arr[i] <= arr[j]). So we want descending: we need arr[i] >= arr[j]. So we can define cmp such that it returns negative when va > vb? Let's test:
    //   Suppose we have two elements a=5, b=3. For descending order, 5 should come before 3. In qsort with comparator returning -1 for (a,b) means a < b? Actually if cmp(a,b) returns negative => a is considered less than b and placed earlier in ascending sort. But we want a to be earlier even though it's larger. So we need cmp to return positive when va > vb, because then qsort will think a > b and place a after b? Wait typical: 
    //   In C++ std::sort comparator: returns negative if a < b; positive if a > b; zero equal.
    //   For ascending sort, we want a < b => return -1. So for descending, we want a > b to be considered "less" (i.e., placed earlier). That means when va > vb, we should return negative? Let's check: If we set cmp(a,b) = (va > vb) ? -1 : 1; then:
    //   For va=5, vb=3 => va>vb true => return -1. qsort will treat a as less than b and place it earlier in ascending order? That would give [3,5] which is wrong.
    // So we need opposite: when va > vb, we want to indicate that a should come after b (i.e., larger value later) for descending? Actually descending means largest first. So if va > vb, then a should be placed before b. In q