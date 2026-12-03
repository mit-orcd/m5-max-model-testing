#include <stdalign.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define ARENA_MAGIC 0xA5E5A5E5u

typedef struct arena_block {
    size_t size;
    int free;
    struct arena_block *next;
    struct arena_block *prev;
} arena_block_t;

typedef struct arena_state {
    uint32_t magic;
    size_t total_size;
    arena_block_t *head;
    arena_block_t *tail;
} arena_state_t;

static arena_state_t *g_arena = NULL;

static size_t align_up(size_t n, size_t align) {
    return (n + align - 1) & ~(align - 1);
}

static size_t block_overhead(void) {
    return align_up(sizeof(arena_block_t), alignof(max_align_t));
}

static arena_block_t *block_from_ptr(void *p) {
    return (arena_block_t *)p;
}

static void *block_data(arena_block_t *b) {
    return (char *)b + block_overhead();
}

static size_t block_payload_size(arena_block_t *b) {
    return b->size - block_overhead();
}

static void arena_init(void *buf, size_t size) {
    if (!buf || size < sizeof(arena_state_t) + block_overhead()) {
        g_arena = NULL;
        return;
    }

    arena_state_t *state = (arena_state_t *)buf;
    state->magic = ARENA_MAGIC;
    state->total_size = size;

    char *block_start = (char *)buf + sizeof(arena_state_t);
    size_t block_space = size - sizeof(arena_state_t);

    arena_block_t *b = (arena_block_t *)block_start;
    b->size = block_space;
    b->free = 1;
    b->next = NULL;
    b->prev = NULL;

    state->head = b;
    state->tail = b;
    g_arena = state;
}

static int arena_valid(void) {
    return g_arena && g_arena->magic == ARENA_MAGIC;
}

static void arena_insert_after(arena_block_t *prev, arena_block_t *new_block) {
    new_block->prev = prev;
    new_block->next = prev->next;
    if (prev->next) {
        prev->next->prev = new_block;
    }
    prev->next = new_block;
    if (!new_block->next) {
        g_arena->tail = new_block;
    }
}

static void arena_remove(arena_block_t *b) {
    if (b->prev) {
        b->prev->next = b->next;
    } else {
        g_arena->head = b->next;
    }
    if (b->next) {
        b->next->prev = b->prev;
    } else {
        g_arena->tail = b->prev;
    }
    b->prev = NULL;
    b->next = NULL;
}

static void arena_merge(arena_block_t *b, arena_block_t *next) {
    b->size += next->size;
    if (next->next) {
        next->next->prev = b;
    } else {
        g_arena->tail = b;
    }
    b->next = next->next;
}

static arena_block_t *arena_find_free(size_t needed) {
    arena_block_t *b = g_arena->head;
    while (b) {
        if (b->free && b->size >= needed) {
            return b;
        }
        b = b->next;
    }
    return NULL;
}

static void *arena_alloc(size_t n) {
    if (!arena_valid()) return NULL;
    if (n == 0) return NULL;

    size_t aligned_n = align_up(n, alignof(max_align_t));
    size_t needed = aligned_n + block_overhead();

    arena_block_t *b = arena_find_free(needed);
    if (!b) return NULL;

    void *data;
    if (b->size > needed) {
        size_t split_size = needed;
        size_t remainder = b->size - needed;
        if (remainder < block_overhead()) {
            split_size = b->size;
            remainder = 0;
        }

        if (remainder >= block_overhead()) {
            arena_block_t *new_block = (arena_block_t *)((char *)b + split_size);
            new_block->size = remainder;
            new_block->free = 1;
            new_block->prev = b;
            new_block->next = b->next;
            if (b->next) {
                b->next->prev = new_block;
            } else {
                g_arena->tail = new_block;
            }
            b->next = new_block;
            b->size = split_size;
        }
    }

    b->free = 0;
    data = block_data(b);
    return data;
}

static void arena_free(void *p) {
    if (!p) return;
    if (!arena_valid()) return;

    arena_block_t *b = block_from_ptr(p);
    if (!b->free) {
        b->free = 1;

        if (b->next && b->next->free) {
            arena_merge(b, b->next);
        }
        if (b->prev && b->prev->free) {
            arena_merge(b->prev, b);
        }
    }
}

static void *arena_realloc(void *p, size_t n) {
    if (!p) {
        return arena_alloc(n);
    }
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    if (!arena_valid()) return NULL;

    arena_block_t *b = block_from_ptr(p);
    size_t old_payload = block_payload_size(b);
    size_t aligned_n = align_up(n, alignof(max_align_t));
    size_t needed = aligned_n + block_overhead();

    if (b->size >= needed) {
        if (b->size > needed) {
            size_t split_size = needed;
            size_t remainder = b->size - needed;
            if (remainder < block_overhead()) {
                split_size = b->size;
                remainder = 0;
            }
            if (remainder >= block_overhead()) {
                arena_block_t *new_block = (arena_block_t *)((char *)b + split_size);
                new_block->size = remainder;
                new_block->free = 1;
                new_block->prev = b;
                new_block->next = b->next;
                if (b->next) {
                    b->next->prev = new_block;
                } else {
                    g_arena->tail = new_block;
                }
                b->next = new_block;
                b->size = split_size;
            }
        }
        return p;
    }

    if (b->next && b->next->free) {
        size_t combined = b->size + b->next->size;
        if (combined >= needed) {
            arena_merge(b, b->next);
            if (b->size > needed) {
                size_t split_size = needed;
                size_t remainder = b->size - needed;
                if (remainder < block_overhead()) {
                    split_size = b->size;
                    remainder = 0;
                }
                if (remainder >= block_overhead()) {
                    arena_block_t *new_block = (arena_block_t *)((char *)b + split_size);
                    new_block->size = remainder;
                    new_block->free = 1;
                    new_block->prev = b;
                    new_block->next = b->next;
                    if (b->next) {
                        b->next->prev = new_block;
                    } else {
                        g_arena->tail = new_block;
                    }
                    b->next = new_block;
                    b->size = split_size;
                }
            }
            return p;
        }
    }

    void *new_p = arena_alloc(n);
    if (!new_p) return NULL;

    size_t copy_size = old_payload < n ? old_payload : n;
    memcpy(new_p, p, copy_size);
    arena_free(p);
    return new_p;
}