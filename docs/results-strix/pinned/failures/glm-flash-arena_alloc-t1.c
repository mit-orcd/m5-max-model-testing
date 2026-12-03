#include <stddef.h>
#include <stdalign.h>

typedef struct block {
    size_t size;
    struct block *next;
} block;

typedef struct {
    block *head;
    block *tail;
    block *free_list;
} arena;

static inline void *align_up(void *p, size_t alignment) {
    return (void *)(((uintptr_t)p + (alignment - 1)) & ~(alignment - 1));
}

static inline size_t align_down(size_t size, size_t alignment) {
    return size & ~(alignment - 1);
}

static inline size_t block_size(block *b) {
    return b->size & ~(size_t)1;
}

static inline int block_is_free(block *b) {
    return b->size & 1;
}

static inline void block_set_free(block *b) {
    b->size |= 1;
}

static inline void block_set_used(block *b) {
    b->size &= ~(size_t)1;
}

static inline block *block_from_ptr(void *p) {
    return (block *)((char *)p - offsetof(block, size));
}

static inline void *ptr_from_block(block *b) {
    return (char *)b + offsetof(block, size);
}

static inline block *block_next(block *b) {
    return (block *)((char *)b + block_size(b));
}

static inline block *block_prev(block *b, block *end) {
    block *prev = (block *)((char *)b - block_size(b));
    if ((char *)prev < (char *)end) {
        return prev;
    }
    return NULL;
}

static inline void block_split(block *b, size_t size) {
    size_t remaining = block_size(b) - size;
    if (remaining > sizeof(block)) {
        block *next = block_next(b);
        next->size = remaining;
        block_set_free(next);
        b->size = size;
    }
}

static inline void block_merge(block *b) {
    block *next = block_next(b);
    if (next && block_is_free(next)) {
        b->size += block_size(next);
    }
    block *prev = block_prev(b, (block *)b);
    if (prev && block_is_free(prev)) {
        prev->size += block_size(b);
    }
}

void arena_init(void *buf, size_t size) {
    arena *a = (arena *)buf;
    block *b = (block *)((char *)buf + sizeof(arena));
    size_t block_size = size - sizeof(arena);
    
    if (block_size >= sizeof(block)) {
        b->size = block_size;
        block_set_free(b);
        a->head = b;
        a->tail = b;
        a->free_list = b;
    } else {
        a->head = NULL;
        a->tail = NULL;
        a->free_list = NULL;
    }
}

void *arena_alloc(size_t n) {
    if (n == 0) {
        return NULL;
    }
    
    arena *a = (arena *)((char *)arena_init - sizeof(arena));
    size_t aligned_n = align_up(n, _Alignof(max_align_t));
    
    block *prev = NULL;
    block *curr = a->free_list;
    
    while (curr) {
        if (block_size(curr) >= aligned_n) {
            block_split(curr, aligned_n);
            block_set_used(curr);
            
            if (curr == a->free_list) {
                a->free_list = block_next(curr);
            } else {
                prev->next = block_next(curr);
            }
            
            return ptr_from_block(curr);
        }
        prev = curr;
        curr = curr->next;
    }
    
    return NULL;
}

void arena_free(void *p) {
    if (p == NULL) {
        return;
    }
    
    arena *a = (arena *)((char *)arena_init - sizeof(arena));
    block *b = block_from_ptr(p);
    block_set_free(b);
    
    block_merge(b);
    
    if (b == a->head) {
        a->head = b;
    }
    
    if (b == a->tail) {
        a->tail = b;
    }
    
    b->next = a->free_list;
    a->free_list = b;
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) {
        return arena_alloc(n);
    }
    
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    arena *a = (arena *)((char *)arena_init - sizeof(arena));
    block *b = block_from_ptr(p);
    size_t old_size = block_size(b);
    size_t aligned_n = align_up(n, _Alignof(max_align_t));
    
    if (aligned_n <= old_size) {
        return p;
    }
    
    block *next = block_next(b);
    if (next && block_is_free(next)) {
        size_t combined_size = old_size + block_size(next);
        
        if (combined_size >= aligned_n) {
            block_set_used(next);
            b->size = aligned_n;
            block_merge(b);
            return p;
        }
    }
    
    void *new_p = arena_alloc(n);
    if (new_p) {
        size_t copy_size = old_size < n ? old_size : n;
        __builtin_memcpy(new_p, p, copy_size);
        arena_free(p);
    }
    
    return new_p;
}