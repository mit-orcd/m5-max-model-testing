/* Fixed‑buffer arena allocator – C11 */
#include <stddef.h>
#include <string.h>
#include <stdalign.h>

static struct arena *g_arena = NULL;

/* alignment required for any object */
#define ALIGN (alignof(max_align_t))

/* block header – size is always kept a multiple of ALIGN */
struct block {
    size_t size;               /* total size of the block, incl. header */
    struct block *next;        /* next free block (sorted by address) */
};

/* arena header – stored at the very beginning of the buffer */
struct arena {
    size_t total;               /* total size of the arena buffer */
    struct block *free;         /* head of the free‑list */
};

/* round up to the next multiple of ALIGN */
static inline size_t align_up(size_t x) {
    return (x + ALIGN - 1) & ~(ALIGN - 1);
}

/* insert a free block into the sorted free‑list and merge with neighbours */
static void free_block(struct block *b) {
    struct block *prev = NULL;
    for (struct block *cur = g_arena->free; cur; cur = cur->next) {
        if ((char *)cur > (char *)b) break;
        prev = cur;
    }

    b->next = (prev ? prev->next : g_arena->free);
    if (prev) prev->next = b;

    /* merge with previous */
    if (prev) {
        if ((char *)prev + prev->size == (char *)b) {
            prev->size += b->size;
            b = prev;                     /* merged block */
        }
    }

    /* merge with next */
    struct block *next = b->next;
    if (next && (char *)b + b->size == (char *)next) {
        b->size += next->size;
        b->next = next->next;
    }
}

/* arena_init – initialise the arena inside the supplied buffer */
void arena_init(void *buf, size_t size) {
    g_arena = (struct arena *)buf;
    g_arena->total = size;
    g_arena->free = NULL;

    /* start of the first free block, aligned */
    char *start = (char *)buf + sizeof(struct arena);
    size_t offset = (size_t)align_up((size_t)start - (size_t)buf);
    start = (char *)buf + offset;

    size_t usable = size - (size_t)start + (size_t)buf;
    if (usable > sizeof(struct block)) {
        usable = align_up(usable);
        if (usable > sizeof(struct block)) {
            struct block *first = (struct block *)start;
            first->size = usable;
            first->next = NULL;
            g_arena->free = first;
        }
    }
}

/* arena_alloc – allocate n bytes, aligned */
void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t need = align_up(n + sizeof(struct block));
    struct block *prev = NULL;
    struct block *cur = g_arena->free;

    while (cur) {
        if (cur->size >= need) break;
        prev = cur;
        cur = cur->next;
    }

    if (!cur) return NULL;                     /* no suitable block */

    void *ptr = (char *)cur + sizeof(struct block);

    if (cur->size > need) {                    /* split */
        struct block *rest = (struct block *)((char *)cur + need);
        rest->size = cur->size - need;
        rest->next = cur->next;
        if (prev) prev->next = rest;
        else g_arena->free = rest;
        cur->size = need;
    } else {                                   /* exact fit */
        if (prev) prev->next = cur->next;
        else g_arena->free = cur->next;
    }
    return ptr;
}

/* arena_free – release a previously allocated block */
void arena_free(void *p) {
    if (!p) return;
    struct block *b = (struct block *)((char *)p - sizeof(struct block));
    free_block(b);
}

/* arena_realloc – resize an existing allocation */
void *arena_realloc(void *p, size_t n) {
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    if (!p) return arena_alloc(n);

    struct block *b = (struct block *)((char *)p - sizeof(struct block));
    size_t old_payload = b->size - sizeof(struct block);
    size_t need = align_up(n + sizeof(struct block));

    /* shrink or keep same size */
    if (b->size >= need) {
        if (b->size > need) {
            struct block *rest = (struct block *)((char *)b + need);
            rest->size = b->size - need;
            rest->next = g_arena->free;
            free_block(rest);
            b->size = need;
        }
        return p;
    }

    /* try to grow into the immediate free neighbour */
    char *next_addr = (char *)b + b->size;
    if ((char *)g_arena + g_arena->total > next_addr) {
        struct block *nb = (struct block *)next_addr;
        struct block *prev = NULL;
        for (struct block *cur = g_arena->free; cur; cur = cur->next) {
            if (cur == nb) {
                if (nb->size >= need - b->size) {
                    /* we can take the whole neighbour */
                    b->size += nb->size;
                    if (prev) prev->next = nb->next;
                    else g_arena->free = nb->next;
                    if (nb->size > need - b->size) {
                        /* split the neighbour if it is larger than needed */
                        struct block *rem = (struct block *)((char *)b + need);
                        rem->size = nb->size - (need - b->size);
                        rem->next = g_arena->free;
                        free_block(rem);
                        b->size = need;
                    } else {
                        b->size = need;
                    }
                    return p;
                }
            }
            prev = cur;
        }
    }

    /* otherwise allocate a new block, copy, and free the old one */
    void *newptr = arena_alloc(n);
    if (!newptr) return NULL;
    size_t copy_len = (n < old_payload) ? n : old_payload;
    memcpy(newptr, p, copy_len);
    arena_free(p);
    return newptr;
}