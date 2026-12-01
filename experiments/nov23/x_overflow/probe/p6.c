unsigned int __VERIFIER_nondet_uint(void);
int main(){ unsigned int d = __VERIFIER_nondet_uint(); unsigned int r = 0u; __ESBMC_assume(d == 1u);
  __ESBMC_assert(!(r >= d), "0 >= 1 is false"); return 0; }
