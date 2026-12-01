extern void abort(void);
extern void *malloc(unsigned int size);
void reach_error(void) {}
void __VERIFIER_assert(int cond) { if (!(cond)) { ERROR: { reach_error(); abort(); } } }
typedef struct node { struct node *next; int data; } N;
int main(void) {
  N *p = malloc(sizeof(N));
  N *q = malloc(sizeof(N));
  p->next = 0; q->next = 0;
  __VERIFIER_assert((char*)p < (char*)p + 1);
  return 0;
}
