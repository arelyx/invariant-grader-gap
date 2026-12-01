void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int main()
{
  int n;
  long long a;
  long long s;
  long long t;
  n = __VERIFIER_nondet_int();
  assume((n >= 0) && (n <= 50));
  a = 0;
  s = 1;
  t = 1;
  __r_seen = 0;
  while (1)
  {
    {
      long long __r = (n - a + 1);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    if (!(s <= n))
    {
      break;
    }
    a = a + 1;
    t = t + 2;
    s = s + t;
  }

  ;
  return 0;
}