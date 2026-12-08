#include <stddef.h>
#include <stdint.h>
#include <string.h>

typedef struct {
    uint8_t  is_free;
    size_t   size;   /* payload size */
    struct {
        struct arena_hdr *next;
        struct arena_hdr *prev;
    } free_list;
} arena_hdr;

static void *arena_buf;
static size_t arena_size;
static arena_hdr *arena_free_list;
static size_t arena_used;

#define HDR_SIZE (sizeof(arena_hdr))
#define ALIGN_SIZE(n) (((n) + (_Alignof(max_align_t) - 1)) & ~((size_t)_Alignof(max_align_t) - 1))

static arena_hdr *arena_hdr_from_ptr(void *p) {
    return (arena_hdr *)((char *)p - HDR_SIZE);
}

static void *arena_payload(arena_hdr *h) {
    return (void *)((char *)h + HDR_SIZE);
}

static void arena_unlink(arena_hdr *h) {
    if (h->free_list.prev) h->free_list.prev->free_list.next = h->free_list.next;
    else arena_free_list = h->free_list.next;
    if (h->free_list.next) h->free_list.next->free_list.prev = h->free_list.prev;
    h->free_list.prev = NULL;
    h->free_list.next = NULL;
}

static void arena_insert(arena_hdr *h) {
    h->is_free = 1;
    h->free_list.prev = NULL;
    h->free_list.next = arena_free_list;
    if (arena_free_list) arena_free_list->free_list.prev = h;
    arena_free_list = h;
}

static void arena_merge_with_next(arena_hdr *h) {
    arena_hdr *next = (arena_hdr *)((char *)h + HDR_SIZE + h->size);
    if ((char *)next + HDR_SIZE <= (char *)arena_buf + arena_size && next->is_free) {
        h->size += HDR_SIZE + next->size;
        arena_unlink(next);
    }
}

static void arena_merge_with_prev(arena_hdr *h) {
    /* Walk backwards: we need to find the previous block.
       Since we don't store prev pointers in allocated blocks,
       we can only merge with prev if we know its location.
       Actually, for merging with prev, we need to find the previous block.
       The previous block ends at h. So its start is at h - HDR_SIZE - prev_size.
       But we don't know prev_size without scanning. 
       
       Alternative approach: maintain a linked list of all blocks? 
       That's too heavy. 
       
       Standard approach: when freeing, check if next block is free (easy, we know its address).
       For prev, we need to find it. One way: store prev pointer in every header? 
       That adds overhead. 
       
       Let's store prev pointer in every header (both free and allocated).
       This simplifies merging with prev.
    */
}

/* Let's redo with prev pointers in all headers */

typedef struct arena_hdr {
    uint8_t  is_free;
    size_t   size;
    struct arena_hdr *prev;
    struct arena_hdr *next;
    struct {
        struct arena_hdr *fl_prev;
        struct arena_hdr *fl_next;
    } free_list;
} arena_hdr;

static void arena_init(void *buf, size_t size) {
    arena_buf = buf;
    arena_size = size;
    arena_free_list = NULL;
    arena_used = 0;
    
    if (size < HDR_SIZE) return;
    
    size_t usable = size - HDR_SIZE;
    if (usable < 1) return;
    
    arena_hdr *h = (arena_hdr *)buf;
    h->is_free = 1;
    h->size = usable;
    h->prev = NULL;
    h->next = NULL;
    h->free_list.prev = NULL;
    h->free_list.next = NULL;
    arena_free_list = h;
}

static void arena_unlink(arena_hdr *h) {
    if (h->free_list.prev) h->free_list.prev->free_list.next = h->free_list.next;
    else arena_free_list = h->free_list.next;
    if (h->free_list.next) h->free_list.next->free_list.prev = h->free_list.prev;
    h->free_list.prev = NULL;
    h->free_list.next = NULL;
}

static void arena_insert(arena_hdr *h) {
    h->is_free = 1;
    h->free_list.prev = NULL;
    h->free_list.next = arena_free_list;
    if (arena_free_list) arena_free_list->free_list.prev = h;
    arena_free_list = h;
}

