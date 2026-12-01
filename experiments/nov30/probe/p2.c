#include <stdlib.h>
typedef struct S { struct S *next; } S;
int main() {
  S *list = malloc(sizeof(S));
  list->next = NULL;
  __ESBMC_loop_invariant(list->next == NULL);
  while ((int) rand()) {
    list->next = malloc(sizeof(S));
  }
  return 0;
}
