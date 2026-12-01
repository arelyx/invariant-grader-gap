void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
long long __r_prev;
int __r_seen = 0;
int last;
int SIZE = 20;
int main()
{
  last = __VERIFIER_nondet_int();
  assume(last > 0);
  int a = 0;
  int b = 0;
  int c = 0;
  int st = 0;
  int d = 0;
  while (1)
  {
    ;
    st = 1;
    /* reset removed */
    for (c = 0; c < SIZE; c++)
    {
      {
        long long __r = (SIZE - c);
        assert((__r >= 0) && ((!__r_seen) || (__r < __r_prev)));
        __r_prev = __r;
        __r_seen = 1;
      }
      if (c >= last)
      {
        st = 0;
      }
    }

    if ((st == 0) && (c == (last + 1)))
    {
      a += 3;
      b += 3;
    }
    else
    {
      a += 2;
      b += 2;
    }
    if ((c == last) && (st == 0))
    {
      a = a + 1;
    }
    else
      if ((st == 1) && (last >= SIZE))
    {
      d++;
    }
    if (d == SIZE)
    {
      a = 0;
      b = 1;
    }
    ;
  }

  return 0;
}