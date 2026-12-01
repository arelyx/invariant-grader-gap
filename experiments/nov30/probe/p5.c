#include <stdlib.h>
int main() {
  int a = 0; int b = 0; int *p = &a;
  __ESBMC_loop_invariant(a == 0);
  while ((int) rand()) {
    *p = 1;
    p = &a;
  }
  return 0;
}
