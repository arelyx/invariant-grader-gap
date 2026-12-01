unsigned int __VERIFIER_nondet_uint(void);
int main(){ unsigned int x = __VERIFIER_nondet_uint(); unsigned int y = x + 1u; __ESBMC_assert(y != 0u, "unsigned wrap"); return 0; }
