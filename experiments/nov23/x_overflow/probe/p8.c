unsigned int __VERIFIER_nondet_uint(void);
int main(){ unsigned int B = __VERIFIER_nondet_uint(); __ESBMC_assume(B == 1u);
  unsigned int p = 2147483648u; unsigned int q = 2u * p;
  __ESBMC_assert(q == B * q, "q == 1*q"); __ESBMC_assert(q == 0u, "q is 0"); return 0; }
