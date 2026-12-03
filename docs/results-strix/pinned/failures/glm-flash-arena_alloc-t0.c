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
    return (void *)((char *)b + sizeof(block));
}

static inline block *block_next(block *b) {
    return (block *)((char *)b + block_size(b));
}

void arena_init(void *buf, size_t size) {
    arena *a = (arena *)buf;
    block *b = (block *)((char *)buf + sizeof(arena));
    size_t block_size = size - sizeof(arena);

    if (block_size < sizeof(block)) {
        a->head = NULL;
        a->tail = NULL;
        a->free_list = NULL;
        return;
    }

    b->size = block_size;
    block_set_used(b);
    a->head = b;
    a->tail = b;
    a->free_list = NULL;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    arena *a = (arena *)((char *)a->head - offsetof(arena, head));
    block *prev = NULL;
    block *curr = a->head;

    size_t aligned_n = align_up(n, _Alignof(max_align_t));
    size_t min_block_size = aligned_n + sizeof(block);

    while (curr != NULL) {
        if (block_is_free(curr) && block_size(curr) >= min_block_size) {
            size_t remaining = block_size(curr) - min_block_size;
            if (remaining >= sizeof(block)) {
                block *next = block_next(curr);
                block *new_block = (block *)((char *)curr + min_block_size);
                new_block->size = remaining;
                block_set_used(new_block);
                new_block->next = next;

                if (prev == NULL) {
                    a->head = new_block;
                } else {
                    prev->next = new_block;
                }

                if (next == a->tail) {
                    a->tail = new_block;
                }

                return ptr_from_block(new_block);
            } else {
                block_set_used(curr);
                if (prev == NULL) {
                    a->head = block_next(curr);
                } else {
                    prev->next = block_next(curr);
                }
                if (block_next(curr) == a->tail) {
                    a->tail = prev;
                }
                return ptr_from_block(curr);
            }
        }
        prev = curr;
        curr = curr->next;
    }

    return NULL;
}

void arena_free(void *p) {
    if (p == NULL) return;
    arena *a = (arena *)((char *)a->head - offsetof(arena, head));
    block *b = block_from_ptr(p);
    block_set_free(b);

    block *prev = NULL;
    block *curr = a->head;

    while (curr != NULL) {
        if (curr == b) {
            block *next = block_next(b);
            b->next = a->free_list;
            a->free_list = b;
            break;
        }
        prev = curr;
        curr = curr->next;
    }

    if (prev == NULL) {
        a->head = b;
    } else {
        prev->next = b;
    }

    if (next != a->tail) {
        block *next_free = a->free_list;
        while (next_free != NULL) {
            if (block_next(next_free) == next) {
                next_free->next = next->next;
                a->free_list = next_free;
                break;
            }
            next_free = next_free->next;
        }
    }
}

void *arena_realloc(void *p, size_t n) {
    if (p == NULL) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    arena *a = (arena *)((char *)a->head - offsetof(arena, head));
    block *b = block_from_ptr(p);
    block *next = block_next(b);

    size_t old_size = block_size(b);
    size_t aligned_n = align_up(n, _Alignof(max_align_t));
    size_t min_block_size = aligned_n + sizeof(block);

    if (block_is_free(next) && block_size(next) >= old_size + sizeof(block) && block_size(next) >= min_block_size) {
        size_t total_size = block_size(next) + old_size;
        size_t remaining = total_size - min_block_size;

        if (remaining >= sizeof(block)) {
            block *new_block = (block *)((char *)b + min_block_size);
            new_block->size = remaining;
            block_set_used(new_block);
            new_block->next = next->next;

            block_set_free(next);
            next->next = a->free_list;
            a->free_list = next;

            if (next == a->tail) {
                a->tail = new_block;
            }

            return ptr_from_block(new_block);
        } else {
            block_set_used(next);
            b->size = total_size;
            block_set_used(b);

            if (next == a->tail) {
                a->tail = b;
            }

            return ptr_from_block(b);
        }
    }

    void *new_p = arena_alloc(n);
    if (new_p != NULL) {
        size_t copy_size = old_size < n ? old_size : n;
        __builtin_memcpy(new_p, p, copy_size);
    }
    return new_p;
}