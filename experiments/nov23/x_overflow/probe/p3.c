int __VERIFIER_nondet_int(void);
void __assert_fail(const char*, const char*, unsigned, const char*);
int main(){ int x = __VERIFIER_nondet_int(); if (x > 0) { int y = x + 1; __ESBMC_assert(y > 0, "no wrap"); } return 0; }
