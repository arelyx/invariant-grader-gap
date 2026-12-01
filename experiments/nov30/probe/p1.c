#include <stdlib.h>
typedef struct S { struct S *next; } S;
int main() {
  S *list = malloc(sizeof(S));
  list->next = NULL;
  S *end = list;
  __ESBMC_loop_invariant(list->next == NULL);
  while ((int) rand()) {
    end->next = malloc(sizeof(S));
    end = end->next;
    end->next = NULL;
  }
  return 0;
}
