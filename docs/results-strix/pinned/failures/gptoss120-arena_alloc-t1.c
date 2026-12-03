/* arena allocator – all bookkeeping lives inside the supplied buffer */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <stdalign.h>

typedef struct block_hdr {
    size_t size_and_flag;               /* low bit = 1 if allocated, 0 if free */
} block_hdr;

#define ALIGN          alignof(max_align_t)
#define ALIGN_UP(x)    (((x) + (ALIGN-1)) & ~(ALIGN-1))
#define HDR_SIZE       (sizeof(block_hdr))
#define FTR_SIZE       (sizeof(block_hdr))
#define MIN_BLOCK_SIZE (HDR_SIZE + FTR_SIZE + 2*sizeof(void*))   /* header+footer+next+prev */

static void   *arena_buf   = NULL;
static size_t  arena_sz    = 0;
static block_hdr *free_head = NULL;   /* singly‑linked free list (LIFO) */

/* -------------------------------------------------------------------------- */
static inline size_t hdr_size(const block_hdr *h) { return h->size_and_flag & ~(size_t)1; }
static inline int    hdr_alloc(const block_hdr *h){ return (int)(h->size_and_flag & (size_t)1); }
static inline void   hdr_set(block_hdr *h, size_t sz, int alloc)
{
    h->size_and_flag = sz | (size_t)alloc;
}
static inline block_hdr *footer_of(block_hdr *h)
{
    return (block_hdr *)((char *)h + hdr_size(h) - FTR_SIZE);
}
static inline block_hdr *next_hdr(block_hdr *h)
{
    return (block_hdr *)((char *)h + hdr_size(h));
}
static inline block_hdr *prev_footer(block_hdr *h)
{
    return (block_hdr *)((char *)h - FTR_SIZE);
}

/* free‑list handling (LIFO) */
static void free_insert(block_hdr *h)
{
    /* store next pointer in the payload area of the free block */
    *(block_hdr **)((char *)h + HDR_SIZE) = free_head;
    free_head = h;
}
static void free_remove(block_hdr *h)
{
    block_hdr **pp = &free_head;
    while (*pp && *pp != h) pp = (block_hdr **) ((char *)*pp + HDR_SIZE);
    if (*pp) *pp = *(block_hdr **) ((char *)h + HDR_SIZE);
}

/* -------------------------------------------------------------------------- */
void arena_init(void *buf, size_t size)
{
    arena_buf = buf;
    arena_sz  = size;

    /* create one big free block covering the whole buffer */
    block_hdr *h = (block_hdr *)buf;
    size_t total = ALIGN_UP(size);
    if (total < MIN_BLOCK_SIZE) {
        free_head = NULL;
        return;
    }
    hdr_set(h, total, 0);
    block_hdr *f = footer_of(h);
    hdr_set(f, total, 0);
    free_head = NULL;
    free_insert(h);
}

/* -------------------------------------------------------------------------- */
void *arena_alloc(size_t n)
{
    if (n == 0) return NULL;
    size_t need = ALIGN_UP(n);
    size_t block_need = need + HDR_SIZE + FTR_SIZE;
    if (block_need < MIN_BLOCK_SIZE) block_need = MIN_BLOCK_SIZE;

    block_hdr *prev = NULL;
    block_hdr *cur  = free_head;
    while (cur) {
        size_t cur_sz = hdr_size(cur);
        if (cur_sz >= block_need) break;
        prev = cur;
        cur = *(block_hdr **)((char *)cur + HDR_SIZE);
    }
    if (!cur) return NULL;               /* out of memory */

    /* possibly split */
    size_t cur_sz = hdr_size(cur);
    if (cur_sz >= block_need + MIN_BLOCK_SIZE) {
        /* allocated part at start */
        block_hdr *alloc = cur;
        size_t alloc_sz = block_need;
        hdr_set(alloc, alloc_sz, 1);
        block_hdr *alloc_ftr = footer_of(alloc);
        hdr_set(alloc_ftr, alloc_sz, 1);

        /* remaining free part */
        block_hdr *remain = (block_hdr *)((char *)alloc + alloc_sz);
        size_t remain_sz = cur_sz - alloc_sz;
        hdr_set(remain, remain_sz, 0);
        block_hdr *remain_ftr = footer_of(remain);
        hdr_set(remain_ftr, remain_sz, 0);

        /* replace cur in free list with remain */
        if (prev) {
            *(block_hdr **)((char *)prev + HDR_SIZE) = remain;
        } else {
            free_head = remain;
        }
        *(block_hdr **)((char *)remain + HDR_SIZE) = *(block_hdr **)((char *)cur + HDR_SIZE);
        return (void *)((char *)alloc + HDR_SIZE);
    } else {
        /* use whole block */
        free_remove(cur);
        hdr_set(cur, cur_sz, 1);
        block_hdr *ftr = footer_of(cur);
        hdr_set(ftr, cur_sz, 1);
        return (void *)((char *)cur + HDR_SIZE);
    }
}

