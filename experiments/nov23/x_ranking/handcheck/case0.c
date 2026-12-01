void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int counter = 0;
int main()
{
  int n;
  long long a;
  long long s;
  long long t;
  n = __VERIFIER_nondet_int();
  a = 0;
  s = 1;
  t = 1;
  __r_seen = 0;
  while ((counter++) < 50)
  {
    {
      long long __r = (50 - counter);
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