#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

typedef struct Block {
    struct Block *next;
    size_t size;
    int free;
} Block;

static void *arena_ptr = NULL;
static size_t arena_size = 0;
static Block *free_list = NULL;

void arena_init(void *buf, size_t size) {
    arena_ptr = buf;
    arena_size = size;
    free_list = (Block *)buf;
    free_list->next = NULL;
    free_list->size = size - sizeof(Block);
    free_list->free = 1;
}

void *arena_alloc(size_t n) {
    if (n == 0) return NULL;
    
    size_t align = _Alignof(max_align_t);
    size_t req_size = n;
    size_t header_size = sizeof(Block);
    size_t total = header_size + req_size;
    
    size_t padded_header = (header_size + align - 1) & ~(align - 1);
    total = padded_header + req_size;
    
    Block *prev = NULL;
    Block *curr = free_list;
    
    while (curr) {
        if (curr->free && curr->size >= total) {
            if (curr->size > total + sizeof(Block)) {
                Block *new_block = (Block *)((char *)curr + total);
                new_block->next = curr->next;
                new_block->size = curr->size - total;
                new_block->free = 1;
                curr->next = new_block;
                curr->size = total;
            }
            curr->free = 0;
            return (char *)curr + padded_header;
        }
        prev = curr;
        curr = curr->next;
    }
    
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    
    size_t align = _Alignof(max_align_t);
    size_t header_size = sizeof(Block);
    size_t padded_header = (header_size + align - 1) & ~(align - 1);
    
    Block *block = (Block *)((char *)p - padded_header);
    block->free = 1;
    
    Block *curr = free_list;
    while (curr) {
        if (curr->free) {
            Block *next = curr->next;
            if (next && next->free) {
                curr->size += sizeof(Block) + next->size;
                curr->next = next->next;
            }
        }
        curr = curr->next;
    }
    
    Block *prev = NULL;
    curr = free_list;
    while (curr) {
        if (curr->free) {
            Block *prev_free = NULL;
            Block *check = free_list;
            while (check != curr) {
                if (check->free) prev_free = check;
                check = check->next;
            }
            if (prev_free && (char *)prev_free + sizeof(Block) + prev_free->size == (char *)curr) {
                prev_free->size += sizeof(Block) + curr->size;
                prev_free->next = curr->next;
            }
        }
        curr = curr->next;
    }
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    size_t align = _Alignof(max_align_t);
    size_t header_size = sizeof(Block);
    size_t padded_header = (header_size + align - 1) & ~(align - 1);
    
    Block *block = (Block *)((char *)p - padded_header);
    size_t old_size = block->size;
    
    if (block->size >= n) {
        if (block->size > n + sizeof(Block)) {
            Block *new_block = (Block *)((char *)block + n + padded_header);
            new_block->next = block->next;
            new_block->size = block->size - n - padded_header;
            new_block->free = 1;
            block->size = n;
        }
        return p;
    }
    
    Block *next_block = block->next;
    if (next_block && next_block->free) {
        size_t combined = old_size + sizeof(Block) + next_block->size;
        if (combined >= n) {
            block->size = combined;
            block->next = next_block->next;
            if (block->size > n + sizeof(Block)) {
                Block *new_block = (Block *)((char *)block + n + padded_header);
                new_block->next = block->next;
                new_block->size = block->size - n - padded_header;
                new_block->free = 1;
                block->size = n;
            }
            return p;
        }
    }
    
    void *new_ptr = arena_alloc(n);
    if (new_ptr) {
        size_t copy_size = old_size < n ? old_size : n;
        memcpy(new_ptr, p, copy_size);
        arena_free(p);
    }
    return new_ptr;
}