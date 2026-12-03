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
    size_t buf_size;
    struct block_header *free_list;
} state;

void arena_init(void *buf, size_t size) {
    if (size < MIN_BLOCK_SIZE) return;
    state.buf = buf;
    state.buf_size = size;
    state.free_list = (struct block_header *)buf;
    state.free_list->size = size - BLOCK_HEADER_SIZE;
    state.free_list->next = NULL;
    state.free_list->is_free = 1;
}

static void merge_blocks(struct block_header *block) {
    if (block->next && block->next->is_free) {
        block->size += BLOCK_HEADER_SIZE + block->next->size;
        block->next = block->next->next;
    }
    if (block != state.free_list && ((struct block_header *)((uintptr_t)block - BLOCK_HEADER_SIZE))->is_free) {
        struct block_header *prev = (struct block_header *)((uintptr_t)block - BLOCK_HEADER_SIZE);
        prev->size += BLOCK_HEADER_SIZE + block->size;
        prev->next = block->next;
        block = prev;
    }
    if (block == state.free_list && block->next && block->next->is_free) {
        merge_blocks(block);
    }
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    n = ALIGN_UP(n);
    struct block_header *prev = NULL;
    struct block_header *curr = state.free_list;

    while (curr) {
        if (curr->is_free && curr->size >= n) {
            if (curr->size >= n + MIN_BLOCK_SIZE) {
                struct block_header *new_block = (struct block_header *)((uintptr_t)curr + BLOCK_HEADER_SIZE + n);
                new_block->size = curr->size - n - BLOCK_HEADER_SIZE;
                new_block->next = curr->next;
                new_block->is_free = 1;
                curr->size = n;
                curr->next = new_block;
            }
            curr->is_free = 0;
            if (prev) prev->next = curr;
            else state.free_list = curr->next;
            return (void *)((uintptr_t)curr + BLOCK_HEADER_SIZE);
        }
        prev = curr;
        curr = curr->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    struct block_header *block = (struct block_header *)((uintptr_t)p - BLOCK_HEADER_SIZE);
    block->is_free = 1;
    merge_blocks(block);
    if (block < state.free_list) state.free_list = block;
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    n = ALIGN_UP(n);
    struct block_header *block = (struct block_header *)((uintptr_t)p - BLOCK_HEADER_SIZE);
    if (!block->is_free) {
        if (block->next && block->next->is_free && block->size + BLOCK_HEADER_SIZE + block->next->size >= n) {
            block->size += BLOCK_HEADER_SIZE + block->next->size;
            block->next = block->next->next;
            return p;
        }
        void *new_p = arena_alloc(n);
        if (new_p) {
            size_t copy_size = (n < block->size) ? n : block->size;
            memcpy(new_p, p, copy_size);
            arena_free(p);
            return new_p;
        }
        return NULL;
    }
    return arena_alloc(n);
}