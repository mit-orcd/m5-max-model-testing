#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* Internal header for each block (allocated or free) */
typedef struct block_header {
    size_t size;          /* Size of the block including this header */
    int is_free;          /* 1 if free, 0 if allocated */
    struct block_header *next; /* Next block in the list (for traversal) */
} block_header_t;

/* Global state stored inside the buffer */
static block_header_t *arena_head = NULL;
static size_t arena_total_size = 0;
static size_t arena_alignment = _Alignof(max_align_t);

/* Helper: align a pointer up to the given alignment */
static void *align_up(void *ptr, size_t alignment) {
    uintptr_t addr = (uintptr_t)ptr;
    uintptr_t aligned = (addr + alignment - 1) & ~(alignment - 1);
    return (void *)aligned;
}

/* Helper: align a size up to the given alignment */
static size_t align_size(size_t size, size_t alignment) {
    return (size + alignment - 1) & ~(alignment - 1);
}

/* Helper: get the header from a user pointer */
static block_header_t *header_from_ptr(void *ptr) {
    return (block_header_t *)((char *)ptr - sizeof(block_header_t));
}

/* Helper: get the user pointer from a header */
static void *ptr_from_header(block_header_t *hdr) {
    return (void *)((char *)hdr + sizeof(block_header_t));
}

/* Helper: find the block containing ptr, or NULL if not found */
static block_header_t *find_block(void *ptr) {
    if (!ptr || !arena_head) return NULL;
    block_header_t *cur = arena_head;
    while (cur) {
        void *start = ptr_from_header(cur);
        void *end = (void *)((char *)cur + cur->size);
        if (ptr >= start && ptr < end) {
            return cur;
        }
        cur = cur->next;
    }
    return NULL;
}

/* Helper: merge adjacent free blocks starting from hdr */
static void merge_free_blocks(block_header_t *hdr) {
    if (!hdr || !hdr->is_free) return;

    /* Merge with next block if it's free */
    while (hdr->next && hdr->next->is_free) {
        block_header_t *next = hdr->next;
        hdr->size += next->size;
        hdr->next = next->next;
    }

    /* Merge with previous block if it's free */
    block_header_t *prev = NULL;
    block_header_t *cur = arena_head;
    while (cur && cur != hdr) {
        prev = cur;
        cur = cur->next;
    }
    if (prev && prev->is_free) {
        prev->size += hdr->size;
        prev->next = hdr->next;
    }
}

/* Helper: find a free block of at least the required size */
static block_header_t *find_free_block(size_t required_size) {
    block_header_t *cur = arena_head;
    while (cur) {
        if (cur->is_free && cur->size >= required_size) {
            return cur;
        }
        cur = cur->next;
    }
    return NULL;
}

/* Helper: split a block if it's large enough */
static void split_block(block_header_t *hdr, size_t alloc_size) {
    if (hdr->size >= alloc_size + sizeof(block_header_t) + arena_alignment) {
        block_header_t *new_block = (block_header_t *)((char *)hdr + alloc_size);
        new_block->size = hdr->size - alloc_size;
        new_block->is_free = 1;
        new_block->next = hdr->next;
        hdr->size = alloc_size;
        hdr->next = new_block;
    }
}

void arena_init(void *buf, size_t size) {
    if (!buf || size < sizeof(block_header_t)) {
        arena_head = NULL;
        arena_total_size = 0;
        return;
    }

    /* Align the buffer start */
    void *aligned_buf = align_up(buf, arena_alignment);
    size_t offset = (size_t)((char *)aligned_buf - (char *)buf);
    if (offset >= size) {
        arena_head = NULL;
        arena_total_size = 0;
        return;
    }
    size_t usable_size = size - offset;

    if (usable_size < sizeof(block_header_t)) {
        arena_head = NULL;
        arena_total_size = 0;
        return;
    }

    /* Initialize the first block as free */
    block_header_t *first = (block_header_t *)aligned_buf;
    first->size = usable_size;
    first->is_free = 1;
    first->next = NULL;

    arena_head = first;
    arena_total_size = usable_size;
}

void *arena_alloc(size_t n) {
    if (n == 0 || !arena_head) {
        return NULL;
    }

    /* Align the requested size to include header and ensure alignment */
    size_t header_size = sizeof(block_header_t);
    size_t total_size = header_size + n;
    total_size = align_size(total_size, arena_alignment);

    /* Find a suitable free block */
    block_header_t *block = find_free_block(total_size);
    if (!block) {
        return NULL;
    }

    /* Split if necessary */
    split_block(block, total_size);

    /* Mark as allocated */
    block->is_free = 0;

    return ptr_from_header(block);
}

void arena_free(void *p) {
    if (!p) return;

    block_header_t *hdr = find_block(p);
    if (!hdr || !hdr->is_free) {
        return;
    }

    hdr->is_free = 1;
    merge_free_blocks(hdr);
}

void *arena_realloc(void *p, size_t n) {
    if (!p) {
        return arena_alloc(n);
    }
    if (n == 0) {
        arena_free(p);
        return NULL;
    }

    block_header_t *hdr = find_block(p);
    if (!hdr) {
        return NULL;
    }

    size_t header_size = sizeof(block_header_t);
    size_t old_total_size = hdr->size;
    size_t old_data_size = old_total_size - header_size;
    size_t new_total_size = header_size + n;
    new_total_size = align_size(new_total_size, arena_alignment);

    /* If the block is already large enough, return it */
    if (old_total_size >= new_total_size) {
        /* Optionally split if much larger, but for simplicity, just return */
        return p;
    }

    /* Check if the next block is free and can be merged to satisfy the request */
    if (hdr->next && hdr->next->is_free) {
        size_t combined_size = hdr->size + hdr->next->size;
        if (combined_size >= new_total_size) {
            /* Merge with next block */
            hdr->size = combined_size;
            hdr->next = hdr->next->next;
            /* Split if necessary */
            split_block(hdr, new_total_size);
            return p;
        }
    }

    /* Need to allocate a new block and copy data */
    void *new_ptr = arena_alloc(n);
    if (!new_ptr) {
        return NULL;
    }

    size_t copy_size = old_data_size < n ? old_data_size : n;
    memcpy(new_ptr, p, copy_size);

    arena_free(p);

    return new_ptr;
}