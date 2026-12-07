/* Fixed‑buffer arena allocator – C11 */
#include <stddef.h>
#include <string.h>
#include <stdint.h>

#define ALIGN_MAX _Alignof(max_align_t)

/* Align a pointer up to the given alignment (power of two). */
static inline void *align_up(void *p, size_t align)
{
    return (void *)(((uintptr_t)(p) + align - 1) & ~(align - 1));
}

/* Block header – placed at the start of every block (free or allocated). */
typedef struct {
    size_t size;          /* total size of the block, header included */
    void   *next;         /* next free block (valid only when free) */
    char    allocated;   /* 0 = free, 1 = allocated */
} _Alignas(ALIGN_MAX) block_header;

/* Arena state – lives outside the buffer but never allocates memory. */
typedef struct {
    void   *base;          /* first usable address (already aligned) */
    size_t total;          /* usable size of the arena */
    block_header *free_head;
} arena_t;

static arena_t arena;

/* Initialise the arena with a raw buffer. */
void arena_init(void *buf, size_t size)
{
    if (!buf || size == 0) return;

    /* Align the start of the arena. */
    void *aligned = align_up(buf, ALIGN_MAX);
    size_t usable = size - ((char *)aligned - (char *)buf);
    if (usable < sizeof(block_header)) return;

    arena.base = aligned;
    arena.total = usable;

    arena.free_head = (block_header *)aligned;
    arena.free_head->size = usable;
    arena.free_head->allocated = 0;
    arena.free_head->next = NULL;
}

/* Allocate a block of at least n bytes, aligned for any type. */
void *arena_alloc(size_t n)
{
    if (n == 0) return NULL;

    size_t align = ALIGN_MAX;
    size_t payload = ((n + align - 1) / align) * align;
    size_t need = payload + sizeof(block_header);

    block_header *prev = NULL;
    block_header *cur  = arena.free_head;

    while (cur) {
        if (cur->size >= need) {
            /* Found a suitable block. */
            cur->allocated = 1;
            cur->next = NULL;               /* not a free block any more */

            /* Split if there is enough left over. */
            size_t left = cur->size - need;
            if (left >= sizeof(block_header) + align) {
                block_header *new = (block_header *)((char *)cur + need);
                new->size = left;
                new->allocated = 0;
                new->next = cur->next;
                cur->size = need;
                if (prev) prev->next = new;
                else      arena.free_head = new;
            } else {
                /* Remove cur from the free list. */
                if (prev) prev->next = cur->next;
                else      arena.free_head = cur->next;
            }
            return (void *)((char *)cur + sizeof(block_header));
        }
        prev = cur;
        cur  = cur->next;
    }
    return NULL;
}

/* Free a previously allocated block. */
void arena_free(void *p)
{
    if (!p) return;

    block_header *b = (block_header *)((char *)p - sizeof(block_header));
    b->allocated = 0;

    /* Insert b into the free list keeping the list sorted by address. */
    block_header *prev = NULL;
    block_header *cur  = arena.free_head;
    while (cur && (char *)cur < (char *)b) {
        prev = cur;
        cur  = cur->next;
    }
    b->next = cur;
    if (prev) prev->next = b;
    else      arena.free_head = b;

    /* Coalesce with previous block if adjacent. */
    if (prev && (char *)prev + prev->size == (char *)b) {
        prev->size += b->size;
        b = prev;                     /* new start of the merged block */
        if (prev) prev->next = cur; /* remove b from list */
    }

    /* Coalesce with next block if adjacent. */
    if (cur && (char *)b + b->size == (char *)cur) {
        b->size += cur->size;
        b->next = cur->next;        /* remove cur from list */
    }
}

/* Reallocate a block, possibly growing into an adjacent free block. */
void *arena_realloc(void *p, size_t n)
{
    if (!p) return arena_alloc(n);

    block_header *b = (block_header *)((char *)p - sizeof(block_header));
    if (b->allocated == 0) return NULL;   /* invalid pointer */

    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    size_t align = ALIGN_MAX;
    size_t payload = ((n + align - 1) / align) * align;
    size_t need = payload + sizeof(block_header);

    /* Try to grow into the immediate neighbour if it is free. */
    block_header *next = (block_header *)((char *)b + b->size);
    if (!next->allocated && next->size >= (need - b->size)) {
        size_t extra = need - b->size;
        if (extra <= next->size) {
            b->size += extra;
            if (next->size > extra) {
                block_header *new_next = (block_header *)((char *)b + b->size);
                new_next->size = next->size - extra;
                new_next->allocated = 0;
                new_next->next = next->next;
                b->next = new_next;
            } else {
                b->next = next->next;   /* consume whole neighbour */
            }
            return p;   /* data stays in place */
        }
    }

    /* Need a new block – allocate, copy, then free the old one. */
    void *newp = arena_alloc(n);
    if (!newp) {
        arena_free(p);
        return NULL;
    }

    size_t old_payload = b->size - sizeof(block_header);
    size_t copy_len = (old_payload < payload) ? old_payload : payload;
    memcpy(newp, p, copy_len);
    arena_free(p);
    return newp;
}