static void arena_merge_with_next(arena_hdr *h) {
    arena_hdr *next = h->next;
    if (next && next->is_free) {
        h->size += HDR_SIZE + next->size;
        next->prev = NULL;
        arena_unlink(next);
        h->next = next->next;
        if (h->next) h->next->prev = h;
    }
}

static void arena_merge_with_prev(arena_hdr *h) {
    arena_hdr *prev = h->prev;
    if (prev && prev->is_free) {
        prev->size += HDR_SIZE + h->size;
        prev->next = h->next;
        if (h->next) h->next->prev = prev;
        arena_unlink(h);
        h->prev = NULL;
    }
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    
    size_t aligned_n = ALIGN_SIZE(n);
    size_t total_needed = HDR_SIZE + aligned_n;
    
    if (total_needed > arena_size) return NULL;
    
    /* Find a free block that fits */
    arena_hdr *h = arena_free_list;
    while (h) {
        if (h->size >= aligned_n) {
            /* Split if there's leftover */
            if (h->size > aligned_n + HDR_SIZE) {
                size_t new_size = h->size - aligned_n - HDR_SIZE;
                arena_hdr *new_h = (arena_hdr *)((char *)h + HDR_SIZE + aligned_n);
                new_h->is_free = 1;
                new_h->size = new_size;
                new_h->prev = h;
                new_h->next = h->next;
                h->size = aligned_n;
                h->next = new_h;
                if (new_h->next) new_h->next->prev = new_h;
                arena_insert(new_h);
            }
            h->is_free = 0;
            arena_unlink(h);
            return arena_payload(h);
        }
        h = h->free_list.next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    if ((char *)p < (char *)arena_buf || (char *)p + HDR_SIZE > (char *)arena_buf + arena_size) return;
    
    arena_hdr *h = arena_hdr_from_ptr(p);
    if (!h->is_free) {
        h->is_free = 1;
        arena_insert(h);
        arena_merge_with_next(h);
        arena_merge_with_prev(h);
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    arena_hdr *h = arena_hdr_from_ptr(p);
    if ((char *)h < (char *)arena_buf || (char *)h + HDR_SIZE > (char *)arena_buf + arena_size) return NULL;
    
    size_t aligned_n = ALIGN_SIZE(n);
    
    /* Check if we can grow in place */
    if (h->size >= aligned_n) {
        /* Shrink: split if there's significant leftover */
        if (h->size > aligned_n + HDR_SIZE) {
            size_t new_size = h->size - aligned_n - HDR_SIZE;
            arena_hdr *new_h = (arena_hdr *)((char *)h + HDR_SIZE + aligned_n);
            new_h->is_free = 1;
            new_h->size = new_size;
            new_h->prev = h;
            new_h->next = h->next;
            h->size = aligned_n;
            h->next = new_h;
            if (new_h->next) new_h->next->prev = new_h;
            arena_insert(new_h);
        }
        return p;
    }
    
    /* Try to grow into next block */
    arena_hdr *next = h->next;
    if (next && next->is_free) {
        size_t available = h->size + HDR_SIZE + next->size;
        if (available >= aligned_n) {
            h->size = available;
            h->next = next->next;
            if (h->next) h->next->prev = h;
            next->prev = NULL;
            arena_unlink(next);
            
            /* Split if there's leftover */
            if (h->size > aligned_n + HDR_SIZE) {
                size_t new_size = h->size - aligned_n - HDR_SIZE;
                arena_hdr *new_h = (arena_hdr *)((char *)h + HDR_SIZE + aligned_n);
                new_h->is_free = 1;
                new_h->size = new_size;
                new_h->prev = h;
                new_h->next = h->next;
                h->size = aligned_n;
                h->next = new_h;
                if (new_h->next) new_h->next->prev = new_h;
                arena_insert(new_h);
            }
            return p;
        }
    }
    
    /* Need to move: alloc new, copy, free old */
    void *new_p = arena_alloc(n);
    if (!new_p) return NULL;
    size_t copy_size = h->size < n ? h->size : n;
    memcpy(new_p, p, copy_size);
    arena_free(p);
    return new_p;
}