void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int main()
{
  int m = 0;
  int n = 0;
  __r_seen = 0;
  while (1)
  {
    {
      long long __r = (60 - n);
      assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
      __r_prev = __r;
      __r_seen = 1;
    }
    ;
    if (__VERIFIER_nondet_bool())
    {
      if (__VERIFIER_nondet_bool())
      {
        if (m < 60)
        {
          m++;
        }
        else
        {
          m = 0;
        }
      }
    }
    if (__VERIFIER_nondet_bool())
    {
      if (__VERIFIER_nondet_bool())
      {
        if (n < 60)
        {
          n++;
        }
        else
        {
          n = 0;
        }
      }
    }
  }

  return 0;
}