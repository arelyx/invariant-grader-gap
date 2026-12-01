unsigned int __VERIFIER_nondet_uint(void);
int main(){ unsigned int d = __VERIFIER_nondet_uint(); __ESBMC_assume(d == 2147483648u);
  unsigned int e = 2u * d; __ESBMC_assert(e == 0u, "2*2^31 wraps to 0"); return 0; }
