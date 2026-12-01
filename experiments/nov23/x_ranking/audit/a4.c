void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int main()
{
  unsigned int A;
  unsigned int B;
  unsigned int r;
  unsigned int d;
  unsigned int p;
  unsigned int q;
  A = __VERIFIER_nondet_uint();
  B = __VERIFIER_nondet_uint();
  assume(B >= 1);
  r = A;
  d = B;
  p = 1;
  q = 0;
  __r_seen = 0;
  while (1)
  {
    {
      long long __r = (r - d);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    if (!(r >= d))
    {
      break;
    }
    d = 2 * d;
    p = 2 * p;
  }

  while (1)
  {
    ;
    ;
    if (!(p != 1))
    {
      break;
    }
    d = d / 2;
    p = p / 2;
    if (r >= d)
    {
      r = r - d;
      q = q + p;
    }
  }

  return 0;
}