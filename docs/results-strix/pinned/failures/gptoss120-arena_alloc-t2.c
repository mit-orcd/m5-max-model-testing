#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

/* ---------- internal definitions ---------- */
typedef struct block_header {
    size_t size;                     /* low bit = allocation flag, rest = block size */
    struct block_header *prev_free; /* used only when block is free */
    struct block_header *next_free; /* used only when block is free */
} block_header;

static const size_t ALIGN = alignof(max_align_t);
static const size_t ALLOC_FLAG = (size_t)1;
static const size_t SIZE_MASK  = ~(size_t)1;

static char *arena_start = NULL;
static char *arena_end   = NULL;
static block_header *free_head = NULL;

/* helpers */
static inline size_t blk_size(const block_header *h) { return h->size & SIZE_MASK; }
static inline int    blk_alloc(const block_header *h) { return (int)(h->size & ALLOC_FLAG); }
static inline void   blk_set_alloc(block_header *h, size_t sz, int alloc) {
    h->size = (sz & SIZE_MASK) | (alloc ? ALLOC_FLAG : 0);
}
static inline size_t align_up(size_t n) {
    return (n + (ALIGN - 1)) & ~(ALIGN - 1);
}
static inline void write_footer(block_header *h) {
    size_t sz = blk_size(h);
    *((size_t *)((char *)h + sz - sizeof(size_t))) = sz;
}
static inline size_t read_footer(const block_header *h) {
    return *((size_t *)((const char *)h - sizeof(size_t)));
}

/* free‑list manipulation */
static void free_insert(block_header *h) {
    h->prev_free = NULL;
    h->next_free = free_head;
    if (free_head) free_head->prev_free = h;
    free_head = h;
}
static void free_remove(block_header *h) {
    if (h->prev_free) h->prev_free->next_free = h->next_free;
    else free_head = h->next_free;
    if (h->next_free) h->next_free->prev_free = h->prev_free;
    h->prev_free = h->next_free = NULL;
}

/* coalescing with neighbours; returns the (possibly new) start of the merged free block */
static block_header *coalesce(block_header *h) {
    /* try merge with next block */
    char *next_addr = (char *)h + blk_size(h);
    if (next_addr < arena_end) {
        block_header *next = (block_header *)next_addr;
        if (!blk_alloc(next)) {
            free_remove(next);
            size_t new_sz = blk_size(h) + blk_size(next);
            blk_set_alloc(h, new_sz, 0);
            write_footer(h);
        }
    }
    /* try merge with previous block */
    if ((char *)h > arena_start) {
        size_t prev_sz = read_footer(h);
        block_header *prev = (block_header *)((char *)h - prev_sz);
        if (!blk_alloc(prev)) {
            free_remove(prev);
            size_t new_sz = blk_size(prev) + blk_size(h);
            blk_set_alloc(prev, new_sz, 0);
            write_footer(prev);
            h = prev;
        }
    }
    return h;
}

/* ---------- public API ---------- */
void arena_init(void *buf, size_t size) {
    arena_start = (char *)buf;
    arena_end   = arena_start + size;
    free_head   = NULL;

    /* align the whole arena down to ALIGN */
    size_t usable = align_up((size_t)(arena_end - arena_start));
    if (usable < sizeof(block_header) + sizeof(size_t))
        return; /* too small, leave everything unusable */

    block_header *init = (block_header *)arena_start;
    blk_set_alloc(init, usable, 0);
    init->prev_free = init->next_free = NULL;
    write_footer(init);
    free_head = init;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t payload = align_up(n);
    size_t need = payload + sizeof(block_header);
    need = align_up(need);

    for (block_header *cur = free_head; cur; cur = cur->next_free) {
        size_t cur_sz = blk_size(cur);
        if (cur_sz >= need) {
            /* split if large enough */
            size_t remaining = cur_sz - need;
            free_remove(cur);
            if (remaining >= sizeof(block_header) + sizeof(size_t) + ALIGN) {
                block_header *rem = (block_header *)((char *)cur + need);
                blk_set_alloc(rem, remaining, 0);
                write_footer(rem);
                free_insert(rem);
                blk_set_alloc(cur, need, 1);
            } else {
                /* give whole block */
                blk_set_alloc(cur, cur_sz, 1);
                need = cur_sz; /* actual size used */
            }
            return (void *)((char *)cur + sizeof(block_header));
        }
    }
    return NULL; /* out of memory */
}

void arena_free(void *p) {
    if (!p) return;
    block_header *h = (block_header *)((char *)p - sizeof(block_header));
    size_t sz = blk_size(h);
    blk_set_alloc(h, sz, 0);
    write_footer(h);
    free_insert(h);
    h = coalesce(h);
    (void)h; /* h is now the merged free block */
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    block_header *h = (block_header *)((char *)p - sizeof(block_header));
    size_t old_payload = blk_size(h) - sizeof(block_header);
    size_t new_payload = align_up(n);
    size_t need = new_payload + sizeof(block_header);
    need = align_up(need);

    if (need <= blk_size(h)) {
        /* shrink in place if enough space left for a free block */
        size_t excess = blk_size(h) - need;
        if (excess >= sizeof(block_header) + sizeof(size_t) + ALIGN) {
            blk_set_alloc(h, need, 1);
            block_header *rem = (block_header *)((char *)h + need);
            blk_set_alloc(rem, excess, 0);
            write_footer(rem);
            free_insert(rem);
        }
        return p;
    }

    /* try to extend into next free block */
    char *next_addr = (char *)h + blk_size(h);
    if (next_addr < arena_end) {
        block_header *next = (block_header *)next_addr;
        if (!blk_alloc(next)) {
            size_t combined = blk_size(h) + blk_size(next);
            if (combined >= need) {
                /* merge with next */
                free_remove(next);
                size_t excess = combined - need;
                blk_set_alloc(h, need, 1);
                if (excess >= sizeof(block_header) + sizeof(size_t) + ALIGN) {
                    block_header *rem = (block_header *)((char *)h + need);
                    blk_set_alloc(rem, excess, 0);
                    write_footer(rem);
                    free_insert(rem);
                }
                return p;
            }
        }
    }

    /* allocate new block */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    memcpy(newp, p, old_payload < n ? old_payload : n);
    arena_free(p);
    return newp;
}