/* -------------------------------------------------------------------------- */
static void coalesce(block_hdr *h)
{
    /* try merge with previous block */
    if ((char *)h > (char *)arena_buf) {
        block_hdr *prev_ftr = prev_footer(h);
        if (!hdr_alloc(prev_ftr)) {
            block_hdr *prev_hdr = (block_hdr *)((char *)h - hdr_size(prev_ftr));
            free_remove(prev_hdr);
            size_t new_sz = hdr_size(prev_hdr) + hdr_size(h);
            hdr_set(prev_hdr, new_sz, 0);
            block_hdr *new_ftr = footer_of(prev_hdr);
            hdr_set(new_ftr, new_sz, 0);
            h = prev_hdr;
        }
    }
    /* try merge with next block */
    block_hdr *next = next_hdr(h);
    if ((char *)next < (char *)arena_buf + arena_sz) {
        if (!hdr_alloc(next)) {
            free_remove(next);
            size_t new_sz = hdr_size(h) + hdr_size(next);
            hdr_set(h, new_sz, 0);
            block_hdr *new_ftr = footer_of(h);
            hdr_set(new_ftr, new_sz, 0);
        }
    }
    free_insert(h);
}

/* -------------------------------------------------------------------------- */
void arena_free(void *p)
{
    if (!p) return;
    block_hdr *h = (block_hdr *)((char *)p - HDR_SIZE);
    if (!hdr_alloc(h)) return;               /* already free – ignore */
    size_t sz = hdr_size(h);
    hdr_set(h, sz, 0);
    block_hdr *ftr = footer_of(h);
    hdr_set(ftr, sz, 0);
    coalesce(h);
}

/* -------------------------------------------------------------------------- */
void *arena_realloc(void *p, size_t n)
{
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    block_hdr *h = (block_hdr *)((char *)p - HDR_SIZE);
    size_t old_sz = hdr_size(h) - HDR_SIZE - FTR_SIZE;
    size_t need = ALIGN_UP(n);
    size_t new_block_need = need + HDR_SIZE + FTR_SIZE;
    if (new_block_need < MIN_BLOCK_SIZE) new_block_need = MIN_BLOCK_SIZE;

    if (new_block_need <= hdr_size(h)) {
        /* shrink in place, possibly split */
        size_t cur_sz = hdr_size(h);
        if (cur_sz >= new_block_need + MIN_BLOCK_SIZE) {
            size_t remain_sz = cur_sz - new_block_need;
            hdr_set(h, new_block_need, 1);
            block_hdr *new_ftr = footer_of(h);
            hdr_set(new_ftr, new_block_need, 1);

            block_hdr *remain = (block_hdr *)((char *)h + new_block_need);
            hdr_set(remain, remain_sz, 0);
            block_hdr *remain_ftr = footer_of(remain);
            hdr_set(remain_ftr, remain_sz, 0);
            coalesce(remain);
        }
        return p;
    }

    /* try to expand into next free block */
    block_hdr *next = next_hdr(h);
    if ((char *)next < (char *)arena_buf + arena_sz && !hdr_alloc(next)) {
        size_t combined = hdr_size(h) + hdr_size(next);
        if (combined >= new_block_need) {
            /* remove next from free list */
            free_remove(next);
            size_t excess = combined - new_block_need;
            if (excess >= MIN_BLOCK_SIZE) {
                /* split: keep needed part as allocated, remainder as free */
                hdr_set(h, new_block_need, 1);
                block_hdr *new_ftr = footer_of(h);
                hdr_set(new_ftr, new_block_need, 1);

                block_hdr *remain = (block_hdr *)((char *)h + new_block_need);
                hdr_set(remain, excess, 0);
                block_hdr *remain_ftr = footer_of(remain);
                hdr_set(remain_ftr, excess, 0);
                coalesce(remain);
            } else {
                /* use whole combined block */
                hdr_set(h, combined, 1);
                block_hdr *new_ftr = footer_of(h);
                hdr_set(new_ftr, combined, 1);
            }
            return p;
        }
    }

    /* allocate new block, copy, free old */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    memcpy(newp, p, old_sz < n ? old_sz : n);
    arena_free(p);
    return newp;
}