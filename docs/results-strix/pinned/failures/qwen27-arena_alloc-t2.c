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

static arena_block_t *find_block_for_ptr(void *p) {
    if (!g_arena || !p) return NULL;
    arena_block_t *b = g_arena->head;
    while (b) {
        if (!b->free && block_data(b) == p) {
            return b;
        }
        b = b->next;
    }
    return NULL;
}

static void split_block(arena_block_t *b, size_t payload_size) {
    size_t needed = payload_size + block_overhead();
    if (b->size <= needed + block_overhead()) {
        return;
    }

    arena_block_t *newb = (arena_block_t *)((char *)b + needed);
    newb->size = b->size - needed;
    newb->free = 1;
    newb->next = b->next;
    newb->prev = b;

    if (b->next) {
        b->next->prev = newb;
    } else {
        g_arena->tail = newb;
    }

    b->size = needed;
    b->next = newb;
}

static void merge_with_next(arena_block_t *b) {
    if (!b->next || !b->next->free) {
        return;
    }

    arena_block_t *n = b->next;
    b->size += n->size;
    b->next = n->next;
    if (n->next) {
        n->next->prev = b;
    } else {
        g_arena->tail = b;
    }
}

static void merge_with_prev(arena_block_t *b) {
    if (!b->prev || !b->prev->free) {
        return;
    }

    arena_block_t *p = b->prev;
    p->size += b->size;
    p->next = b->next;
    if (b->next) {
        b->next->prev = p;
    } else {
        g_arena->tail = p;
    }
}

void *arena_alloc(size_t n) {
    if (!g_arena || n == 0) {
        return NULL;
    }

    size_t aligned_n = align_up(n, alignof(max_align_t));
    size_t needed = aligned_n + block_overhead();

    arena_block_t *b = g_arena->head;
    while (b) {
        if (b->free && b->size >= needed) {
            split_block(b, aligned_n);
            b->free = 0;
            return block_data(b);
        }
        b = b->next;
    }

    return NULL;
}

void arena_free(void *p) {
    if (!p) {
        return;
    }

    arena_block_t *b = find_block_for_ptr(p);
    if (!b) {
        return;
    }

    b->free = 1;
    merge_with_next(b);
    merge_with_prev(b);
}

void *arena_realloc(void *p, size_t n) {
    if (!p) {
        return arena_alloc(n);
    }

    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    arena_block_t *b = find_block_for_ptr(p);
    if (!b) {
        return NULL;
    }

    size_t aligned_n = align_up(n, alignof(max_align_t));
    size_t needed = aligned_n + block_overhead();
    size_t old_payload = block_payload_size(b);

    if (needed <= b->size) {
        split_block(b, aligned_n);
        return block_data(b);
    }

    if (b->next && b->next->free) {
        size_t combined = b->size + b->next->size;
        if (combined >= needed) {
            arena_block_t *nxt = b->next;
            b->size = combined;
            b->next = nxt->next;
            if (nxt->next) {
                nxt->next->prev = b;
            } else {
                g_arena->tail = b;
            }
            split_block(b, aligned_n);
            return block_data(b);
        }
    }

    void *newp = arena_alloc(n);
    if (!newp) {
        return NULL;
    }

    size_t copy_size = old_payload < aligned_n ? old_payload : aligned_n;
    memcpy(newp, p, copy_size);
    arena_free(p);
    return newp;
}