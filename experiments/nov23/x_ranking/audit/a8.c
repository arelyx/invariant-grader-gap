void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int main()
{
  int a;
  int n;
  int x;
  int y;
  int z;
  a = __VERIFIER_nondet_int();
  n = 0;
  x = 0;
  y = 1;
  z = 6;
  __r_seen = 0;
  while (1)
  {
    {
      long long __r = ((a - n + 1 > 0) ? (a - n + 1) : 0);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    ;
    if (!(n <= a))
    {
      break;
    }
    n = n + 1;
    x = x + y;
    y = y + z;
    z = z + 6;
  }

  return 0;
}