/* Fixed‑buffer arena allocator – C11 */
#include <stddef.h>
#include <string.h>
#include <stdint.h>
#include <stdalign.h>

#define ALIGN (alignof(max_align_t))

/* Header size rounded up to ALIGN so that payload is always aligned */
static const size_t BLOCK_HEADER_SIZE =
    ((sizeof(void * ) + sizeof(size_t) + ALIGN - 1) / ALIGN) * ALIGN;

/* Block header – stored inside the arena buffer */
typedef struct {
    size_t  size;   /* payload size */
    void *  next;   /* next free block (sorted by address) */
} block;

/* Global arena state – lives in the static storage of the functions */
static struct {
    void *base;   /* start of usable arena */
    void *limit;  /* end of arena */
    block *free;  /* head of sorted free list */
} arena = { NULL, NULL, NULL };

/* Align a pointer up to ALIGN */
static void *align_up(void *p)
{
    size_t a = (size_t)ALIGN;
    size_t r = ((size_t)p) % a;
    return (r == 0) ? p : (void *)(((size_t)p) + (a - r));
}

/* Initialise the arena with a raw buffer */
void arena_init(void *buf, size_t size)
{
    arena.base  = align_up(buf);
    arena.limit = (void *)((char *)buf + size);
    if ((char *)arena.limit <= arena.base) {
        arena.free = NULL;
        return;
    }
    /* Whole arena is a single free block */
    block *b = (block *)arena.base;
    b->size  = (size_t)(arena.limit - arena.base) - BLOCK_HEADER_SIZE;
    b->next  = NULL;
    arena.free = b;
}

/* Allocate n bytes, aligned for any type */
void *arena_alloc(size_t n)
{
    if (n == 0) return NULL;
    block *prev = NULL;
    for (block *cur = arena.free; cur != NULL; cur = cur->next) {
        if (cur->size >= n) {
            /* Remove cur from free list */
            if (prev) prev->next = cur->next;
            else      arena.free = cur->next;

            /* Split if possible */
            size_t remain = cur->size - n;
            if (remain >= (size_t)BLOCK_HEADER_SIZE + 1) {
                block *newb = (block *)((char *)cur + BLOCK_HEADER_SIZE + n);
                newb->size = remain - BLOCK_HEADER_SIZE;
                newb->next = cur->next;
                cur->next = newb;
                cur->size = n;
            } else {
                cur->size = n;               /* whole block stays allocated */
            }
            return (void *)((char *)cur + BLOCK_HEADER_SIZE);
        }
        prev = cur;
    }
    return NULL;   /* insufficient space */
}

/* Helper: locate a free block at a given address (or NULL) */
static block *free_at(void *addr)
{
    for (block *cur = arena.free; cur != NULL; cur = cur->next)
        if ((void *)cur == addr) return cur;
    return NULL;
}

/* Free a previously allocated block */
void arena_free(void *p)
{
    if (!p) return;
    block *b = (block *)((char *)p - BLOCK_HEADER_SIZE);
    size_t bsize = b->size;

    /* Insert b into sorted free list */
    block *prev = NULL;
    for (block *cur = arena.free; cur != NULL && cur < b; cur = cur->next)
        prev = cur;

    b->next = (prev ? prev->next : arena.free);
    if (prev) prev->next = b;

    /* Merge with previous neighbour if possible */
    if (prev) {
        void *prev_addr = (void *)prev;
        void *prev_end = (char *)prev + BLOCK_HEADER_SIZE + prev->size;
        if (prev_end == b) {
            prev->size += BLOCK_HEADER_SIZE + bsize;
            b = prev;                     /* new merged block */
            b->next = (prev ? prev->next : arena.free);
            if (prev) prev->next = b;   /* adjust link */
        }
    }

    /* Merge with next neighbour if possible */
    block *next = b->next;
    if (next) {
        void *next_addr = (void *)next;
        void *b_end = (char *)b + BLOCK_HEADER_SIZE + b->size;
        if (b_end == next_addr) {
            b->size += BLOCK_HEADER_SIZE + next->size;
            block *next_next = next->next;
            b->next = next_next;
        }
    }
}

/* Reallocate a block, possibly growing into a free neighbour */
void *arena_realloc(void *p, size_t n)
{
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    if (!p) return arena_alloc(n);

    block *b = (block *)((char *)p - BLOCK_HEADER_SIZE);
    size_t cursize = b->size;

    if (n <= cursize) {
        /* Shrink is optional – keep original size for simplicity */
        return p;
    }

    /* Check for a free neighbour directly after the block */
    void *next_addr = (char *)b + BLOCK_HEADER_SIZE + cursize;
    block *nextb = free_at(next_addr);
    if (nextb && nextb->size >= (size_t)(n - cursize)) {
        /* Grow into neighbour */
        size_t grow = n - cursize;
        b->size += grow;
        /* Remove or split the neighbour block */
        block *prev = NULL;
        for (block *cur = arena.free; cur != NULL; cur = cur->next) {
            if (cur == nextb) {
                if (prev) prev->next = nextb->next;
                else      arena.free = nextb->next;
                break;
            }
            prev = cur;
        }
        if (nextb->size > grow + (size_t)BLOCK_HEADER_SIZE) {
            block *newb = (block *)((char *)nextb + BLOCK_HEADER_SIZE + grow);
            newb->size = nextb->size - BLOCK_HEADER_SIZE - grow;
            newb->next = nextb->next;
            nextb->next = newb;
        }
        return p;
    }

    /* Fallback: allocate a fresh block and copy */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    size_t copied = (n < cursize) ? n : cursize;
    memcpy(newp, p, copied);
    arena_free(p);
    return newp;
}