unsigned int __VERIFIER_nondet_uint(void);
void reach_error(void);
int main(){ unsigned int x = __VERIFIER_nondet_uint(); if (x < 16u) { if (!((x & 1u) == x % 2u)) reach_error(); } return 0; }
