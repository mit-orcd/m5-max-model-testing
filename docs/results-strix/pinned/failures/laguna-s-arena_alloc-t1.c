#include <stddef.h>
#include <stdint.h>
#include <stdalign.h>

#define ALIGNMENT _Alignof(max_align_t)
#define ALIGN_UP(x) (((x) + (ALIGNMENT - 1)) & ~(ALIGNMENT - 1))
#define MIN_BLOCK_SIZE (ALIGN_UP(sizeof(struct block_header)))

struct block_header {
    size_t size;
    struct block_header *next;
    struct block_header *prev;
};

static struct block_header *free_list_head = NULL;
static void *arena_buffer = NULL;
static size_t arena_size = 0;

void arena_init(void *buf, size_t size) {
    arena_buffer = buf;
    arena_size = size;
    free_list_head = NULL;

    if (size < MIN_BLOCK_SIZE) return;

    struct block_header *initial = (struct block_header *)buf;
    initial->size = size - MIN_BLOCK_SIZE;
    initial->next = NULL;
    initial->prev = NULL;
    free_list_head = initial;
}

static void remove_from_free_list(struct block_header *block) {
    if (block->prev) block->prev->next = block->next;
    else free_list_head = block->next;
    if (block->next) block->next->prev = block->prev;
}

static void add_to_free_list(struct block_header *block) {
    block->next = free_list_head;
    block->prev = NULL;
    if (free_list_head) free_list_head->prev = block;
    free_list_head = block;
}

static void merge_with_next(struct block_header *block) {
    struct block_header *next = (struct block_header *)((char *)block + MIN_BLOCK_SIZE + block->size);
    if ((char *)next < (char *)arena_buffer + arena_size && next->size != (size_t)-1) {
        remove_from_free_list(next);
        block->size += MIN_BLOCK_SIZE + next->size;
    }
}

static void merge_with_prev(struct block_header *block) {
    if ((char *)block > (char *)arena_buffer) {
        struct block_header *prev = (struct block_header *)((char *)block - MIN_BLOCK_SIZE);
        if (prev->size != (size_t)-1) {
            remove_from_free_list(prev);
            prev->size += MIN_BLOCK_SIZE + block->size;
            block = prev;
        }
    }
    add_to_free_list(block);
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    size_t aligned_size = ALIGN_UP(n);
    struct block_header *current = free_list_head;
    struct block_header *best = NULL;
    size_t best_size = (size_t)-1;

    while (current) {
        if (current->size >= aligned_size && current->size < best_size) {
            best = current;
            best_size = current->size;
        }
        current = current->next;
    }

    if (!best) return NULL;

    remove_from_free_list(best);

    if (best->size > aligned_size + MIN_BLOCK_SIZE) {
        struct block_header *new_block = (struct block_header *)((char *)best + MIN_BLOCK_SIZE + aligned_size);
        new_block->size = best->size - aligned_size - MIN_BLOCK_SIZE;
        new_block->next = NULL;
        new_block->prev = NULL;
        best->size = aligned_size;
        add_to_free_list(new_block);
    }

    return (char *)best + MIN_BLOCK_SIZE;
}

void arena_free(void *p) {
    if (!p) return;
    struct block_header *block = (struct block_header *)((char *)p - MIN_BLOCK_SIZE);
    block->next = NULL;
    block->prev = NULL;
    merge_with_next(block);
    merge_with_prev(block);
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    struct block_header *block = (struct block_header *)((char *)p - MIN_BLOCK_SIZE);
    size_t aligned_size = ALIGN_UP(n);

    if (block->size >= aligned_size) {
        if (block->size > aligned_size + MIN_BLOCK_SIZE) {
            struct block_header *new_block = (struct block_header *)((char *)block + MIN_BLOCK_SIZE + aligned_size);
            new_block->size = block->size - aligned_size - MIN_BLOCK_SIZE;
            new_block->next = NULL;
            new_block->prev = NULL;
            block->size = aligned_size;
            add_to_free_list(new_block);
        }
        return p;
    }

    struct block_header *next = (struct block_header *)((char *)block + MIN_BLOCK_SIZE + block->size);
    if ((char *)next < (char *)arena_buffer + arena_size && next->size != (size_t)-1) {
        size_t combined_size = block->size + MIN_BLOCK_SIZE + next->size;
        if (combined_size >= aligned_size) {
            remove_from_free_list(next);
            block->size = combined_size;
            if (combined_size > aligned_size + MIN_BLOCK_SIZE) {
                struct block_header *new_block = (struct block_header *)((char *)block + MIN_BLOCK_SIZE + aligned_size);
                new_block->size = combined_size - aligned_size - MIN_BLOCK_SIZE;
                new_block->next = NULL;
                new_block->prev = NULL;
                block->size = aligned_size;
                add_to_free_list(new_block);
            }
            return p;
        }
    }

    void *new_ptr = arena_alloc(n);
    if (!new_ptr) return NULL;

    size_t copy_size = block->size < aligned_size ? block->size : aligned_size;
    char *dst = (char *)new_ptr;
    char *src = (char *)p;
    for (size_t i = 0; i < copy_size; ++i) dst[i] = src[i];

    arena_free(p);
    return new_ptr;
}