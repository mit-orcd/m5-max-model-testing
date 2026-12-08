/* Fixed‑buffer arena allocator – C11 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>
#include <stdbool.h>

/* ---------- internal structures ---------- */
typedef struct BlockHeader {
    size_t size;                 /* total size of this block (incl. header) */
    struct BlockHeader *prev;    /* previous block in memory order */
    struct BlockHeader *next;    /* next block in memory order */
    _Bool free;                  /* 1 = free, 0 = allocated */
} BlockHeader alignas(max_align_t);

/* ---------- global arena state (inside the buffer) ---------- */
static unsigned char *arena_buf   = NULL;   /* start of arena */
static size_t        arena_total = 0;       /* total bytes given to arena */
static BlockHeader  *arena_head  = NULL;   /* first block in the arena */

/* ---------- helper utilities ---------- */
static size_t round_up(size_t n, size_t align)
{
    return (n + align - 1) & ~(align - 1);
}

/* coalesce a block with adjacent free ones */
static void coalesce(BlockHeader *b)
{
    /* merge with previous */
    if (b->prev && b->prev->free) {
        b->prev->size += b->size;
        b->prev->next = b->next;
        if (b->next) b->next->prev = b->prev;
        b = b->prev;
    }
    /* merge with next */
    if (b->next && b->next->free) {
        b->size += b->next->size;
        b->next = b->next->next;
        if (b->next) b->next->prev = b;
    }
}

/* ---------- public API ---------- */
void arena_init(void *buf, size_t size)
{
    if (!buf || size < sizeof(BlockHeader))
        return;                     /* unusable – caller must ensure proper size */

    arena_buf   = (unsigned char *)buf;
    arena_total = size;

    arena_head = (BlockHeader *)arena_buf;
    arena_head->size = size;
    arena_head->prev = NULL;
    arena_head->next = NULL;
    arena_head->free = 1;
}

/* allocate n bytes, aligned for any type */
void *arena_alloc(size_t n)
{
    if (n == 0) return NULL;

    const size_t align = _Alignof(max_align_t);
    size_t need = round_up(sizeof(BlockHeader) + n, align);

    for (BlockHeader *b = arena_head; b; b = b->next) {
        if (b->free && b->size >= need) {
            size_t excess = b->size - need;

            /* split if remainder can hold a new free block */
            if (excess >= sizeof(BlockHeader) + align) {
                BlockHeader *new_free = (BlockHeader *)((unsigned char *)b + need);
                new_free->size = excess;
                new_free->free = 1;
                new_free->prev = b;
                new_free->next = b->next;
                if (b->next) b->next->prev = new_free;
                b->next = new_free;
                b->size = need;
            }

            b->free = 0;
            return (void *)(b + 1);   /* payload starts just after header */
        }
    }
    return NULL;    /* out of memory */
}

/* free a previously allocated block */
void arena_free(void *p)
{
    if (!p) return;

    BlockHeader *b = ((BlockHeader *)p) - 1;
    b->free = 1;
    coalesce(b);
}

/* resize a previously allocated block */
void *arena_realloc(void *p, size_t n)
{
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    const size_t align = _Alignof(max_align_t);
    BlockHeader *b = ((BlockHeader *)p) - 1;
    size_t old_payload = b->size - sizeof(BlockHeader);
    size_t need = round_up(sizeof(BlockHeader) + n, align);

    /* shrink in place if possible (optional, but harmless) */
    if (need <= b->size) {
        size_t excess = b->size - need;
        if (excess >= sizeof(BlockHeader) + align) {
            BlockHeader *new_free = (BlockHeader *)((unsigned char *)b + need);
            new_free->size = excess;
            new_free->free = 1;
            new_free->prev = b;
            new_free->next = b->next;
            if (b->next) b->next->prev = new_free;
            b->next = new_free;
            b->size = need;
            coalesce(new_free);
        }
        return p;
    }

    /* try to grow into the next free block */
    if (b->next && b->next->free && (b->size + b->next->size) >= need) {
        BlockHeader *next = b->next;
        b->size += next->size;
        b->next = next->next;
        if (next->next) next->next->prev = b;
        b->free = 0;   /* already allocated */

        /* possibly split the enlarged block */
        size_t excess = b->size - need;
        if (excess >= sizeof(BlockHeader) + align) {
            BlockHeader *new_free = (BlockHeader *)((unsigned char *)b + need);
            new_free->size = excess;
            new_free->free = 1;
            new_free->prev = b;
            new_free->next = b->next;
            if (b->next) b->next->prev = new_free;
            b->next = new_free;
            b->size = need;
            coalesce(new_free);
        }
        return p;
    }

    /* otherwise allocate a new block, copy, and free old */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    memcpy(newp, p, old_payload < n ? old_payload : n);
    arena_free(p);
    return newp;
}