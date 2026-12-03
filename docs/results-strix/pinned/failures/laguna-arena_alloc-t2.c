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
    size_t req_size = n + sizeof(Block) + align - 1;
    if (req_size > arena_size) return NULL;
    
    Block *prev = NULL;
    Block *curr = free_list;
    
    while (curr) {
        if (curr->free && curr->size >= n) {
            size_t block_size = sizeof(Block) + n;
            size_t aligned_block_size = (block_size + align - 1) & ~(align - 1);
            
            if (curr->size >= aligned_block_size + sizeof(Block)) {
                Block *new_block = (Block *)((char *)curr + aligned_block_size);
                new_block->next = curr->next;
                new_block->size = curr->size - aligned_block_size;
                new_block->free = 1;
                
                curr->next = new_block;
                curr->size = aligned_block_size - sizeof(Block);
                curr->free = 0;
                
                return (void *)((char *)curr + sizeof(Block));
            } else {
                curr->free = 0;
                return (void *)((char *)curr + sizeof(Block));
            }
        }
        prev = curr;
        curr = curr->next;
    }
    
    return NULL;
}

void arena_free(void *p) {
    if (!p) return;
    
    Block *block = (Block *)((char *)p - sizeof(Block));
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
}

void *arena_realloc(void *p, size_t n) {
    if (!p) return arena_alloc(n);
    if (n == 0) {
        arena_free(p);
        return NULL;
    }
    
    Block *block = (Block *)((char *)p - sizeof(Block));
    size_t old_size = block->size;
    
    if (block->size >= n) {
        size_t align = _Alignof(max_align_t);
        size_t req_size = n + sizeof(Block);
        size_t aligned_req = (req_size + align - 1) & ~(align - 1);
        
        if (aligned_req <= old_size) {
            if (block->next && block->next->free) {
                Block *next_block = block->next;
                size_t total_size = old_size + sizeof(Block) + next_block->size;
                
                if (total_size >= aligned_req) {
                    block->size = aligned_req - sizeof(Block);
                    block->next = next_block->next;
                    return p;
                }
            }
        }
        return p;
    }
    
    void *new_ptr = arena_alloc(n);
    if (!new_ptr) return NULL;
    
    size_t copy_size = old_size < n ? old_size : n;
    char *src = (char *)p;
    char *dst = (char *)new_ptr;
    for (size_t i = 0; i < copy_size; i++) {
        dst[i] = src[i];
    }
    
    arena_free(p);
    return new_ptr;
}