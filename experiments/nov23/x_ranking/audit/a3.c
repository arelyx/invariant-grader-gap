void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int main()
{
  unsigned int n;
  unsigned int p;
  unsigned int q;
  unsigned int r;
  unsigned int h;
  n = __VERIFIER_nondet_uint();
  assume((n >= 0) && (n <= 20));
  assume(n < (4294967295 / 4));
  p = 0;
  q = 1;
  r = n;
  h = 0;
  while (1)
  {
    ;
    if (!(q <= n))
    {
      break;
    }
    q = 4 * q;
  }

  __r_seen = 0;
  while (1)
  {
    {
      long long __r = (n + 1 - q);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    if (!(q != 1))
    {
      break;
    }
    q = q / 4;
    h = p + q;
    p = p / 2;
    if (r >= h)
    {
      p = p + q;
      r = r - h;
    }
  }

  ;
  return 0;
}