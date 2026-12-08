#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ARENA_MAGIC  0xDEADCAFEu
#define ARENA_HDR    32
#define ARENA_FOOT   16
#define ARENA_ALIGN  _Alignof(max_align_t)

typedef struct aheader {
    size_t  size;
    int     free;
    struct aheader *next;
    struct aheader *prev;
} aheader;

static aheader *arena_head;
static char    *arena_end;

static void arena_split(aheader *blk, size_t need)
{
    size_t avail = blk->size - need;
    size_t fsz;
    aheader *nf;

    if (avail < ARENA_HDR + ARENA_FOOT + ARENA_ALIGN)
        return;

    fsz = avail - ARENA_HDR - ARENA_FOOT;
    fsz &= ~(size_t)(ARENA_ALIGN - 1);
    if (fsz < ARENA_HDR + ARENA_FOOT + ARENA_ALIGN)
        return;

    nf = (aheader *)(
        (char *)(blk + 1) + blk->size + ARENA_FOOT);

    nf->size = fsz;
    nf->free = 1;
    nf->next = blk->next;
    nf->prev = blk;

    if (blk->next)
        blk->next->prev = nf;
    blk->next = nf;

    blk->size = need;
}

static void arena_merge(aheader *blk)
{
    aheader *nxt;

    if (blk->next && blk->next->free) {
        nxt = blk->next;
        blk->size += ARENA_HDR + ARENA_FOOT + nxt->size;
        blk->next = nxt->next;
        if (nxt->next)
            nxt->next->prev = blk;
    }

    if (blk->prev && blk->prev->free) {
        blk->prev->size += ARENA_HDR + ARENA_FOOT + blk->size;
        blk->prev->next = blk->next;
        if (blk->next)
            blk->next->prev = blk->prev;
        arena_merge(blk->prev);
    }
}

void arena_init(void *buf, size_t size)
{
    char *p = (char *)buf;
    size_t aligned;

    if (!buf || size < ARENA_HDR + ARENA_FOOT + ARENA_ALIGN) {
        arena_head = NULL;
        arena_end  = NULL;
        return;
    }

    aligned = size & ~(size_t)(ARENA_ALIGN - 1);
    if (aligned < ARENA_HDR + ARENA_FOOT + ARENA_ALIGN) {
        arena_head = NULL;
        arena_end  = NULL;
        return;
    }

    arena_head = (aheader *)p;
    arena_head->size = aligned - ARENA_HDR - ARENA_FOOT;
    arena_head->free = 1;
    arena_head->next = NULL;
    arena_head->prev = NULL;

    arena_end = p + aligned;
}

void *arena_alloc(size_t n)
{
    aheader *blk;
    size_t   fsz;

    if (n == 0 || !arena_head)
        return NULL;

    fsz = (n + ARENA_ALIGN - 1) & ~(size_t)(ARENA_ALIGN - 1);

    for (blk = arena_head; blk; blk = blk->next) {
        if (blk->free && blk->size >= fsz) {
            arena_split(blk, fsz);
            blk->free = 0;
            return blk + 1;
        }
    }
    return NULL;
}

void arena_free(void *p)
{
    aheader *blk;

    if (!p)
        return;

    blk = ((aheader *)p) - 1;
    if (blk->free)
        return;

    blk->free = 1;
    arena_merge(blk);
}

void *arena_realloc(void *p, size_t n)
{
    aheader *blk;
    size_t   old, new, fsz, avail;
    void    *ptr;

    if (!p)
        return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    blk = ((aheader *)p) - 1;
    old = blk->size;

    new = (n + ARENA_ALIGN - 1) & ~(size_t)(ARENA_ALIGN - 1);

    if (new <= old)
        return p;

    /* Try to grow into the next block if it is free and big enough */
    if (blk->next && blk->next->free) {
        avail = blk->size + ARENA_HDR + ARENA_FOOT + blk->next->size;
        if (avail >= new) {
            if (avail == new) {
                /* Absorb the entire next block */
                blk->size = new;
                blk->next = blk->next->next;
                if (blk->next)
                    blk->next->prev = blk;
            } else {
                /* Absorb next block, then split off remainder */
                blk->size += ARENA_HDR + ARENA_FOOT + blk->next->size;
                blk->next = blk->next->next;
                if (blk->next)
                    blk->next->prev = blk;
                arena_split(blk, new);
            }
            return p;
        }
    }

    /* Allocate new block, copy, free old */
    ptr = arena_alloc(n);
    if (!ptr)
        return NULL;

    memcpy(ptr, p, old < n ? old : n);
    arena_free(p);
    return ptr;
}