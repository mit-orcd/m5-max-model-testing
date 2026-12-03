/* arena allocator – C11 */
#include <stddef.h>
#include <stdbool.h>
#include <stdalign.h>
#include <string.h>

typedef struct block_header {
    size_t size_and_used;               /* low bit = used flag, rest = block size */
} block_header;

/* global arena state (pointers themselves are not stored inside the arena) */
static unsigned char *arena_base = NULL;
static size_t arena_total = 0;
static block_header *free_head = NULL;

/* --------------------------------------------------------------- */
/* helpers for header/footer and free‑list pointers                */
#define USED_FLAG ((size_t)1)

static inline size_t blk_size(const block_header *h) { return h->size_and_used & ~USED_FLAG; }
static inline bool   blk_used(const block_header *h) { return (h->size_and_used & USED_FLAG) != 0; }
static inline void   set_blk(block_header *h, size_t sz, bool used)
{
    h->size_and_used = sz | (used ? USED_FLAG : 0);
}

/* footer stores only the size (without flag) */
static inline size_t *footer_of(const block_header *h)
{
    return (size_t *)((const unsigned char *)h + blk_size(h) - sizeof(size_t));
}

/* free‑list links are stored in the payload area of a free block */
static inline block_header **free_next(block_header *h)
{
    return (block_header **)((unsigned char *)h + sizeof(block_header));
}
static inline block_header **free_prev(block_header *h)
{
    return (block_header **)((unsigned char *)h + sizeof(block_header) + sizeof(void *));
}

/* --------------------------------------------------------------- */
static void insert_free(block_header *h)
{
    *free_next(h) = free_head;
    *free_prev(h) = NULL;
    if (free_head) *free_prev(free_head) = h;
    free_head = h;
}
static void remove_free(block_header *h)
{
    block_header *next = *free_next(h);
    block_header *prev = *free_prev(h);
    if (prev) *free_next(prev) = next;
    else      free_head = next;
    if (next) *free_prev(next) = prev;
}

/* --------------------------------------------------------------- */
void arena_init(void *buf, size_t size)
{
    arena_base  = (unsigned char *)buf;
    arena_total = size;
    free_head   = NULL;

    if (size < sizeof(block_header) + sizeof(size_t))
        return;                                 /* not enough space for even one block */

    block_header *init = (block_header *)arena_base;
    set_blk(init, size, false);
    *footer_of(init) = size;

    *free_next(init) = NULL;
    *free_prev(init) = NULL;
    free_head = init;
}

/* --------------------------------------------------------------- */
void *arena_alloc(size_t n)
{
    if (n == 0) return NULL;

    const size_t align = alignof(max_align_t);
    size_t payload = (n + align - 1) & ~(align - 1);
    size_t total   = payload + sizeof(block_header) + sizeof(size_t);
    total = (total + align - 1) & ~(align - 1);   /* keep header aligned */

    const size_t MIN_FREE = sizeof(block_header) + 2 * sizeof(void *) + sizeof(size_t);

    for (block_header *cur = free_head; cur; cur = *free_next(cur)) {
        size_t sz = blk_size(cur);
        if (sz < total) continue;

        remove_free(cur);

        size_t remaining = sz - total;
        if (remaining >= MIN_FREE) {
            /* split */
            block_header *new_free = (block_header *)((unsigned char *)cur + total);
            set_blk(new_free, remaining, false);
            *footer_of(new_free) = remaining;

            set_blk(cur, total, true);
            *footer_of(cur) = total;

            insert_free(new_free);
        } else {
            /* allocate whole block */
            set_blk(cur, sz, true);
            /* footer already contains sz */
        }
        return (void *)((unsigned char *)cur + sizeof(block_header));
    }
    return NULL;                                 /* out of memory */
}

/* --------------------------------------------------------------- */
void arena_free(void *p)
{
    if (!p) return;

    block_header *hdr = (block_header *)((unsigned char *)p - sizeof(block_header));
    set_blk(hdr, blk_size(hdr), false);

    unsigned char *base = arena_base;
    unsigned char *end  = arena_base + arena_total;

    /* coalesce with previous block */
    if ((unsigned char *)hdr > base + sizeof(size_t)) {
        size_t prev_sz = *(size_t *)((unsigned char *)hdr - sizeof(size_t));
        block_header *prev = (block_header *)((unsigned char *)hdr - prev_sz);
        if (!blk_used(prev)) {
            remove_free(prev);
            size_t new_sz = prev_sz + blk_size(hdr);
            set_blk(prev, new_sz, false);
            *footer_of(prev) = new_sz;
            hdr = prev;
        }
    }

    /* coalesce with next block */
    unsigned char *next_ptr = (unsigned char *)hdr + blk_size(hdr);
    if (next_ptr < end) {
        block_header *next = (block_header *)next_ptr;
        if (!blk_used(next)) {
            remove_free(next);
            size_t new_sz = blk_size(hdr) + blk_size(next);
            set_blk(hdr, new_sz, false);
            *footer_of(hdr) = new_sz;
        }
    }

    insert_free(hdr);
}

/* --------------------------------------------------------------- */
void *arena_realloc(void *p, size_t n)
{
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    block_header *hdr = (block_header *)((unsigned char *)p - sizeof(block_header));
    size_t old_sz = blk_size(hdr);

    const size_t align = alignof(max_align_t);
    size_t payload = (n + align - 1) & ~(align - 1);
    size_t total   = payload + sizeof(block_header) + sizeof(size_t);
    total = (total + align - 1) & ~(align - 1);

    const size_t MIN_FREE = sizeof(block_header) + 2 * sizeof(void *) + sizeof(size_t);
    size_t old_payload = old_sz - sizeof(block_header) - sizeof(size_t);

    if (total <= old_sz) {
        /* shrink in place, possibly split */
        size_t excess = old_sz - total;
        if (excess >= MIN_FREE) {
            set_blk(hdr, total, true);
            *footer_of(hdr) = total;

            block_header *new_free = (block_header *)((unsigned char *)hdr + total);
            set_blk(new_free, excess, false);
            *footer_of(new_free) = excess;
            insert_free(new_free);
        }
        return p;
    }

    /* try to expand into following free block */
    unsigned char *end = arena_base + arena_total;
    unsigned char *next_ptr = (unsigned char *)hdr + old_sz;
    if (next_ptr < end) {
        block_header *next = (block_header *)next_ptr;
        if (!blk_used(next)) {
            size_t combined = old_sz + blk_size(next);
            if (combined >= total) {
                remove_free(next);
                size_t remaining = combined - total;
                set_blk(hdr, total, true);
                *footer_of(hdr) = total;

                if (remaining >= MIN_FREE) {
                    block_header *new_free = (block_header *)((unsigned char *)hdr + total);
                    set_blk(new_free, remaining, false);
                    *footer_of(new_free) = remaining;
                    insert_free(new_free);
                } else {
                    set_blk(hdr, combined, true);
                    *footer_of(hdr) = combined;
                }
                return p;
            }
        }
    }

    /* allocate new block, copy, free old */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    memcpy(newp, p, old_payload < n ? old_payload : n);
    arena_free(p);
    return newp;
}