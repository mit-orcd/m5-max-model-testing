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
    struct block_header *free_list;
    struct block_header *allocated_list;
    void *buf;
    size_t buf_size;
} state;

void arena_init(void *buf, size_t size) {
    if (size < MIN_BLOCK_SIZE) return;
    state.buf = buf;
    state.buf_size = size;
    state.free_list = NULL;
    state.allocated_list = NULL;

    struct block_header *header = (struct block_header *)buf;
    header->size = size - BLOCK_HEADER_SIZE;
    header->next = NULL;
    header->is_free = 1;
    state.free_list = header;
}

static void merge_free_blocks(struct block_header *block) {
    if (block->next && block->next->is_free) {
        block->size += BLOCK_HEADER_SIZE + block->next->size;
        block->next = block->next->next;
    }
    if (block != state.free_list) {
        struct block_header *prev = state.free_list;
        while (prev->next != block) {
            prev = prev->next;
        }
        if (prev->is_free) {
            prev->size += BLOCK_HEADER_SIZE + block->size;
            prev->next = block->next;
        }
    }
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t required = ALIGN_UP(n) + BLOCK_HEADER_SIZE;
    if (required > state.buf_size) return NULL;

    struct block_header *prev = NULL;
    struct block_header *curr = state.free_list;
    while (curr) {
        if (curr->size >= required) {
            if (curr->size >= required + MIN_BLOCK_SIZE) {
                struct block_header *new_block = (struct block_header *)((char *)curr + BLOCK_HEADER_SIZE + required);
                new_block->size = curr->size - required - BLOCK_HEADER_SIZE;
                new_block->next = curr->next;
                new_block->is_free = 1;
                curr->size = required;
                curr->next = new_block;
            }
            curr->is_free = 0;
            if (prev) {
                prev->next = curr->next;
                curr->next = state.allocated_list;
                state.allocated_list = curr;
            } else {
                state.free_list = curr->next;
                curr->next = state.allocated_list;
                state.allocated_list = curr;
            }
            return (char *)curr + BLOCK_HEADER_SIZE;
        }
        prev = curr;
        curr = curr->next;
    }
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    struct block_header *block = (struct block_header *)p - 1;
    block->is_free = 1;

    if (block == state.allocated_list) {
        state.allocated_list = state.allocated_list->next;
    } else {
        struct block_header *curr = state.allocated_list;
        while (curr && curr->next != block) {
            curr = curr->next;
        }
        if (curr) {
            curr->next = block->next;
        }
    }

    block->next = state.free_list;
    state.free_list = block;
    merge_free_blocks(block);
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    struct block_header *block = (struct block_header *)p - 1;
    size_t old_size = block->size - BLOCK_HEADER_SIZE;
    size_t new_size = ALIGN_UP(n);

    if (new_size <= old_size) {
        return p;
    }

    size_t required = new_size + BLOCK_HEADER_SIZE;
    if (block->next && block->next->is_free && block->size + BLOCK_HEADER_SIZE + block->next->size >= required) {
        block->size += BLOCK_HEADER_SIZE + block->next->size;
        block->next = block->next->next;
        return p;
    }

    void *new_p = arena_alloc(n);
    if (!new_p) return NULL;
    size_t copy_size = old_size < new_size ? old_size : new_size;
    memcpy(new_p, p, copy_size);
    arena_free(p);
    return new_p;
}