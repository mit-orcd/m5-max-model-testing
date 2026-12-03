#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ALIGNOF_MAX_ALIGN_T _Alignof(max_align_t)
#define ALIGN_UP(x, a) (((x) + (a) - 1) & ~((a) - 1))

typedef struct header {
    size_t size_and_flag;          /* LSB = 1 if free, rest = size */
} header;

static void *arena_base = NULL;
static size_t arena_total = 0;
static header *free_head = NULL;

/* Helper to get size and free flag */
static inline size_t get_size(header *h) { return h->size_and_flag & ~((size_t)1); }
static inline int is_free(header *h) { return h->size_and_flag & 1; }
static inline void set_size_and_flag(header *h, size_t sz, int free) {
    h->size_and_flag = sz | (free ? 1 : 0);
}

/* Footer is just a size_and_flag stored after payload */
static inline void *footer_of(header *h) {
    return (void *)((char *)h + get_size(h) - sizeof(size_t));
}
static inline void set_footer(header *h) {
    *(size_t *)footer_of(h) = h->size_and_flag;
}

/* Find next header after h */
static inline header *next_header(header *h) {
    return (header *)((char *)h + get_size(h));
}

/* Minimum block size that can hold a free block (header + next ptr + footer) */
static const size_t MIN_BLOCK_SIZE = ALIGN_UP(sizeof(header) + sizeof(void *) + sizeof(size_t), ALIGNOF_MAX_ALIGN_T);

/* Initialize the arena */
void arena_init(void *buf, size_t size) {
    arena_base = buf;
    arena_total = size;
    free_head = (header *)buf;
    set_size_and_flag(free_head, size, 1);
    set_footer(free_head);
    free_head->next = NULL; /* free list pointer stored in payload area */
}

/* Allocate a block */
void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t block_size = ALIGN_UP(sizeof(header) + n + sizeof(size_t), ALIGNOF_MAX_ALIGN_T);
    header *prev = NULL;
    header *cur = free_head;
    while (cur) {
        size_t cur_sz = get_size(cur);
        if (cur_sz >= block_size) {
            /* Remove cur from free list */
            if (prev) prev->next = cur->next;
            else free_head = cur->next;

            if (cur_sz - block_size >= MIN_BLOCK_SIZE) {
                /* Split */
                header *next = (header *)((char *)cur + block_size);
                size_t next_sz = cur_sz - block_size;
                set_size_and_flag(next, next_sz, 1);
                set_footer(next);
                next->next = cur->next; /* insert into free list */
                free_head = next;

                set_size_and_flag(cur, block_size, 0);
                set_footer(cur);
            } else {
                /* Allocate whole block */
                set_size_and_flag(cur, cur_sz, 0);
                set_footer(cur);
            }
            return (void *)((char *)cur + sizeof(header));
        }
        prev = cur;
        cur = cur->next;
    }
    return NULL; /* no suitable block */
}

/* Free a block */
void arena_free(void *p) {
    if (!p) return;
    header *h = (header *)((char *)p - sizeof(header));
    size_t sz = get_size(h);
    set_size_and_flag(h, sz, 1);
    set_footer(h);

    /* Merge with previous block if free */
    if ((char *)h > (char *)arena_base) {
        size_t *prev_footer = (size_t *)((char *)h - sizeof(size_t));
        size_t prev_sz = *prev_footer & ~((size_t)1);
        int prev_free = *prev_footer & 1;
        if (prev_free) {
            header *prev_hdr = (header *)((char *)h - prev_sz);
            sz += prev_sz;
            set_size_and_flag(prev_hdr, sz, 1);
            set_footer(prev_hdr);
            h = prev_hdr;
        }
    }

    /* Merge with next block if free */
    header *next = next_header(h);
    if ((char *)next < (char *)arena_base + arena_total) {
        size_t next_sz = get_size(next);
        int next_free = is_free(next);
        if (next_free) {
            sz += next_sz;
            set_size_and_flag(h, sz, 1);
            set_footer(h);
        }
    }

    /* Insert into free list (at head) */
    h->next = free_head;
    free_head = h;
}

/* Reallocate a block */
void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) { arena_free(p); return NULL; }

    header *h = (header *)((char *)p - sizeof(header));
    size_t old_sz = get_size(h);
    size_t old_payload = old_sz - sizeof(header) - sizeof(size_t);
    size_t new_block_size = ALIGN_UP(sizeof(header) + n + sizeof(size_t), ALIGNOF_MAX_ALIGN_T);

    if (new_block_size <= old_sz) {
        /* Shrink in place if possible */
        if (old_sz - new_block_size >= MIN_BLOCK_SIZE) {
            header *next = (header *)((char *)h + new_block_size);
            size_t next_sz = old_sz - new_block_size;
            set_size_and_flag(next, next_sz, 1);
            set_footer(next);
            next->next = free_head;
            free_head = next;

            set_size_and_flag(h, new_block_size, 0);
            set_footer(h);
        }
        return p;
    }

    /* Try to grow into next free block */
    header *next = next_header(h);
    if ((char *)next < (char *)arena_base + arena_total && is_free(next)) {
        size_t next_sz = get_size(next);
        if (old_sz + next_sz >= new_block_size) {
            /* Merge */
            size_t combined = old_sz + next_sz;
            /* Remove next from free list */
            header *prev = NULL;
            header *cur = free_head;
            while (cur && cur != next) { prev = cur; cur = cur->next; }
            if (prev) prev->next = cur->next;
            else free_head = cur->next;

            if (combined - new_block_size >= MIN_BLOCK_SIZE) {
                header *new_free = (header *)((char *)h + new_block_size);
                size_t free_sz = combined - new_block_size;
                set_size_and_flag(new_free, free_sz, 1);
                set_footer(new_free);
                new_free->next = free_head;
                free_head = new_free;
            }
            set_size_and_flag(h, new_block_size, 0);
            set_footer(h);
            return p;
        }
    }

    /* Allocate new block */
    void *newp = arena_alloc(n);
    if (!newp) return NULL;
    memcpy(newp, p, old_payload < n ? old_payload : n);
    arena_free(p);
    return newp;
}