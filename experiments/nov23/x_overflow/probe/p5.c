unsigned int __VERIFIER_nondet_uint(void);
int main(){ unsigned int B = __VERIFIER_nondet_uint(); __ESBMC_assume(B >= 1u);
  unsigned int d = B, p = 1u;
  for (int i = 0; i < 40; i++) { d = 2u * d; p = 2u * p; }
  __ESBMC_assert(d == B * p, "d == B*p after doubling"); return 0; }
