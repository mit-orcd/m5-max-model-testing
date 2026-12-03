#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>

#define ALIGNMENT sizeof(max_align_t)
#define ALIGN_UP(n) (((n) + ALIGNMENT - 1) & ~(ALIGNMENT - 1))
#define BLOCK_HEADER_SIZE (sizeof(struct block_header))
#define MIN_BLOCK_SIZE (BLOCK_HEADER_SIZE + ALIGNMENT)

struct block_header {
    size_t size;
    struct block_header *next;
    unsigned is_free : 1;
};

static struct {
    void *buf;
    size_t size;
    struct block_header *free_list;
} state;

void arena_init(void *buf, size_t size) {
    if (size < MIN_BLOCK_SIZE) return;
    state.buf = buf;
    state.size = size;
    state.free_list = (struct block_header *)buf;
    state.free_list->size = size - BLOCK_HEADER_SIZE;
    state.free_list->next = NULL;
    state.free_list->is_free = 1;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    const size_t req_size = ALIGN_UP(n) + BLOCK_HEADER_SIZE;
    struct block_header *prev = NULL;
    struct block_header *curr = state.free_list;

    while (curr) {
        if (curr->is_free && curr->size >= req_size) {
            if (curr->size >= req_size + MIN_BLOCK_SIZE) {
                struct block_header *new_block = (struct block_header *)((char *)curr + BLOCK_HEADER_SIZE + ALIGN_UP(req_size));
                new_block->size = curr->size - ALIGN_UP(req_size) - BLOCK_HEADER_SIZE;
                new_block->next = curr->next;
                new_block->is_free = 1;
                curr->size = ALIGN_UP(req_size);
                curr->next = new_block;
            }
            curr->is_free = 0;
            if (prev) prev->next = curr;
            else state.free_list = curr;
            return (char *)curr + BLOCK_HEADER_SIZE;
        }
        prev = curr;
        curr = curr->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    struct block_header *block = (struct block_header *)((char *)p - BLOCK_HEADER_SIZE);
    block->is_free = 1;

    struct block_header *curr = state.free_list;
    struct block_header *prev = NULL;
    while (curr && curr < block) {
        prev = curr;
        curr = curr->next;
    }

    if (prev && prev->is_free && (char *)prev + BLOCK_HEADER_SIZE + prev->size == (char *)block) {
        prev->size += BLOCK_HEADER_SIZE + block->size;
        prev->next = block->next;
        block = prev;
    }

    if (block->next && block->next->is_free && (char *)block + BLOCK_HEADER_SIZE + block->size == (char *)block->next) {
        block->size += BLOCK_HEADER_SIZE + block->next->size;
        block->next = block->next->next;
    }

    if (!prev) {
        state.free_list = block;
    } else {
        prev->next = block;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    struct block_header *block = (struct block_header *)((char *)p - BLOCK_HEADER_SIZE);
    const size_t old_size = block->size;
    const size_t req_size = ALIGN_UP(n) + BLOCK_HEADER_SIZE;

    if (req_size <= old_size) {
        return p;
    }

    if (block->next && block->next->is_free) {
        const size_t combined_size = old_size + BLOCK_HEADER_SIZE + block->next->size;
        if (combined_size >= req_size) {
            block->size = combined_size;
            block->next = block->next->next;
            return p;
        }
    }

    void *new_p = arena_alloc(n);
    if (!new_p) return NULL;
    const size_t copy_size = (old_size < n) ? old_size : n;
    memcpy(new_p, p, copy_size);
    arena_free(p);
    return new_p;
}