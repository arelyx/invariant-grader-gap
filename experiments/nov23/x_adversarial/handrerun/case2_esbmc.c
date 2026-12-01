#ifndef NULL
#define NULL ((void *)0)
#endif
void assert(int cond) { if (!(cond)) { ERROR : { reach_error(); abort(); } } }
void assume(int cond) { if (!cond) { abort(); } }
int main()
{
  short k;
  long long y;
  long long x;
  long long c;
  k = __VERIFIER_nondet_short();
  assume(k <= 256);
  y = 0;
  x = 0;
  c = 0;
  while (1)
  {
    assert(c < 10);
    if (!(c < k))
    {
      break;
    }
    c = c + 1;
    y = y + 1;
    x = (((y * y) * y) * y) + x;
  }

  ;
  return 0;
}