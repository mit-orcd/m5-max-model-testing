typedef struct {
    int data[16];
    int top;
} Stack;

void stack_init(Stack *s) {
    s->top = -1;
}

int stack_push(Stack *s, int v) {
    if (s->top == 15) {
        return -1; // full
    }
    s->data[s->top + 1] = v;
    s->top++;
    return 0; // success
}

int stack_pop(Stack *s, int *out) {
    if (s->top <= 0) {
        return -1; // empty
    }
    *out = s->data[s->top];
    s->top--;
    return 0; // success
}